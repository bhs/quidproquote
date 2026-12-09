"""Person-labelled matching check: each method's measured results, its chance counts at each setting, and
what people made of its proposals.

Run once:  python run.py
(or, from the repository root, python discovery/person-labelled-matching-check/run.py)

Runs the six ways of proposing quote-to-priority pairings over raw live captions of 11 San Francisco
meetings and 133 donor priority statements (data/), counts what random words yield at each setting,
and builds the sample a person labels without seeing which method found a pair. If people have
labelled (data/person_labels/), the figures that depend on them are filled in.

Writes, next to this file: results.md and results.json (each method's measured results and chance
counts at every setting), people-results.md (people's labels, times and disagreements), matches.md (the
instances checked against the five points), pairs-review.md, and labelling/ (the blind sheet, the page
people label on, and the key). Needs ANTHROPIC_API_KEY (the AI judge), the embedding model (downloaded on
first use) and network access (DataSF money queries); a stage that cannot run is reported as NOT RUN and
the exit status is 1. Nothing substitutes for it.
"""

import json
import os
import sys
import time
import traceback
from collections import Counter

import compare as C
import compare_lib as cl
import embed as em
import judge as jd
import matches
import money as mn
import people
import people_report
import render
import report as rp
import sample as sm

HERE = C.HERE
DATA = C.DATA
OUT = os.environ.get("RESULTS_OUT_DIR", HERE)


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def meeting_label(quotes, it):
    if it["qi"] is None:
        return "synthetic probe"
    q = quotes[it["qi"]]
    return "%s, %s" % (q["meeting_body"], q["meeting_date"])


def run_ai(items, quotes, priorities, errors):
    """Judge every item once (answers are cached by model and prompt). Returns the Judge, or None when it cannot run."""
    try:
        judge = jd.Judge(cache_path=os.path.join(HERE, "cache", "judge_cache.json"))
    except jd.JudgeError as exc:
        errors["ai_judge and embed_ai"] = str(exc)
        return None
    prompts = {it["id"]: jd.build_prompt(it["text"], meeting_label(quotes, it), priorities[it["pi"]]) for it in items}
    log("judging %d pairs with %s" % (len(prompts), judge.cfg["model"]))
    recs = judge.judge_many(prompts)
    for it in items:
        it["ai"] = recs[it["id"]]
    bad = [k for k, v in recs.items() if "error" in v]
    if judge.fatal:
        errors["ai_judge and embed_ai"] = "stopped: %s" % judge.fatal
    elif bad:
        errors["ai_judge and embed_ai"] = "%d of %d calls failed, first: %s" % (len(bad), len(recs), recs[bad[0]]["error"])
    return judge


