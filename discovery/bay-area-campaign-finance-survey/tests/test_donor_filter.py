import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import donor_filter as df  # noqa: E402
import survey_lib as lib  # noqa: E402


def reply(*kinds):
    return json.dumps({"kinds": [{"n": i, "kind": k, "why": "x"} for i, k in enumerate(kinds, 1)]})


class ParseReplyTests(unittest.TestCase):
    def test_reads_one_kind_per_entry_in_order(self):
        self.assertEqual([k for k, _ in df.parse_reply(reply("person", "vendor", "union"), 3)], ["person", "vendor", "union"])

    def test_text_around_the_json_is_ignored(self):
        self.assertEqual(df.parse_reply("Here: " + reply("business") + " done", 1)[0][0], "business")

    def test_an_unknown_kind_is_an_error_not_a_guess(self):
        with self.assertRaises(df.DonorFilterError):
            df.parse_reply(reply("person", "wizard"), 2)

    def test_a_reply_that_leaves_an_entry_out_is_an_error(self):
        with self.assertRaises(df.DonorFilterError):
            df.parse_reply(reply("person"), 2)

    def test_a_reply_that_is_not_json_is_an_error(self):
        with self.assertRaises(df.DonorFilterError):
            df.parse_reply("I cannot tell", 1)

    def test_donor_and_other_kinds_do_not_overlap(self):
        self.assertFalse(set(df.DONOR_KINDS) & set(df.OTHER_KINDS))
        self.assertEqual(set(df.KINDS), set(df.DONOR_KINDS) | set(df.OTHER_KINDS))


class PromptTests(unittest.TestCase):
    def test_prompt_numbers_entries_and_carries_the_fields(self):
        p = df.build_prompt("Hayward", [{"name": "Pacific Printing", "rows": 5, "total": 44772, "description": "Mailer"},
                                        {"name": "Jane Roe", "rows": 2, "total": 1000.4, "to": "Yes on K"}])
        self.assertIn("1. Pacific Printing | 5 rows, $44,772 | description: Mailer", p)
        self.assertIn("2. Jane Roe | 2 rows, $1,000 | largest receiving committee: Yes on K", p)
        self.assertIn('jurisdiction="Hayward"', p)

    def test_the_model_is_named_in_one_setting_with_a_default(self):
        old = os.environ.pop("DONOR_FILTER_MODEL", None)
        try:
            self.assertEqual(df.settings()["model"], df.DEFAULT_MODEL)
            os.environ["DONOR_FILTER_MODEL"] = "some-other-model"
            self.assertEqual(df.settings()["model"], "some-other-model")
        finally:
            os.environ.pop("DONOR_FILTER_MODEL", None)
            if old is not None:
                os.environ["DONOR_FILTER_MODEL"] = old

    def test_no_key_fails_loudly(self):
        old = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            with self.assertRaises(df.DonorFilterError):
                df.DonorFilter()
        finally:
            if old is not None:
                os.environ["ANTHROPIC_API_KEY"] = old


class RuleTests(unittest.TestCase):
    def test_labels_and_government_bodies_are_removed(self):
        for name, kind in (("Previous Balance", "label"), ("Non CA candidates and Committees", "label"),
                           ("Federal and Out-of-State Expenditures", "label"), ("United States Treasury", "government"),
                           ("City of Berkeley", "government"), ("USPS", "government"), ("Pacific Printing, Inc.", "vendor")):
            self.assertEqual(lib.non_donor_reason(name)[0], kind, name)

    def test_donors_are_left_for_the_model(self):
        for name in ("Hayward Police Officers Association", "National Association of Realtors", "Sophia Collier",
                     "Service Employees International Union Local 1021"):
            self.assertIsNone(lib.non_donor_reason(name), name)


class PoolAndRankTests(unittest.TestCase):
    ROWS = [
        {"name": "REVITALIZE EAST BAY COMMITTEE", "amount": 500, "date": "2024-02-01T00:00:00", "filerName": "Yes on A", "transactionType": 0},
        {"name": "Revitalize East Bay Committee", "amount": 700, "date": "2024-03-01T00:00:00", "filerName": "Yes on A", "transactionType": 0},
        {"name": "Previous Balance", "amount": 5000, "date": "2024-01-01T00:00:00"},
        {"name": "Mail House", "amount": 900, "date": "2024-04-01T00:00:00", "description": "Mailer", "transactionType": 6},
        {"name": "National Association of Realtors", "amount": 300, "date": "2024-05-01T00:00:00"},
        {"name": "National Association of REALTORS", "amount": 200, "date": "2024-05-02T00:00:00"},
    ]

    def test_names_differing_in_case_are_one_giver(self):
        pool = lib.giver_pool(self.ROWS)
        self.assertEqual([p["total"] for p in pool], [5000, 1200, 900, 500])
        rev = pool[1]
        self.assertEqual((rev["rows"], rev["to"], rev["types"]), (2, "Yes on A", {"0": 2}))

    def test_rank_removes_what_rules_and_model_remove(self):
        pool = lib.giver_pool(self.ROWS)
        kinds = {pool[1]["name"]: ("political_committee", ""), "Mail House": ("vendor", "paid for mail"),
                 "National Association of Realtors": ("trade_association", "")}
        kept, dropped = lib.rank_donors(pool, kinds, set(df.DONOR_KINDS))
        self.assertEqual([k["total"] for k in kept], [1200, 500])
        self.assertEqual(sorted((d["name"], d["by"]) for d in dropped), [("Mail House", "model"), ("Previous Balance", "rule")])

    def test_a_name_the_model_did_not_answer_is_dropped_as_unread(self):
        kept, dropped = lib.rank_donors([{"name": "Jane Roe", "rows": 1, "total": 5.0}], {}, set(df.DONOR_KINDS))
        self.assertEqual(kept, [])
        self.assertEqual(dropped[0]["kind"], "unread")

    def test_merge_joins_a_group_and_leaves_others_not_looked_up(self):
        kept = [{"name": "National Association of Realtors", "kind": "trade_association", "rows": 2, "total": 320000.0},
                {"name": "California Association of REALTORS Issues Mobilization PAC", "kind": "political_committee", "rows": 4, "total": 100000.0},
                {"name": "Jane Roe", "kind": "person", "rows": 1, "total": 50.0}]
        donors = lib.merge_donors(kept, "Redwood City")
        self.assertEqual(donors[0]["rows"], 6)
        self.assertEqual(donors[0]["total"], 420000.0)
        self.assertEqual(donors[0]["cls"], "A")
        self.assertEqual((donors[1]["donor"], donors[1]["cls"]), ("Jane Roe", "not looked up"))

    def test_a_group_limited_to_cities_does_not_apply_elsewhere(self):
        self.assertIsNotNone(lib.classify_donor("Oakland Firefighters Local 55", "Oakland"))
        self.assertIsNone(lib.classify_donor("Hayward Firefighters Political Action Committee", "Hayward"))


if __name__ == "__main__":
    unittest.main()
