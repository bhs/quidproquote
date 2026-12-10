import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import pairing_lib as pl  # noqa: E402


def gift(committee="Ann Lee for Council 2026", donor="Fire Fighters Local 9", amount=1000, date="2026-03-01",
         filed="2026-04-01", form="A", tran_id="", version=0):
    return {"committee": committee, "donor": donor, "amount": amount, "date": date, "filed": filed, "form": form,
            "filing_id": "", "tran_id": tran_id, "version": version}


class DedupeTests(unittest.TestCase):
    def test_late_row_repeating_schedule_a_counts_once(self):
        kept, dropped = pl.dedupe_gifts([gift(form="L", filed="2026-03-02"), gift(form="A", filed="2026-04-01")])
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["form"], "A")
        self.assertEqual(dropped["late-contribution row repeating a Schedule A row"], 1)

    def test_same_transaction_in_two_reports_counts_once(self):
        kept, dropped = pl.dedupe_gifts([gift(tran_id="7", filed="2026-04-01"), gift(tran_id="7", filed="2026-07-01"),
                                         gift(tran_id="8", amount=500)])
        self.assertEqual(sorted(g["amount"] for g in kept), [500, 1000])
        self.assertEqual(sum(dropped.values()), 1)

    def test_amended_version_wins(self):
        kept, _ = pl.dedupe_gifts([gift(tran_id="7", version=0, amount=900), gift(tran_id="7", version=1, amount=900)])
        self.assertEqual(kept[0]["version"], 1)

    def test_different_dates_are_different_gifts(self):
        kept, _ = pl.dedupe_gifts([gift(date="2026-03-01"), gift(date="2026-05-01")])
        self.assertEqual(len(kept), 2)


class TotalsTests(unittest.TestCase):
    def test_totals_stay_per_committee(self):
        totals = pl.committee_totals([gift(committee="A", amount=100), gift(committee="A", amount=50, date="2026-01-02"),
                                      gift(committee="B", amount=70)])
        self.assertEqual(totals["A"]["total"], 150)
        self.assertEqual(totals["A"]["first"], "2026-01-02")
        self.assertEqual(totals["B"]["total"], 70)
        self.assertEqual(set(totals), {"A", "B"})

    def test_donor_and_committee_patterns(self):
        gifts = [gift(donor="IAFF Local 55"), gift(donor="Previous Balance"), gift(committee="Other for Mayor")]
        self.assertEqual(len(pl.match_donor(gifts, [r"\bLOCAL 55\b"])), 1)
        self.assertEqual(len(pl.match_committees(gifts, [r"\bLEE\b"])), 2)


class RowReadingTests(unittest.TestCase):
    def test_socrata_row(self):
        g = pl.socrata_gift({"filer_naml": "Ann Lee for Council", "tran_naml": "Local 9", "tran_namf": "Fire",
                             "tran_amt1": "250.00", "tran_date": "2026-01-05T00:00:00.000", "rpt_date": "2026-02-01T00:00:00.000",
                             "tran_id": "5", "report_num": "1"})
        self.assertEqual((g["donor"], g["amount"], g["date"], g["filed"], g["version"]), ("Fire Local 9", 250.0, "2026-01-05", "2026-02-01", 1.0))

    def test_netfile_row_form_from_label(self):
        row = {"filerName": "X", "name": "Y", "amount": "10", "date": "2026-01-01T00:00:00", "transactionType": 20}
        self.assertEqual(pl.netfile_gift(row, {20: "F497P1 (Late contributions received)"})["form"], "L")
        self.assertEqual(pl.netfile_gift(row, {20: "F460A (Monetary contributions)"})["form"], "A")


class QuoteTests(unittest.TestCase):
    TEXT = "Councilmember Fife.\n\nThank you. On behalf of the budget team,\nwe're adding 2.36 million to replace two fire engines\nand more."

    def test_quote_ignores_case_punctuation_and_line_breaks(self):
        span = pl.find_quote(self.TEXT, "We're adding 2.36 million to replace two fire engines")
        self.assertIsNotNone(span)
        before, quote, _ = pl.quote_context(self.TEXT, span)
        self.assertIn("Councilmember Fife", before)
        self.assertTrue(quote.startswith("we're adding"))

    def test_changed_words_are_not_found(self):
        self.assertIsNone(pl.find_quote(self.TEXT, "we're adding 3 million to replace two fire engines"))

    def test_candidate_passages_follow_the_cue(self):
        text = "x " * 50 + "Supervisor Rodoni. I support the child care initiative. " + "y " * 50
        leads = pl.candidate_passages(text, "Rodoni", ["child care"])
        self.assertEqual(len(leads), 1)
        self.assertIn("child care initiative", leads[0][1])

    def test_shared_words_are_literal(self):
        self.assertEqual(pl.shared_words("two fire engines are needed", "This fire engine is 24 years old"), ["FIRE"])


if __name__ == "__main__":
    unittest.main()
