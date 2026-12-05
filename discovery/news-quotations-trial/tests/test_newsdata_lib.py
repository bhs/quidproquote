import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import newsdata_lib as nd
import report_lib
import run

ROSTER = run.load_roster()
BODY = (
    'SAN FRANCISCO — Mayor Daniel Lurie said the plan is working. "We are going to keep downtown clean and open '
    'for every small business," Lurie said at a news conference on Tuesday.\n'
    'Supervisor Connie Chan disagreed and said "no" and "stop".\n'
    '"This sentence has no speaker named at all in the nearby text of the page," the report read.'
)
ART = {"id": "a1", "title": "T", "url": "https://example.org/a", "outlet": "Example Times",
       "published_at": "2026-10-01 10:00:00", "summary": "short", "content": BODY, "outlet_url": "", "creator": []}


class JudgeTests(unittest.TestCase):
    def test_kept_quote_has_speaker_role_date_and_check(self):
        j = nd.evaluate_article(ART, None, ROSTER)
        kept = [q for q in j["quotes"] if q["kept"]]
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["speaker"], "Daniel Lurie")
        self.assertIn("Mayor", kept[0]["role_phrase"])
        self.assertEqual(j["checked_against"], "newsdata_content")
        self.assertTrue(kept[0]["quote"].startswith("We are going"))

    def test_paid_notice_is_not_article_text(self):
        art = dict(ART, content="ONLY AVAILABLE IN PAID PLANS")
        self.assertEqual(nd.full_text_state(art), "paid_notice")
        j = nd.evaluate_article(art, None, ROSTER)
        self.assertEqual(j["checked_against"], "none")
        self.assertFalse(any(q["kept"] for q in j["quotes"]))

    def test_summary_only_quote_is_rejected(self):
        art = dict(ART, content="", summary='Mayor Daniel Lurie said "we are going to keep downtown clean and open" in SF.')
        j = nd.evaluate_article(art, None, ROSTER)
        self.assertTrue(all("no_article_text_only_summary" in q["reasons"] for q in j["quotes"]))

    def test_unlisted_speaker_is_rejected(self):
        art = dict(ART, content='Mayor Jane Roe said, "we will build the new library by next spring, no matter what."')
        j = nd.evaluate_article(art, None, ROSTER)
        self.assertIn("speaker_not_on_roster", j["quotes"][0]["reasons"])

    def test_page_text_checks_quote_when_service_gives_none(self):
        page = nd.parse_page('<html><head><meta property="article:published_time" content="2026-10-02T08:00:00Z"></head>'
                             '<body><p>' + BODY.split("\n")[0] + '</p></body></html>')
        j = nd.evaluate_article(dict(ART, content=""), page, ROSTER)
        self.assertEqual(j["checked_against"], "publisher_page")
        self.assertEqual(j["date_page"], "2026-10-02T08:00:00Z")
        self.assertTrue(any(q["kept"] for q in j["quotes"]))


class VerificationTests(unittest.TestCase):
    def test_kept_quote_is_rechecked_against_full_text_and_keeps_printed_punctuation(self):
        body = ('Mayor Daniel Lurie said \u201cwe don\u2019t intend to wait for the state to act on housing,\u201d '
                'at San Francisco City Hall on Tuesday, according to the full report that runs on.')
        j = nd.evaluate_article(dict(ART, content=body), None, ROSTER)
        kept = [q for q in j["quotes"] if q["kept"]]
        self.assertEqual(len(kept), 1)
        self.assertIn("don\u2019t", kept[0]["quote"])
        self.assertTrue(kept[0]["verification"]["verified"])
        self.assertEqual(kept[0]["verification"]["source"], "newsdata_content")

    def test_text_no_longer_than_summary_verifies_nothing(self):
        v = nd.verify_against_full_text("we will build it", '"we will build it"', "newsdata_content",
                                        summary='"we will build it"')
        self.assertFalse(v["verified"])

    def test_words_outside_quotation_marks_do_not_verify(self):
        text = "Mayor Lurie said we will build the new library by next spring, no matter what. " * 3
        v = nd.verify_against_full_text("we will build the new library by next spring", text, "publisher_page")
        self.assertFalse(v["verified"])


class ClientTests(unittest.TestCase):
    def test_queries_fit_plan_limit(self):
        for item in nd.build_queries(ROSTER):
            self.assertLessEqual(len(item["q"]), nd.QUERY_LIMIT)

    def test_one_query_per_official(self):
        items = nd.build_official_queries(ROSTER)
        self.assertEqual(len(items), len(ROSTER))
        self.assertIn('"Daniel Lurie"', [i["q"] for i in items])

    def test_normalise_both_versions(self):
        v2 = nd.normalise_article({"url": "u", "published_at": "d", "source": {"name": "S"}, "meta_description": "m"})
        v1 = nd.normalise_article({"link": "u", "pubDate": "d", "source_name": "S", "description": "m"})
        self.assertEqual({k: v2[k] for k in ("url", "published_at", "outlet", "summary")},
                         {k: v1[k] for k in ("url", "published_at", "outlet", "summary")})

    def test_error_status_fails_loudly(self):
        with self.assertRaises(nd.NewsdataError):
            nd.search("k", "q", fetch=lambda url, params: {"status": "error", "results": {"message": "bad"}})


class ConfirmTests(unittest.TestCase):
    def test_page_gives_date_and_second_confirmation_without_changing_kept(self):
        j = nd.evaluate_article(ART, None, ROSTER)
        page = nd.parse_page('<html><head><meta property="article:published_time" content="2026-10-01T09:00:00Z">'
                             '</head><body><p>' + BODY.split("\n")[0] + '</p></body></html>')
        nd.confirm_on_page(j, page)
        kept = [q for q in j["quotes"] if q["kept"]]
        self.assertEqual(len(kept), 1)
        self.assertEqual(j["date_page"], "2026-10-01T09:00:00Z")
        self.assertTrue(kept[0]["verification"]["also_on_publisher_page"])


class ReportTests(unittest.TestCase):
    def test_coverage_counts_outlets_once_per_article(self):
        judged = [nd.evaluate_article(ART, None, ROSTER)]
        agg = report_lib.aggregate(judged, ROSTER)
        self.assertEqual(agg["coverage"]["San Francisco"]["outlets"]["Example Times"], 1)
        self.assertEqual(len(agg["kept"]), 1)


if __name__ == "__main__":
    unittest.main()
