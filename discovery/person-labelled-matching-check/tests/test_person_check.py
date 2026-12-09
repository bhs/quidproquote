import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import matches  # noqa: E402
import people  # noqa: E402
import report as rp  # noqa: E402
import sample as sm  # noqa: E402

METHODS = rp.METHOD_ORDER


def item(pid, kind="candidate", proposed=(), qi=0, pi=0, ai=None):
    prop = {m: (m in proposed) for m in METHODS}
    return {"id": pid, "kind": kind, "qi": qi, "pi": pi, "text": "TEXT " + pid, "prop": prop, "ai": ai,
            "lex": {}, "emb": None}


def write_labels(folder, name, **doc):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        json.dump(doc, f)


class Ids(unittest.TestCase):
    def test_opaque_id_is_stable_and_says_nothing(self):
        a = people.opaque_id("q1|P1")
        self.assertEqual(a, people.opaque_id("q1|P1"))
        self.assertNotEqual(a, people.opaque_id("q1|P2"))
        self.assertTrue(a.startswith("L") and len(a) == 9)


class Loading(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.ids = {people.opaque_id(p): p for p in ("a|P1", "b|P1", "c|P1")}
        self.oid = people.opaque_id

    def test_reads_labels_times_and_ignores_bad_values_and_unknown_ids(self):
        write_labels(self.dir, "x.json", labeler="X", blind_attested=True,
                     labels={self.oid("a|P1"): "real", self.oid("b|P1"): "maybe", "Lunknown": "real"},
                     stances={self.oid("a|P1"): "agrees"}, seconds={self.oid("a|P1"): 41.5},
                     speakers={self.oid("a|P1"): "official"})
        labelers, excluded = people.load_person_labels(self.dir, self.ids)
        self.assertEqual(excluded, [])
        rec = labelers["X"]
        self.assertEqual(rec["labels"], {"a|P1": "real"})
        self.assertEqual(rec["stances"], {"a|P1": "agrees"})
        self.assertEqual(rec["seconds"], {"a|P1": 41.5})
        self.assertEqual(rec["unknown_ids"], 1)

    def test_a_file_without_the_blind_attestation_is_not_used(self):
        write_labels(self.dir, "y.json", labeler="Y", labels={self.oid("a|P1"): "real"})
        labelers, excluded = people.load_person_labels(self.dir, self.ids)
        self.assertEqual(labelers, {})
        self.assertEqual(excluded[0][0], "y.json")

    def test_missing_folder_is_no_labels(self):
        self.assertEqual(people.load_person_labels(os.path.join(self.dir, "none"), self.ids), ({}, []))


class Scoring(unittest.TestCase):
    def labelers(self):
        base = {"stances": {}, "speakers": {}, "seconds": {}, "notes": {}, "file": "f"}
        return {"A": dict(base, labels={"p1": "real", "p2": "none", "p3": "real"},
                          stances={"p1": "agrees", "p3": "opposes"}, seconds={"p1": 30, "p2": 10, "p3": 400}),
                "B": dict(base, labels={"p1": "real", "p2": "loose"}, stances={"p1": "agrees"}, seconds={"p1": 50})}

    def test_consensus_takes_the_lower_middle(self):
        lv = people.consensus(self.labelers())
        self.assertEqual(lv, {"p1": "real", "p2": "none", "p3": "real"})

    def test_method_scores_count_real_missed_and_estimate(self):
        items = [item("p1", proposed=("keyword",)), item("p2", proposed=("keyword",)), item("p3")]
        level = {"p1": "real", "p2": "none", "p3": "real"}
        s = people.method_scores(items, level, {"p1": "official"}, {"keyword": 10})["keyword"]
        self.assertEqual((s["proposed_labelled"], s["real"], s["none"]), (2, 1, 1))
        self.assertEqual(s["real_missed"], 1)
        self.assertEqual(s["real_with_official_speaker"], 1)
        self.assertAlmostEqual(s["estimated_real_in_all"], 5.0)
        self.assertTrue(s["estimated_real_range"][0] < 5.0 < s["estimated_real_range"][1])

    def test_a_method_not_run_on_an_item_has_no_decision(self):
        it = item("p1")
        it["prop"]["embedding"] = None
        s = people.method_scores([it], {"p1": "real"}, {}, {})["embedding"]
        self.assertEqual(s["labelled_pairs_with_decision"], 0)

    def test_opposing_counts_only_real_or_loose_proposals(self):
        items = [item("p1", proposed=("anchor",)), item("p2", proposed=("anchor",))]
        out = people.opposing(items, {"p1": "opposes", "p2": "agrees"}, {"p1": "real", "p2": "none"})
        self.assertEqual((out["anchor"]["read"], out["anchor"]["opposes"], out["anchor"]["agrees"]), (1, 1, 0))

    def test_timing_caps_a_long_label_and_reports_medians(self):
        t = people.timing(self.labelers())
        self.assertEqual(t["all"]["n"], 4)
        self.assertEqual(t["over_cap"], 1)
        self.assertEqual(t["all"]["median"], (30 + 50) / 2)
        self.assertEqual(t["by_label"]["none"]["median"], 10)

    def test_disagreement_lists_pairs_that_differ(self):
        d = people.disagreement(self.labelers())[0]
        self.assertEqual((d["shared"], d["agree"]), (2, 1))
        self.assertEqual(d["differ"], [("p2", "none", "loose")])
        self.assertEqual(d["stance_shared"], 1)
        self.assertEqual(d["stance_agree"], 1)

    def test_stance_ties_are_disputed(self):
        labs = self.labelers()
        labs["B"]["stances"]["p1"] = "opposes"
        st = people.consensus_field(labs, "stances", {"p1": "real"}, only_levels=("real", "loose"))
        self.assertEqual(st["p1"], "disputed")


class Sample(unittest.TestCase):
    def items(self):
        its = [item("q%d|P1" % i, proposed=("keyword",)) for i in range(5)]
        its += [item("r%d|P1" % i, kind="random") for i in range(4)]
        its += [item("t|P1", kind="perturbed", proposed=("keyword",)), item("PROBE-H-same|P1", kind="probe", qi=None,
                                                                              proposed=("keyword",))]
        its.append(item("r9|P1", kind="random", proposed=("anchor",)))
        return its

    def test_sample_takes_at_most_n_per_method_plus_unproposed_controls(self):
        got = sm.build_sample(self.items(), per_method=3, controls=2)
        ids = [it["id"] for it in got]
        self.assertEqual(sum(1 for i in ids if i.startswith("q")), 3)
        self.assertNotIn("t|P1", ids)
        self.assertNotIn("PROBE-H-same|P1", ids)
        self.assertIn("r9|P1", ids)
        self.assertEqual(sum(1 for i in ids if i.startswith("r") and i != "r9|P1"), 2)

    def test_the_sheet_and_page_say_nothing_of_methods(self):
        quotes = [{"meeting_body": "Board", "meeting_date": "2026-07-07", "start": "00:01:02", "url": "http://x/q"}]
        quotes[0]["text"] = "SOME CAPTION"
        priorities = [{"donor": "Donor", "section": "S", "url": "http://x/p", "retrieved": "2026-10-29", "text": "PRIORITY"}]
        sample = sm.build_sample(self.items(), per_method=2, controls=1)
        sheet = sm.build_sheet(sample, quotes, priorities)
        page = sm.build_html(sheet)
        for word in ("keyword", "anchor", "embedding", "ai_judge", "proposed_by", "precision"):
            self.assertNotIn(word, json.dumps(sheet))
            self.assertNotIn(word, page.split("<script>")[0])
        self.assertIn("SOME CAPTION", page)
        self.assertEqual(set(sm.build_key(sample)), {p["id"] for p in sheet["pairs"]})

    def test_the_page_cannot_close_its_script_early(self):
        page = sm.build_html({"instructions": "x", "pairs": [{"id": "L1", "quote": {"text": "</script>"}, "priority": {}}]})
        self.assertEqual(page.count("</script>"), 1)


class Instances(unittest.TestCase):
    def test_instance_status_follows_people_not_the_machine(self):
        it = item("p1")
        base = {"level": {}, "stance": {}}
        self.assertEqual(matches.judge_instance(it, base)[0], "awaiting a person")
        self.assertEqual(matches.judge_instance(it, {"level": {"p1": "real"}, "stance": {"p1": "agrees"}})[0], "shown")
        self.assertEqual(matches.judge_instance(it, {"level": {"p1": "loose"}, "stance": {}})[0], "a person disagrees")
        self.assertEqual(matches.judge_instance(it, {"level": {"p1": "real"}, "stance": {"p1": "opposes"}})[0],
                         "a person disagrees")

    def test_a_setting_counts_only_when_chance_is_under_one(self):
        R = {"thresholds": {"keyword": 0.25, "anchor": 3, "embedding": None},
             "null_by_level": {"keyword": {0.25: 0.4}, "anchor": {3: 1.5}}}
        it = item("p1", proposed=("keyword", "anchor"))
        self.assertEqual([m for m, _, _ in matches.qualifying_methods(R, it)], ["keyword"])


if __name__ == "__main__":
    unittest.main()
