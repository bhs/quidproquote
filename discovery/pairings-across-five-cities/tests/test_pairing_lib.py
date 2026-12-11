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


class DonorMatchTests(unittest.TestCase):
    LOCAL_55 = [r"^(?=.*\b(?:IAFF|FIRE ?FIGHTERS?)\b)(?=.*\bLOCAL 55\b)"]
    LOOSE = [r"\b(?:IAFF|FIRE ?FIGHTERS?)\b"]

    def test_international_association_is_not_counted_as_the_local(self):
        gifts = [gift(donor="IAFF, Local 55 Political Action Committee"), gift(donor="International Assoc of Firefighters", amount=500),
                 gift(donor="International Association of Fire Fighters Local 55 PAC"), gift(donor="Plumbers Local 55")]
        confirmed, unconfirmed = pl.split_donor_gifts(gifts, self.LOCAL_55, self.LOOSE)
        self.assertEqual(len(confirmed), 2)
        self.assertEqual([g["amount"] for g in unconfirmed], [500])

    def test_other_seiu_union_is_not_local_1021(self):
        patterns = ["SERVICE EMPLOYEES INTERNATIONAL UNION LOCAL 1021", r"\bSEIU (?:LOCAL )?1021\b"]
        gifts = [gift(donor="SEIU United Healthcare Workers West Political Action Committee"),
                 gift(donor="Service Employees International Union Local 1021 Candidate PAC"),
                 gift(donor="Service Employees International Union, Local 1021"), gift(donor="SEIU 1021")]
        self.assertEqual(len(pl.match_donor(gifts, patterns)), 3)

    def test_committee_of_another_pair_of_candidates_is_not_matched(self):
        gifts = [gift(committee="Albany Forward, Lopez and Tiedemann for Council 2026"),
                 gift(committee="Albany Forward, Tiedemann and Jordan for Council 2024")]
        self.assertEqual(len(pl.match_committees(gifts, [r"\bLOPEZ\b"])), 1)


class TranscriptSourceTests(unittest.TestCase):
    def test_meeting_id_from_openpublica_address(self):
        url = "https://www.openpublica.com/meetings/redwoodcity-california-city-council-2026-07-07-6a52087427ff3f6fe67d8a7c"
        self.assertEqual(pl.openpublica_meeting_id(url), "6a52087427ff3f6fe67d8a7c")
        self.assertEqual(pl.openpublica_meeting_id("https://example.org/meeting/1"), "")

    def test_transcript_json_is_flattened_in_order(self):
        data = {"segments": [{"start": 1, "text": "Council Member Howard."}, {"start": 3, "text": "Thank\nyou."}]}
        self.assertEqual(pl.flatten_transcript_json(data), "Council Member Howard. Thank you.")
        self.assertEqual(pl.flatten_transcript_json({"a": 1}), "")

    def test_transcript_held_twice_is_read_once(self):
        lines = ["Line %d of the meeting, said once and long enough to count. " % i * 4 for i in range(60)]
        once = pl.flatten_transcript_json({"segments": [{"text": t} for t in lines]})
        twice = pl.flatten_transcript_json({"segments": [{"text": t} for t in lines + lines]})
        beside_full = pl.flatten_transcript_json({"text": once, "segments": [{"text": t} for t in lines]})
        self.assertEqual(twice, once)
        self.assertEqual(beside_full, once)
        # Short repeats are real speech, not a second copy.
        self.assertEqual(pl.flatten_transcript_json({"segments": [{"text": "Okay."}, {"text": "Okay."}]}), "Okay. Okay.")

    def test_jsonld_transcript_survives_where_strip_markup_drops_it(self):
        html = '<p>Summary</p><script type="application/ld+json">{"@type":"VideoObject","transcript":"Okay. Good evening."}</script>'
        self.assertNotIn("Good evening", pl.strip_markup(html))
        self.assertEqual(pl.jsonld_transcript(html), "Okay. Good evening.")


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


class NewsQuoteTests(unittest.TestCase):
    ARTICLE = ("Council member Diane Howard said she did not support the ordinance. "
               "\u201cMore inventory will help bring the costs down, not punishing the very people who are providing the housing,\u201d she said. "
               "Council member Isabella Chu also opposed it." + " filler" * 400 + " Mayor Lee spoke last.")

    def test_quote_in_curly_quotes_and_the_speaker_beside_it(self):
        span = pl.find_quote(self.ARTICLE, "More inventory will help bring the costs down, not punishing the very people who are providing the housing")
        self.assertIsNotNone(span)
        self.assertEqual(pl.named_near(self.ARTICLE, span, ["Howard"]), "Howard")

    def test_a_name_far_from_the_quote_does_not_credit_it(self):
        span = pl.find_quote(self.ARTICLE, "More inventory will help bring the costs down")
        self.assertIsNone(pl.named_near(self.ARTICLE, span, ["Lee"]))

    def test_changed_words_are_not_found(self):
        self.assertIsNone(pl.find_quote(self.ARTICLE, "More inventory will bring costs down"))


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

    def test_candidate_passages_carry_the_text_before_the_cue(self):
        text = "Thank you, Mayor.   That is all.\nSupervisor Rodoni. I support the child care initiative. " + "y " * 50
        leads = pl.candidate_passages(text, "Rodoni", ["child care"])
        self.assertEqual(leads[0][2], "Thank you, Mayor. That is all.")

    def test_shared_words_are_literal(self):
        self.assertEqual(pl.shared_words("two fire engines are needed", "This fire engine is 24 years old"), ["FIRE"])


if __name__ == "__main__":
    unittest.main()
