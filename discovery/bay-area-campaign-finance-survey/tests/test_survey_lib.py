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


class RegistryRecordTests(unittest.TestCase):
    def test_systems_are_known_and_counts_match_the_findings(self):
        counts = lib.count_by(registry.rows(), "system")
        self.assertEqual(set(counts), {"netfile", "southtech", "own-site", "unknown"})
        self.assertEqual((counts["netfile"], counts["southtech"], counts["own-site"], counts["unknown"]), (47, 9, 8, 45))

    def test_every_county_has_a_source(self):
        for r in registry.rows():
            if r["kind"] == "county":
                self.assertNotEqual(r["system"], "unknown", r["name"])

    def test_unknown_rows_have_no_basis_and_no_code(self):
        for r in registry.rows():
            if r["system"] == "unknown":
                self.assertEqual(r["basis"], "none", r["name"])

    def test_read_rows_have_an_address(self):
        for r in registry.rows():
            if r["basis"] == "read":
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

    def test_southtech_guess_follows_known_addresses(self):
        self.assertEqual(lib.southtech_guess("American Canyon", "city"),
                         "https://www.southtechhosting.com/AmericanCanyonCity/CampaignDocsWebRetrieval/")
        self.assertEqual(lib.southtech_guess("County of Napa", "county"),
                         "https://www.southtechhosting.com/NapaCounty/CampaignDocsWebRetrieval/")
        self.assertEqual(lib.southtech_guess("St. Helena", "city"),
                         "https://www.southtechhosting.com/StHelenaCity/CampaignDocsWebRetrieval/")

    def test_campaigndocs_marker(self):
        self.assertEqual(lib.page_markers("<title>CampaignDocs eRetrieval</title>"), ["campaigndocs"])

    def test_oakland_roster_is_mayor_plus_eight_seats(self):
        offices = [o["office"] for o in lib.OAKLAND_OFFICIALS]
        self.assertEqual(len(offices), 9)
        self.assertEqual(len(set(offices)), 9)
        self.assertEqual(sum(o.startswith("Council District") for o in offices), 7)
        self.assertIn("Councilmember At Large", offices)

    def test_soql_quote_escapes(self):
        self.assertEqual(lib.soql_quote("O'Brien"), "'O''Brien'")

    def test_md_table_escapes_pipes(self):
        out = lib.md_table(["a", "b"], [["x|y", None]])
        self.assertIn("x\\|y", out)


class CityProfileTests(unittest.TestCase):
    def test_between_five_and_ten_cities_with_small_and_medium_among_them(self):
        profiles = lib.CITY_PROFILES
        self.assertTrue(5 <= len(profiles) <= 10)
        sizes = {p["size"] for p in profiles}
        self.assertEqual(sizes, {"large", "medium", "small"})
        self.assertEqual(len({p["city"] for p in profiles}), len(profiles))

    def test_every_official_has_the_fields_the_matching_needs(self):
        for p in lib.CITY_PROFILES:
            self.assertGreaterEqual(len(p["officials"]), 5, p["city"])
            for o in p["officials"]:
                for key in ("name", "office", "first", "last"):
                    self.assertTrue(o[key], (p["city"], o))

    def test_netfile_codes_agree_with_the_registry(self):
        codes = {r["name"]: r["aid"] for r in registry.rows() if r["system"] == "netfile"}
        for p in lib.CITY_PROFILES:
            if p["aid"]:
                self.assertEqual(codes.get(p["city"]), p["aid"], p["city"])

    def test_san_jose_has_no_netfile_code(self):
        san_jose = [p for p in lib.CITY_PROFILES if p["city"] == "San Jose"][0]
        self.assertEqual(san_jose["aid"], "")


class CommitteeMatchTests(unittest.TestCase):
    OFFICIAL = {"name": "Zac Unger", "office": "Council District 1", "first": "Zac", "last": "Unger"}

    def test_names_are_normalised(self):
        self.assertEqual(lib.norm_name("Zermeño, Francisco"), "ZERMENO FRANCISCO")
        self.assertEqual(lib.norm_name("Shoshana O'Keefe"), "SHOSHANA OKEEFE")

    def test_first_and_last_name_is_the_stronger_match(self):
        self.assertEqual(lib.committee_match("Zac Unger for Oakland City Council 2024", self.OFFICIAL), "first and last name")
        self.assertEqual(lib.committee_match("Reelect Unger for Oakland 2026", self.OFFICIAL), "surname only")
        self.assertIsNone(lib.committee_match("Oakland Firefighters for Safety", self.OFFICIAL))

    def test_a_surname_inside_another_word_is_not_a_match(self):
        lee = {"name": "Barbara Lee", "office": "Mayor", "first": "Barbara", "last": "Lee"}
        self.assertIsNone(lib.committee_match("Leeward Neighbors for Parks", lee))
        self.assertEqual(lib.committee_match("Friends of Lee for Mayor", lee), "surname only")

    def test_committee_kinds_are_readings_of_the_name(self):
        self.assertEqual(lib.committee_kind("Mayor Barbara Lee 2025 Officeholder Account"), "officeholder")
        self.assertEqual(lib.committee_kind("No on Measure R"), "ballot measure")
        self.assertEqual(lib.committee_kind("Citizens Supporting Zac Unger, Sponsored by Local 55"), "outside or independent")
        self.assertEqual(lib.committee_kind("Zac Unger for City Council 2024"), "campaign")

    def test_summary_and_matching(self):
        rows = [{"filerName": "Zac Unger for Oakland 2024", "amount": "100", "date": "2024-03-01T00:00:00"},
                {"filerName": "Zac Unger for Oakland 2024", "amount": 250.5, "date": "2024-01-15"},
                {"filerName": "Other Committee", "amount": 5, "date": "2024-02-01"},
                {"filerName": "", "amount": 9, "date": "2024-02-01"}]
        by = lib.summarise_by_filer(rows, "filerName", "amount", "date")
        self.assertEqual(set(by), {"Zac Unger for Oakland 2024", "Other Committee"})
        self.assertEqual(by["Zac Unger for Oakland 2024"], {"rows": 2, "total": 350.5, "first": "2024-01-15", "last": "2024-03-01"})
        matched = lib.match_officials([self.OFFICIAL], by)
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0]["committee"], "Zac Unger for Oakland 2024")
        self.assertEqual(matched[0]["rows"], 2)


