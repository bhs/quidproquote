"""What people made of each method's proposals: their labels, stance readings and times.

Pure functions, no network. A person labels the blind sample (labelling/labeller.html), exports a
JSON file and puts it in data/person_labels/. This module reads those files, counts what each
method proposed that people judged a real overlap, how many real ones each missed, how often a
proposal takes the opposite side of its priority, how long a label took and where labelers differ.

The file shape (written by the labelling page):
  {"labeler": "name or initials", "blind_attested": true,
   "labels":   {"<label id>": "real" | "loose" | "none"},
   "stances":  {"<label id>": "agrees" | "opposes" | "neither" | "cant_tell"},
   "speakers": {"<label id>": "official" | "clerk" | "public" | "staff" | "cant_tell"},
   "seconds":  {"<label id>": seconds the pair was on screen},
   "notes":    {"<label id>": "optional one line"}}
A label id is `opaque_id(pair id)`; it says nothing of which method found the pair.
"""

import hashlib
import json
import os
import statistics
from collections import Counter

import compare_lib as cl
import report as rp

LEVELS = ("real", "loose", "none")
STANCES = ("agrees", "opposes", "neither", "cant_tell")
SPEAKERS = ("official", "clerk", "public", "staff", "cant_tell")
# A label that took longer than this is read as the labeler stepping away, and counted as this long.
SECONDS_CAP = 300.0


def opaque_id(pair_id):
    """The id a labeler sees for a pair: a hash, so it carries no method, score or label."""
    return "L" + hashlib.sha1(("pair-label|" + pair_id).encode("utf-8")).hexdigest()[:8]


def load_person_labels(folder, id_to_pair):
    """({labeler: record}, [excluded: (file, reason)]) from data/person_labels/*.json.

    A file counts only when the labeler attested that they labelled without seeing any method's
    or judge's output (`blind_attested`). Ids not in the current sample are ignored and counted.
    """
    labelers, excluded = {}, []
    if not os.path.isdir(folder):
        return labelers, excluded
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                doc = json.load(f)
        except ValueError as exc:
            excluded.append((name, "not readable JSON: %s" % exc))
            continue
        if not doc.get("blind_attested"):
            excluded.append((name, "the labeler did not attest to labelling blind"))
            continue
        who = str(doc.get("labeler") or name[:-5])
        while who in labelers:
            who += "+"
        rec = {"file": name, "labels": {}, "stances": {}, "speakers": {}, "seconds": {}, "notes": {}, "unknown_ids": 0}
        for lid, level in (doc.get("labels") or {}).items():
            pair = id_to_pair.get(lid)
            if pair is None:
                rec["unknown_ids"] += 1
            elif level in LEVELS:
                rec["labels"][pair] = level
        for field, allowed in (("stances", STANCES), ("speakers", SPEAKERS)):
            for lid, v in (doc.get(field) or {}).items():
                pair = id_to_pair.get(lid)
                if pair in rec["labels"] and v in allowed:
                    rec[field][pair] = v
        for lid, v in (doc.get("seconds") or {}).items():
            pair = id_to_pair.get(lid)
            if pair in rec["labels"] and isinstance(v, (int, float)) and v >= 0:
                rec["seconds"][pair] = float(v)
        for lid, v in (doc.get("notes") or {}).items():
            pair = id_to_pair.get(lid)
            if pair in rec["labels"] and v:
                rec["notes"][pair] = str(v)[:300]
        labelers[who] = rec
    return labelers, excluded


def consensus(labelers):
    """{pair: level}: the lower middle of the labelers' levels (the cautious reading where they differ)."""
    by_pair = {}
    for rec in labelers.values():
        for pair, level in rec["labels"].items():
            by_pair.setdefault(pair, []).append(level)
    return {pair: cl.lower_middle(v) for pair, v in by_pair.items()}


def _mode_or_disputed(values):
    if not values:
        return None
    ranked = Counter(values).most_common()
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return "disputed"
    return ranked[0][0]


def consensus_field(labelers, field, level_consensus, only_levels=None):
    """{pair: the labelers' most common value of `field`, or 'disputed' on a tie}."""
    by_pair = {}
    for rec in labelers.values():
        for pair, v in rec[field].items():
            if only_levels is None or rec["labels"].get(pair) in only_levels:
                by_pair.setdefault(pair, []).append(v)
    return {pair: _mode_or_disputed(v) for pair, v in by_pair.items() if pair in level_consensus}