def write(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(body if body.endswith("\n") else body + "\n")


def main():
    t_run = time.time()
    errors = {}
    meetings, quotes, priorities = cl.load_snapshot(DATA)
    judge_labels = cl.load_judge_labels(DATA)
    gold = cl.gold_from_judges(judge_labels)   # the model's labels: sections 1 to 5 of results.md
    committees = json.load(open(os.path.join(DATA, "committees.json"), encoding="utf-8"))
    roster = [{"name": o["name"], "surname": o["surname"], "district": o["district"], "office": o["office"]}
              for o in committees["officials"]]
    log("lexical stage")
    lex = C.stage_lexical(quotes, priorities)
    items, skipped = C.make_items(quotes, priorities, gold, lex)
    th = {"keyword": lex["calibrated"]["tfidf"], "keyword_phrase": lex["calibrated"]["both"],
          "anchor": lex["calibrated"]["anchor"], "embedding": None, "cutoff": None}
    emb_stage = None
    try:
        log("embedding stage")
        emb_stage = C.stage_embedding(quotes, priorities)
        C.attach_embeddings(items, emb_stage)
        th["embedding"] = emb_stage["calibrated"]
        th["cutoff"] = C.add_shortlist(items, quotes, priorities, emb_stage, lex)
    except Exception as exc:  # reported, never replaced by another scorer
        errors["embedding and embed_ai"] = "%s: %s" % (type(exc).__name__, exc)
        log(traceback.format_exc())
    C.add_candidates(items, quotes, priorities, lex, th, emb_stage)
    t0 = time.time()
    run_ai(items, quotes, priorities, errors)
    ai_wall = time.time() - t0
    rp.assign_proposals(items, th)
    cfg = jd.settings()
    n_pairs = len(quotes) * len(priorities)
    costs = rp.judge_costs(items, cfg)
    emb_seconds = emb_stage["emb"].embed_seconds + emb_stage["emb"].load_seconds if emb_stage else None

    # volume, cost and time per method
    full_counts, ppc, ppt, rcost, rtime = {}, {}, {}, {}, {}
    for m, key in (("keyword", "tfidf"), ("keyword_phrase", "both"), ("anchor", "anchor")):
        lv = th[m]
        full_counts[m] = sum(1 for s in lex["scores"][key].values() if lv is not None and s >= lv - 1e-12)
        ppc[m], rcost[m] = "$0", "$0"
        ppt[m] = render.secs(lex["seconds"] / n_pairs)
        rtime[m] = render.secs(lex["seconds"])
    if emb_stage and th["embedding"] is not None:
        full_counts["embedding"] = int((emb_stage["matrix"] >= th["embedding"]).sum())
    elif emb_stage:
        full_counts["embedding"] = 0
    ppc["embedding"], rcost["embedding"] = "$0", "$0"
    ppt["embedding"] = render.secs(emb_seconds / n_pairs) if emb_seconds else "not run"
    rtime["embedding"] = render.secs(emb_seconds) if emb_seconds else "not run"
    shortlisted = [it for it in items if it["kind"] != "perturbed" and th["cutoff"] is not None
                   and it.get("emb") is not None and it["emb"] >= th["cutoff"] - 1e-12 and it["qi"] is not None]
    confirmed = sum(1 for it in shortlisted if it["prop"]["embed_ai"])
    full_counts["ai_judge"] = "not run on all pairs (%d judged)" % sum(1 for it in items if rp.ai_ok(it))
    full_counts["embed_ai"] = "%d shortlisted, %d confirmed" % (C.N_SHORTLIST, confirmed) if emb_stage else "not run"
    if costs:
        ppc["ai_judge"], rcost["ai_judge"] = render.usd(costs["dollars"]), render.usd(costs["dollars"] * n_pairs)
        ppt["ai_judge"] = render.secs(costs["seconds"])
        rtime["ai_judge"] = render.secs(costs["seconds"] * n_pairs / cfg["workers"])
        if emb_stage:
            ppc["embed_ai"] = render.usd(costs["dollars"] * C.N_SHORTLIST / n_pairs)
            rcost["embed_ai"] = render.usd(costs["dollars"] * C.N_SHORTLIST)
            ppt["embed_ai"] = render.secs((emb_seconds + costs["seconds"] * C.N_SHORTLIST / cfg["workers"]) / n_pairs)
            rtime["embed_ai"] = render.secs(emb_seconds + costs["seconds"] * C.N_SHORTLIST / cfg["workers"])
    for m in ("ai_judge", "embed_ai"):
        for d in (ppc, ppt, rcost, rtime):
            d.setdefault(m, "not run")

    # sweeps, with each way's count over all pairs and its chance count at every level
    sweeps, full_by, null_by = {}, {}, {}
    for m, key, levels in (("keyword", "tfidf", C.lib.LEVELS["tfidf"]), ("keyword_phrase", "both", C.lib.LEVELS["both"]),
                           ("anchor", "anchor", C.lib.LEVELS["anchor"])):
        sweeps[m] = rp.sweep(items, gold, m, levels)
        full_by[m] = dict(zip(levels, lex["real"][key]))
        null_by[m] = {lv: round(v, 1) for lv, v in zip(levels, lex["null_worst"][key])}
    if emb_stage:
        coarse = sorted({round(0.45 + 0.05 * i, 2) for i in range(9)} | ({th["embedding"]} if th["embedding"] else set()))
        sweeps["embedding"] = rp.sweep(items, gold, "embedding", coarse)
        full_by["embedding"] = dict(zip(C.EMB_LEVELS, emb_stage["real"]))
        null_by["embedding"] = {lv: round(v, 1) for lv, v in zip(C.EMB_LEVELS, emb_stage["null_mean"])}
    else:
        sweeps["embedding"], full_by["embedding"], null_by["embedding"] = None, {}, {}

    speakers = {}
    for it in items:
        if it["qi"] is not None and it["kind"] != "random" and it["qi"] not in speakers:
            q = quotes[it["qi"]]
            speakers[it["qi"]] = cl.propose_speaker(q["before"], q["text"], roster)

    donors = sorted({p["donor"] for p in priorities})
    try:
        money, money_date = mn.fetch(donors, committees)
    except Exception as exc:
        money, money_date = {}, ""
        errors["money by committee"] = "%s: %s" % (type(exc).__name__, exc)
    for d, v in money.items():
        if v["error"]:
            errors["money by committee (%s)" % d] = v["error"]

    lab_ready = Counter(gold[it["id"]]["ready"] for it in items if it["kind"] == "labelled")
    lab_overlap = Counter(str(gold[it["id"]]["overlap"]) for it in items if it["kind"] == "labelled")
    vt, rnd = rp.verdict_table(items, gold)
    R = {
        "settings": cfg, "embedding_model": em.model_name(), "seed": C.SEED, "n_random": C.N_RANDOM,
        "n_shortlist": C.N_SHORTLIST, "null_draws": C.NULL_DRAWS, "lexical_null_draws": C.LEXICAL_NULL_DRAWS, "error_rate": C.ERROR_RATE,
        "run_date": time.strftime("%Y-%m-%d"), "errors": errors, "quotes": quotes, "priorities": priorities,
        "n_quotes": len(quotes), "n_meetings": len(meetings), "n_priorities": len(priorities), "n_pairs": n_pairs,
        "gold": gold, "gold_source": "the language model's labels from the earlier trial", "person_labels": {},
        "n_labelled": sum(1 for it in items if it["kind"] == "labelled"),
        "labels_skipped": skipped, "gold_counts_ready": dict(lab_ready), "gold_counts_overlap": dict(lab_overlap),
        "thresholds": th, "cutoff": th["cutoff"], "evaluation": rp.evaluation(items, gold, th),
        "stance": rp.stance_by_method(items), "costs": costs, "full_counts": full_counts,
        "per_pair_cost": ppc, "per_pair_time": ppt, "run_cost": rcost, "run_time": rtime,
        "sweeps": sweeps, "sweeps_order": [(m, None) for m in ("keyword", "keyword_phrase", "anchor", "embedding")],
        "full_by_level": full_by, "null_by_level": null_by, "verdicts": (vt, rnd),
        "disagreement_lines": render.disagreement_lines(judge_labels, items, gold),
        "error_effect": rp.error_effect(items, gold), "items": items, "speakers": speakers,
        "money": money, "money_date": money_date,
    }

    # the blind sample, and what people made of it
    # the machine-side instances are always in the sample, so a person can label each one
    must = [it["id"] for it, _ in matches.candidates(R)[:matches.LIMIT]]
    chosen = sm.build_sample(items, must_include=must)
    sheet = sm.build_sheet(chosen, quotes, priorities)
    key = sm.build_key(chosen)
    id_to_pair = {people.opaque_id(it["id"]): it["id"] for it in items if it["qi"] is not None}
    labelers, excluded = people.load_person_labels(os.path.join(DATA, "person_labels"), id_to_pair)
    level = people.consensus(labelers)
    speaker = people.consensus_field(labelers, "speakers", level)
    stance = people.consensus_field(labelers, "stances", level, only_levels=("real", "loose"))
    P = {
        "sample": {"n": len(chosen), "per_method": sm.PER_METHOD, "controls": sm.CONTROLS,
                   "by_method": {m: sum(1 for it in chosen if it["prop"][m]) for m in rp.METHOD_ORDER}},
        "labelers": labelers, "excluded": excluded, "level": level, "speaker": speaker, "stance": stance,
        "sampled": {it["id"] for it in chosen},
        "scores": people.method_scores(items, level, speaker, full_counts),
        "opposing": people.opposing(items, stance, level),
        "timing": people.timing(labelers), "disagreement": people.disagreement(labelers),
    }

    results = render.results_markdown(R) + "\n\nWhat people made of these proposals: `people-results.md`. The pairs " \
        "that stand out, checked against the five points: `matches.md`.\n"
    people_md = people_report.markdown(R, P)
    matches_md, n_shown, n_cands = matches.markdown(R, P)
    write(os.path.join(OUT, "results.md"), results)
    write(os.path.join(OUT, "people-results.md"), people_md)
    write(os.path.join(OUT, "matches.md"), matches_md)
    write(os.path.join(OUT, "pairs-review.md"), render.review_markdown(R))
    write(os.path.join(OUT, "labelling", "sheet.json"), json.dumps(sheet, indent=1, ensure_ascii=False))
    write(os.path.join(OUT, "labelling", "KEY-open-after-labelling.json"), json.dumps(key, indent=1))
    write(os.path.join(OUT, "labelling", "labeller.html"), sm.build_html(sheet))
    summary = {k: R[k] for k in ("settings", "thresholds", "evaluation", "stance", "costs", "full_counts", "errors",
                                 "sweeps", "error_effect", "n_pairs", "gold_counts_ready", "full_by_level",
                                 "null_by_level", "embedding_model", "run_date")}
    summary["verdicts"] = {"gold_by_ai": vt, "random_pairs": rnd}
    summary["people"] = {
        "labelers": {w: {"file": r["file"], "pairs": len(r["labels"])} for w, r in labelers.items()},
        "excluded_files": excluded, "sample": P["sample"], "scores": P["scores"], "opposing": P["opposing"],
        "timing": P["timing"], "disagreement": P["disagreement"]}
    summary["matches"] = {"shown_all_five_points": n_shown, "machine_side_candidates": n_cands}
    write(os.path.join(OUT, "results.json"), json.dumps(summary, indent=1, default=str))
    print(results)
    print("\n\n" + people_md)
    print("\n\n" + matches_md)
    print("\nrun took %.0f s (AI stage %.0f s)" % (time.time() - t_run, ai_wall))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
