"""The stages of the six-way matching comparison, on identical inputs (driven by run.py).

Inputs: raw live captions of 11 San Francisco meetings (not confirmed against any recording; a
speaker is only ever a proposal) and 133 class-A donor priority statements, each with its link
and retrieval date (data/). Methods: keyword overlap (two strictnesses), shared named things,
embedding similarity, an AI judge, and an embedding shortlist confirmed by the AI judge.

Copied from ../matching-methods-comparison/compare.py, with `add_candidates` added: the pairs each
method proposes over the whole corpus at its chance-calibrated setting, so a person can label what
each method actually proposes and not only the pairs the earlier trial happened to label.

A stage that cannot run (no model key, no embedding model, no network) raises; run.py reports it
as NOT RUN in the results and the exit status is 1. Nothing substitutes for it.
"""

import hashlib
import json
import os
import random
import statistics
import time

import compare_lib as cl
import embed as em
import trial_lib as lib

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

SEED = 20261030
N_RANDOM = int(os.environ.get("RANDOM_PAIRS", "150"))
N_SHORTLIST = int(os.environ.get("SHORTLIST_N", "100"))
# chance draws: 20 for the cheap lexical ways (as the earlier trial), 5 for the embedding method (CPU time)
LEXICAL_NULL_DRAWS = int(os.environ.get("LEXICAL_NULL_DRAWS", "20"))
NULL_DRAWS = int(os.environ.get("NULL_DRAWS", "5"))
EMB_NULL_QUOTES = int(os.environ.get("EMB_NULL_QUOTES", "500"))
ERROR_RATE = float(os.environ.get("CAPTION_ERROR_RATE", "0.5"))
EMB_LEVELS = [round(0.30 + 0.01 * i, 2) for i in range(66)]

METHODS = [
    ("keyword", "Keyword overlap: TF-IDF cosine over content words"),
    ("keyword_phrase", "Keyword overlap, tighter: cosine with a shared rare two-word phrase"),
    ("anchor", "Shared named thing (measure, name, acronym); added because the earlier trial found it the most selective lexical way"),
    ("embedding", "Embedding similarity (cosine of sentence embeddings)"),
    ("ai_judge", "AI judge reading each pair"),
    ("embed_ai", "Embedding shortlist (top pairs), each confirmed by the AI judge"),
]


def stage_lexical(quotes, priorities):
    """Scores for every pair, chance counts from random-word quotes, and each way's calibrated level."""
    q_tokens = [lib.tokenize(q["text"]) for q in quotes]
    meeting_of = [q["meeting"] for q in quotes]
    ctx = lib.Context(priorities, q_tokens)
    t0 = time.time()
    scores = lib.score_quotes(ctx, q_tokens)
    seconds = time.time() - t0
    real = lib.counts_at_levels(scores)
    null = {}
    for model, within in (("pooled", False), ("within_meeting", True)):
        rng = random.Random(SEED + (1 if within else 0))
        runs = [lib.counts_at_levels(lib.score_quotes(ctx, lib.draw_null(q_tokens, meeting_of, rng, within)))
                for _ in range(LEXICAL_NULL_DRAWS)]
        null[model] = {m: [statistics.mean(v) for v in zip(*[r[m] for r in runs])] for m, _ in lib.METHODS}
    calibrated, worst = {}, {}
    for m, _ in lib.METHODS:
        worst[m] = [max(null["pooled"][m][i], null["within_meeting"][m][i]) for i in range(len(lib.LEVELS[m]))]
        i, lv = lib.calibrated_level(m, real[m], worst[m])
        calibrated[m] = lv
    return {"ctx": ctx, "scores": scores, "real": real, "null_worst": worst, "calibrated": calibrated,
            "seconds": seconds, "q_tokens": q_tokens}


def stage_embedding(quotes, priorities):
    """Embeddings of every quote and priority, the similarity matrix and a chance-calibrated level."""
    emb = em.Embedder()
    np = emb.np
    qv = emb.embed([q["text"] for q in quotes])
    pv = emb.embed([lib.priority_match_text(p) for p in priorities])
    matrix = qv @ pv.T
    real_flat = np.sort(matrix.ravel())

    def counts(flat):
        return [int(flat.size - np.searchsorted(flat, lv, side="left")) for lv in EMB_LEVELS]

    real = counts(real_flat)
    q_tokens = [lib.tokenize(q["text"]) for q in quotes]
    rng = random.Random(SEED + 7)
    runs = []
    meeting_of = [q["meeting"] for q in quotes]
    for _ in range(NULL_DRAWS):
        # embedding on the CPU is the slow part: embed a random sample of the chance quotes and scale
        fake = lib.draw_null(q_tokens, meeting_of, rng, False)
        fake = rng.sample(fake, min(EMB_NULL_QUOTES, len(fake)))
        fv = emb.embed([" ".join(t) for t in fake])
        scale = len(quotes) / len(fake)
        runs.append([c * scale for c in counts(np.sort((fv @ pv.T).ravel()))])
    null_mean = [statistics.mean(v) for v in zip(*runs)]
    calibrated = next((lv for lv, n in zip(EMB_LEVELS, null_mean) if n < 1.0), None)
    return {"emb": emb, "np": np, "pv": pv, "qv": qv, "matrix": matrix, "real": real,
            "null_mean": null_mean, "calibrated": calibrated}