def method_scores(items, level, speaker, full_counts):
    """Per method: what people judged of the sampled pairs it proposed, and the real ones it missed.

    `level`: {pair: consensus level}; `speaker`: {pair: consensus speaker reading}. A method's
    decision is item['prop'][method] (None when it was not run on that item). The sample is drawn
    from each method's proposals, so the share is of the *sampled* proposals; when the method
    proposes more pairs in all than were sampled, the figure for all of them is an estimate with
    the range that the sample size allows.
    """
    out = {}
    for m in rp.METHOD_ORDER:
        rows = [it for it in items if it["id"] in level and it["prop"][m] is not None]
        proposed = [it for it in rows if it["prop"][m]]
        n = len(proposed)
        real = sum(1 for it in proposed if level[it["id"]] == "real")
        loose = sum(1 for it in proposed if level[it["id"]] == "loose")
        real_with_official = sum(1 for it in proposed if level[it["id"]] == "real"
                                 and speaker.get(it["id"]) == "official")
        real_total = sum(1 for it in rows if level[it["id"]] == "real")
        total = full_counts.get(m)
        est = ci = None
        if isinstance(total, int) and n:
            lo, hi = cl.wilson(real, n)
            est, ci = real / n * total, (lo * total, hi * total)
        out[m] = {
            "labelled_pairs_with_decision": len(rows), "proposed_labelled": n, "real": real, "loose": loose,
            "none": n - real - loose, "real_with_official_speaker": real_with_official,
            "precision_real": real / n if n else None, "precision_ci": cl.wilson(real, n) if n else None,
            "real_in_sample": real_total, "real_missed": real_total - real,
            "recall_in_sample": real / real_total if real_total else None,
            "recall_ci": cl.wilson(real, real_total) if real_total else None,
            "proposed_in_all": total if isinstance(total, int) else None,
            "estimated_real_in_all": est, "estimated_real_range": ci,
        }
    return out


def opposing(items, stance, level):
    """Per method: among proposals people read a stance for (real or loose overlap), how many oppose."""
    out = {}
    for m in rp.METHOD_ORDER:
        rows = [it for it in items if it["id"] in stance and it["prop"][m]
                and level.get(it["id"]) in ("real", "loose")]
        c = Counter(stance[it["id"]] for it in rows)
        out[m] = {"read": len(rows), "opposes": c["opposes"], "agrees": c["agrees"], "neither": c["neither"],
                  "cant_tell": c["cant_tell"], "disputed": c["disputed"]}
    return out


def timing(labelers):
    """Seconds per label across labelers: count, median, mean, 90th percentile, by label, by labeler."""
    def stats(values):
        if not values:
            return None
        v = sorted(min(x, SECONDS_CAP) for x in values)
        return {"n": len(v), "median": statistics.median(v), "mean": statistics.mean(v),
                "p90": v[min(len(v) - 1, int(0.9 * len(v)))], "total_minutes": sum(v) / 60.0}
    all_s, by_label, by_who, over_cap = [], {l: [] for l in LEVELS}, {}, 0
    for who, rec in labelers.items():
        mine = list(rec["seconds"].values())
        by_who[who] = stats(mine)
        for pair, s in rec["seconds"].items():
            all_s.append(s)
            by_label[rec["labels"][pair]].append(s)
            over_cap += s > SECONDS_CAP
    return {"all": stats(all_s), "by_label": {l: stats(v) for l, v in by_label.items()},
            "by_labeler": by_who, "over_cap": over_cap}


def disagreement(labelers):
    """Pairs of labelers: shared pairs, agreement and kappa on levels, agreement on stance, and the differing pairs."""
    names = sorted(labelers)
    out = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            la, lb = labelers[a]["labels"], labelers[b]["labels"]
            both = sorted(set(la) & set(lb))
            diffs = [(p, la[p], lb[p]) for p in both if la[p] != lb[p]]
            sa, sb = labelers[a]["stances"], labelers[b]["stances"]
            sboth = [p for p in both if p in sa and p in sb and la[p] != "none" and lb[p] != "none"]
            out.append({
                "a": a, "b": b, "shared": len(both), "agree": len(both) - len(diffs),
                "kappa": cl.cohen_kappa([la[p] for p in both], [lb[p] for p in both]),
                "differ": diffs, "stance_shared": len(sboth),
                "stance_agree": sum(1 for p in sboth if sa[p] == sb[p]),
                "stance_differ": [(p, sa[p], sb[p]) for p in sboth if sa[p] != sb[p]],
                "real_vs_not": sum(1 for _, x, y in diffs if "real" in (x, y)),
            })
    return out


def nightly_minutes(candidates_per_night, median_seconds):
    """Minutes of labelling a night's candidates would take at a median time per pair."""
    return candidates_per_night * median_seconds / 60.0
