import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import registry  # noqa: E402
import survey_lib as lib  # noqa: E402

RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel><title>Filing log</title>
<item><title>FPPC 460 Example Committee</title><link>https://netfile.com/x/1</link><pubDate>Mon, 02 Nov 2026 10:00:00 GMT</pubDate></item>
<item><title>FPPC 497 Another</title><link>https://netfile.com/x/2</link></item>
</channel></rss>"""


class RegistryTests(unittest.TestCase):
    def test_every_bay_area_county_and_city_is_listed_once(self):
        rows = registry.rows()
        self.assertEqual(sum(r["kind"] == "county" for r in rows), 9)
        self.assertEqual(sum(r["kind"] == "city" for r in rows), 100)  # San Francisco is the ninth county's city
        names = [(r["name"], r["kind"]) for r in rows]
        self.assertEqual(len(names), len(set(names)))

    def test_cities_per_county(self):
        counts = lib.count_by([r for r in registry.rows() if r["kind"] == "city"], "county")
        self.assertEqual(counts["Alameda"], 14)
        self.assertEqual(counts["Contra Costa"], 19)
        self.assertEqual(counts["San Mateo"], 20)
        self.assertEqual(counts["Santa Clara"], 15)

    def test_netfile_rows_with_a_code_have_no_spaces_and_a_known_basis(self):
        for r in registry.rows():
            self.assertIn(r["basis"], ("read", "excerpt-third-party", "none"))
            self.assertNotIn(" ", r["aid"])
            if r["aid"] and r["system"] == "netfile":
                self.assertTrue(r["portal_url"], r["name"])


class LibTests(unittest.TestCase):
    def test_filing_log_items(self):
        items = lib.parse_filing_log(RSS)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["title"], "FPPC 460 Example Committee")
        self.assertTrue(items[0]["date"].startswith("Mon, 02 Nov 2026"))

    def test_html_error_page_is_not_an_empty_feed(self):
        with self.assertRaises(ValueError):
            lib.parse_filing_log("<html><body>401 A valid session is required</body></html>")
        with self.assertRaises(ValueError):
            lib.parse_filing_log("not xml at all")

    def test_pick_column_prefers_earlier_pattern(self):
        cols = ["filing_id", "Filer_NamL", "Tran_Amt1", "Tran_Date"]
        self.assertEqual(lib.pick_column(cols, [r"filer.?nam"]), "Filer_NamL")
        self.assertEqual(lib.pick_column(cols, [r"amount", r"tran.?amt.?1"]), "Tran_Amt1")
        self.assertIsNone(lib.pick_column(cols, [r"zzz"]))

    def test_vendor_of(self):
        self.assertEqual(lib.vendor_of("https://public.netfile.com/pub2/?aid=COAK"), "NetFile")
        self.assertEqual(lib.vendor_of("https://www.southtechhosting.com/SanJoseCity/x"), "SouthTech")
        self.assertEqual(lib.vendor_of("https://www.dalycity.org/1107/x"), "www.dalycity.org")

    def test_markers(self):
        text = "These reports are updated overnight. Export Amended Most Recently amended version"
        self.assertEqual(lib.page_markers(text), ["updated overnight", "export amended / all versions"])

    def test_netfile_urls(self):
        urls = lib.netfile_urls("COAK")
        self.assertTrue(urls["filing_log"].endswith("/rss/COAK/campaign.xml"))

    def test_normalize_donor(self):
        self.assertEqual(lib.normalize_donor("Salesforce, Inc.", ""), ("salesforce", ""))
        self.assertEqual(lib.normalize_donor("LARSEN", "Christian A."), ("larsen", "christian"))

    def test_soql_quote_escapes(self):
        self.assertEqual(lib.soql_quote("O'Brien"), "'O''Brien'")

    def test_md_table_escapes_pipes(self):
        out = lib.md_table(["a", "b"], [["x|y", None]])
        self.assertIn("x\\|y", out)


if __name__ == "__main__":
    unittest.main()