def make_items(quotes, priorities, gold, lex):
    """Identical inputs for every method: labelled pairs, random pairs and synthetic probes."""
    q_by_id = {q["id"]: i for i, q in enumerate(quotes)}
    p_by_id = {p["id"]: i for i, p in enumerate(priorities)}
    items, skipped = [], 0
    used = set()
    for pid in sorted(gold):
        qid, prid = cl.split_pair(pid)
        if qid not in q_by_id or prid not in p_by_id:
            skipped += 1
            continue
        qi, pi = q_by_id[qid], p_by_id[prid]
        used.add((qi, pi))
        items.append({"id": pid, "kind": "labelled", "qi": qi, "pi": pi, "text": quotes[qi]["text"]})
    for qi, pi in cl.random_pairs(N_RANDOM, len(quotes), len(priorities), used, SEED):
        items.append({"id": cl.pair_id(quotes[qi]["id"], priorities[pi]["id"]), "kind": "random",
                      "qi": qi, "pi": pi, "text": quotes[qi]["text"]})
    for pr in cl.probe_items(p_by_id):
        items.append({"id": cl.pair_id(pr["id"], pr["priority_id"]), "kind": "probe", "qi": None,
                      "pi": p_by_id[pr["priority_id"]], "text": pr["text"], "side": pr["side"]})
    roster = [o["surname"] for o in json.load(open(os.path.join(DATA, "committees.json")))["officials"]]
    names = cl.name_tokens(lex["ctx"], roster)
    twins = []
    for it in items:
        if it["kind"] == "random":
            continue
        text, counts = cl.inject_caption_errors(it["text"], ERROR_RATE, it["id"], names)
        if text != it["text"]:
            twins.append({"id": it["id"] + "~err", "kind": "perturbed", "of": it["id"], "qi": it["qi"],
                          "pi": it["pi"], "text": text, "errors": counts})
    items.extend(twins)
    for it in items:
        it["lex"] = cl.lexical_scores(lex["ctx"], it["text"], it["pi"])
        it["emb"] = None
        it["ai"] = None
    return items, skipped


def attach_embeddings(items, emb_stage):
    """Embedding score per item: the matrix entry for an unchanged corpus quote, else embedded now."""
    np, emb, pv, matrix = emb_stage["np"], emb_stage["emb"], emb_stage["pv"], emb_stage["matrix"]
    fresh = [it for it in items if it["qi"] is None or it["kind"] == "perturbed"]
    vecs = emb.embed([it["text"] for it in fresh]) if fresh else []
    for it, v in zip(fresh, vecs):
        it["emb"] = float(v @ pv[it["pi"]])
    for it in items:
        if it["emb"] is None:
            it["emb"] = float(matrix[it["qi"], it["pi"]])


def add_shortlist(items, quotes, priorities, emb_stage, lex):
    """The top-N pairs by embedding similarity become items (or tag items already there)."""
    cutoff, top = em.top_n_cutoff(emb_stage["np"], emb_stage["matrix"], N_SHORTLIST)
    by_id = {it["id"]: it for it in items}
    for qi, pi in top:
        pid = cl.pair_id(quotes[qi]["id"], priorities[pi]["id"])
        if pid in by_id:
            by_id[pid]["shortlisted"] = True
            continue
        it = {"id": pid, "kind": "shortlist", "qi": qi, "pi": pi, "text": quotes[qi]["text"],
              "shortlisted": True, "emb": float(emb_stage["matrix"][qi, pi]), "ai": None,
              "lex": cl.lexical_scores(lex["ctx"], quotes[qi]["text"], pi)}
        items.append(it)
        by_id[pid] = it
    return cutoff




N_CANDIDATES = int(os.environ.get("CANDIDATES_PER_METHOD", "40"))


def _draw_key(pid):
    return hashlib.md5(("candidate|" + pid).encode()).hexdigest()


def add_candidates(items, quotes, priorities, lex, th, emb_stage):
    """Items for what each method proposes over the whole corpus at its chance-calibrated setting.

    The earlier labelled pairs came from the lexical methods' candidates at several settings, so
    they say little about what each method proposes at the setting where chance is under one pair
    a run. For each of the three lexical methods and the embedding method this draws up to
    N_CANDIDATES of the pairs at or above that method's calibrated level, by a fixed hash (all of
    them when there are fewer), and adds the ones not already items as kind 'candidate'. The
    number each method proposes in all is counted separately (`full_counts` in run.py).
    Returns {method: [pair ids drawn]}.
    """
    by_id = {it["id"]: it for it in items}
    pools = {}
    for method, key in (("keyword", "tfidf"), ("keyword_phrase", "both"), ("anchor", "anchor")):
        lv = th.get(method)
        pools[method] = [] if lv is None else [k for k, s in lex["scores"][key].items() if s >= lv - 1e-12]
    if emb_stage and th.get("embedding") is not None:
        hits = emb_stage["np"].argwhere(emb_stage["matrix"] >= th["embedding"])
        pools["embedding"] = [(int(a), int(b)) for a, b in hits]
    drawn = {}
    for method, pairs in pools.items():
        named = sorted(((cl.pair_id(quotes[qi]["id"], priorities[pi]["id"]), qi, pi) for qi, pi in pairs),
                       key=lambda t: _draw_key(t[0]))[:N_CANDIDATES]
        drawn[method] = [t[0] for t in named]
        for pid, qi, pi in named:
            if pid in by_id:
                continue
            it = {"id": pid, "kind": "candidate", "qi": qi, "pi": pi, "text": quotes[qi]["text"],
                  "emb": float(emb_stage["matrix"][qi, pi]) if emb_stage else None, "ai": None,
                  "lex": cl.lexical_scores(lex["ctx"], quotes[qi]["text"], pi)}
            items.append(it)
            by_id[pid] = it
    return drawn