class Connect2AndLegistarTests(unittest.TestCase):
    def test_year_route_is_found_and_firstyear_is_not_mistaken_for_it(self):
        spec = {"paths": {"/public/campaign/export/cal201/transaction/firstyear/{Aid}": {},
                          "/public/campaign/export/cal201/transaction/year/{Aid}/{Year}": {},
                          "/public/list/filing/rss/{AID}": {}}}
        self.assertEqual(lib.connect2_year_route(spec), "/public/campaign/export/cal201/transaction/year/{Aid}/{Year}")
        self.assertIsNone(lib.connect2_year_route({"paths": {"/x": {}}}))
        self.assertIsNone(lib.connect2_year_route("not a document"))

    def test_fill_route(self):
        self.assertEqual(lib.fill_route("/t/year/{Aid}/{Year}", "HWD", 2026), "/t/year/HWD/2026")

    def test_council_body_is_the_council_not_a_committee_of_it(self):
        bodies = [{"BodyName": "City Council - Closed Session"}, {"BodyName": "Finance Committee of the City Council"},
                  {"BodyName": "City Council"}, {"BodyName": "Planning Commission"}]
        self.assertEqual(lib.council_body(bodies)["BodyName"], "City Council")
        self.assertIsNone(lib.council_body([{"BodyName": "Planning Commission"}]))

    def test_current_members_drop_ended_terms(self):
        records = [{"OfficeRecordFullName": "A Member", "OfficeRecordTitle": "Mayor", "OfficeRecordEndDate": "2026-12-08T00:00:00"},
                   {"OfficeRecordFullName": "B Former", "OfficeRecordTitle": "Member", "OfficeRecordEndDate": "2024-12-10T00:00:00"},
                   {"OfficeRecordFullName": "C Open", "OfficeRecordTitle": "Member", "OfficeRecordEndDate": None}]
        names = [m["name"] for m in lib.current_members(records, "2026-12-05")]
        self.assertEqual(names, ["A Member", "C Open"])

    def test_roster_diff(self):
        officials = [{"name": "Zac Unger", "first": "Zac", "last": "Unger"}, {"name": "Ken Houston", "first": "Ken", "last": "Houston"}]
        members = [{"name": "Zac Unger"}, {"name": "Someone Else"}]
        self.assertEqual(lib.roster_diff(officials, members), (["Ken Houston"], ["Someone Else"]))


class DonorRubricTests(unittest.TestCase):
    TOP = [{"last": "Service Employees International Union Local 1021 Issues PAC", "first": "", "total": "817000"},
           {"last": "Service Employees International Union Local 1021 Candidate PAC", "first": "", "total": "186500"},
           {"last": "Rock", "first": "Arthur", "total": "200800"},
           {"last": "Dreyfuss", "first": "Philip", "total": "1025065"},
           {"last": "Foundational Oakland Unites (Nonprofit 501(c) (4))", "first": "", "total": "195000"},
           {"last": "California Teachers Association - Association for Better Citizenship", "first": "", "total": "186300"},
           {"last": "Unknown Giver LLC", "first": "", "total": "1000"}]

    def test_classes_are_the_four_of_the_rubric(self):
        for g in lib.DONOR_GROUPS:
            self.assertIn(g["cls"], "ABCD")
            self.assertTrue(g["bullets"], g["entity"])
            if g["cls"] != "D":
                self.assertTrue(g["sources"], g["entity"])

    def test_lines_of_one_donor_are_grouped(self):
        entities, classes = lib.tally_donors(self.TOP)
        self.assertEqual(entities["Service Employees International Union Local 1021"]["lines"], 2)
        self.assertEqual(entities["Philip Dreyfuss (and his committee Foundational Oakland Unites)"]["lines"], 2)
        self.assertEqual(classes["A"]["entities"], 1)
        self.assertEqual(classes["C"]["entities"], 2)
        self.assertEqual(classes["D"]["entities"], 1)
        self.assertEqual(classes["unclassified"]["entities"], 1)
        self.assertAlmostEqual(classes["A"]["total"], 1003500.0)

    def test_a_giver_matching_no_group_is_unclassified_not_dropped(self):
        entities, _ = lib.tally_donors([{"last": "Zed", "first": "Q", "total": 5}])
        self.assertEqual(entities["Q Zed"]["cls"], "unclassified")


if __name__ == "__main__":
    unittest.main()
