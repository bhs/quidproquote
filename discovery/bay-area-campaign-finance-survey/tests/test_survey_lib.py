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
            self.assertIn(r["basis"], ("read", "probe", "excerpt-third-party", "none"))
            self.assertNotIn(" ", r["aid"])
            if r["aid"] and r["system"] == "netfile":
                self.assertTrue(r["portal_url"], r["name"])


class RegistryRecordTests(unittest.TestCase):
    def test_systems_are_known_and_counts_match_the_findings(self):
        counts = lib.count_by(registry.rows(), "system")
        self.assertEqual(set(counts), {"netfile", "southtech", "own-site", "unknown"})
        self.assertEqual((counts["netfile"], counts["southtech"], counts["own-site"], counts["unknown"]), (58, 20, 24, 7))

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


class RegistrySourceTests(unittest.TestCase):
    def test_probed_southtech_sites_are_in_the_table(self):
        probed = {r["name"] for r in registry.rows() if r["basis"] == "probe"}
        self.assertEqual(probed, {"Clayton", "Lafayette", "Orinda", "San Pablo", "St. Helena", "Belmont",
                                  "South San Francisco", "Rohnert Park", "Sebastopol"})
        for r in registry.rows():
            if r["basis"] == "probe":
                self.assertEqual(r["system"], "southtech", r["name"])
                self.assertIn("southtechhosting.com", r["portal_url"], r["name"])

    def test_ballot_book_cities_are_placed_or_still_unknown_with_a_reason(self):
        by_name = {r["name"]: r for r in registry.rows()}
        for name in lib.BALLOT_BOOK_CITIES:
            self.assertIn(name, by_name)
        self.assertEqual(by_name["Fairfax"]["system"], "own-site")
        self.assertEqual((by_name["Oakley"]["system"], by_name["Oakley"]["aid"]), ("netfile", "OAK"))
        self.assertEqual((by_name["Pinole"]["system"], by_name["Pinole"]["aid"]), ("netfile", "PIN"))
        self.assertEqual(by_name["Windsor"]["system"], "southtech")
        for name in ("Hercules", "Larkspur", "Yountville", "Calistoga", "Burlingame", "Millbrae", "Half Moon Bay", "Sonoma"):
            self.assertEqual(by_name[name]["system"], "netfile", name)
            self.assertTrue(by_name[name]["aid"], name)
        self.assertEqual(by_name["Martinez"]["system"], "netfile")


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


SPEC = {"paths": {
    "/public/campaign/search/transaction/query": {"post": {"requestBody": {"content": {"application/json": {
        "schema": {"$ref": "#/components/schemas/Query"}}}}}},
    "/public/campaign/agencies": {"get": {}},
    "/public/campaign/export/cal201/transaction/year": {"post": {}},
}, "components": {"schemas": {"Query": {"properties": {
    "Aid": {"type": "string"}, "agency": {"type": "integer"}, "pageSize": {"type": "integer"}, "unrelated": {"type": "string"}}}}}}


class Connect2RouteTests(unittest.TestCase):
    def test_routes_are_found_by_fragment(self):
        self.assertEqual(lib.route_containing(SPEC, "search/transaction/query"), "/public/campaign/search/transaction/query")
        self.assertIsNone(lib.route_containing(SPEC, "no/such/route"))
        self.assertEqual(lib.agency_routes(SPEC), ["/public/campaign/agencies"])

    def test_request_body_uses_the_properties_the_document_lists(self):
        values = {"aid": "COAK", "year": 2024, "pagesize": 1000, "currentpageindex": 0}
        body = lib.request_body(SPEC, "/public/campaign/search/transaction/query", values)
        self.assertEqual(body, {"Aid": "COAK", "pageSize": 1000})

    def test_request_body_falls_back_to_camel_case_names(self):
        body = lib.request_body(SPEC, "/public/campaign/export/cal201/transaction/year",
                                {"aid": "COAK", "year": 2024, "pagesize": 10, "currentpageindex": 1, "showsuperceded": False})
        self.assertEqual(body, {"aid": "COAK", "year": 2024, "pageSize": 10, "currentPageIndex": 1, "showSuperceded": False})


class AgencyMatchTests(unittest.TestCase):
    DATA = {"agencies": [
        {"id": 12, "shortcut": "HCS", "name": "City of Hercules"},
        {"id": 13, "shortcut": "CMAR", "name": "County of Marin"},
        {"id": 14, "shortcut": "LARK", "name": "City of Larkspur Electronic Filing System"},
        {"id": 15, "shortcut": "XX", "name": "Marin County Office of Education"}]}

    def test_records_are_read_from_a_wrapped_list(self):
        recs = lib.agency_records(self.DATA)
        self.assertEqual(recs[0], ("City of Hercules", "HCS", "12"))
        self.assertEqual(len(recs), 4)
        self.assertEqual(lib.agency_records("<html>"), [])

    def test_a_city_matches_its_own_name_only(self):
        recs = lib.agency_records(self.DATA)
        self.assertEqual([r[1] for r in lib.match_agency("Hercules", "city", recs)], ["HCS"])
        self.assertEqual([r[1] for r in lib.match_agency("Larkspur", "city", recs)], ["LARK"])
        self.assertEqual(lib.match_agency("Marin", "city", recs), [])
        self.assertEqual([r[1] for r in lib.match_agency("Marin", "county", recs)], ["CMAR"])
        self.assertEqual(lib.match_agency("Oakley", "city", recs), [])


class SearchBodyTests(unittest.TestCase):
    RECS = [("City of Oakland", "COAK", "7"), ("City of Hayward", "HWD", "31"), ("No code", "", "9")]

    def test_body_carries_the_agency_number_and_window(self):
        body = lib.search_body("7", "2024-01-01", "2024-12-31", page=2, sort_order=lib.SORT_AMOUNT_DESCENDING,
                               transaction_type=0)
        self.assertEqual(body, {"agency": 7, "showSuperceded": False, "pageSize": 1000, "currentPageIndex": 2,
                                "dateStart": "2024-01-01", "dateEnd": "2024-12-31", "sortOrder": 3, "transactionType": 0})
        self.assertNotIn("dateStart", lib.search_body(7))

    def test_agency_number_is_found_by_code(self):
        self.assertEqual(lib.agency_number(self.RECS, "hwd"), 31)
        self.assertIsNone(lib.agency_number(self.RECS, "XYZ"))
        self.assertIsNone(lib.agency_number([("A", "ABC", "n/a")], "ABC"))

    def test_filter_check_keeps_the_agencys_rows(self):
        rows = [{"agency": 7}, {"agency": "COAK"}, {"agency": 31}]
        kept, note = lib.agency_filter_check(rows, 7, "COAK")
        self.assertEqual(len(kept), 2)
        self.assertIn("2 of 3", note)

    def test_filter_check_rejects_an_ignored_filter(self):
        rows = [{"agency": 7}, {"agency": 31}, {"agency": 44}]
        kept, note = lib.agency_filter_check(rows, 99, "ZZZ")
        self.assertEqual(kept, [])
        self.assertIn("filter ignored", note)

    def test_filter_check_accepts_one_agency_in_an_unknown_format(self):
        rows = [{"agency": "City of Oakland"}] * 3
        kept, note = lib.agency_filter_check(rows, 7, "COAK")
        self.assertEqual(len(kept), 3)
        self.assertIn("one agency", note)
        self.assertEqual(lib.agency_filter_check([], 7, "COAK")[0], [])

    def test_receipt_types_are_monetary_contributions_only(self):
        data = [{"id": 0, "name": "Monetary contribution"}, {"id": 1, "name": "Non-monetary contribution"},
                {"id": 2, "name": "Payment made"}, {"id": 3, "name": "Monetary contribution refund"}]
        self.assertEqual(lib.receipt_type_ids(data), [0])
        self.assertEqual(lib.receipt_type_ids({"results": data}), [0])
        self.assertEqual(lib.receipt_type_ids({"5": "Monetary Contribution Received", "6": "Loan"}), [5])
        self.assertEqual(lib.receipt_type_ids("<html>"), [])

    def test_receipt_types_read_from_abbreviations(self):
        data = {"items": [{"id": 2, "abbreviation": "F460A"}, {"id": 3, "abbreviation": "F460C"},
                          {"id": 4, "abbreviation": "F460E"}, {"id": 5, "abbreviation": "F460B1"},
                          {"id": 20, "abbreviation": "F497P1"}]}
        self.assertEqual(lib.receipt_type_ids(data), [2, 20])
        labels = lib.transaction_type_labels(data)
        self.assertEqual(labels[4], "F460E")
        self.assertEqual([lib.type_kind(labels[i]) for i in (2, 3, 4, 5, 20)],
                         [lib.GIFT, lib.IN_KIND, lib.PAYMENT, lib.LOAN, lib.GIFT])
        self.assertEqual(lib.type_kind("F460I (Misc Increases to cash)"), lib.OTHER)
        self.assertEqual(lib.type_kind("F460A (Monetary contributions)"), lib.GIFT)
        self.assertEqual(lib.type_kind("F460E (Payments made)"), lib.PAYMENT)

    def test_keep_gifts_and_type_summary_separate_gifts_from_payments(self):
        labels = {2: "F460A", 4: "F460E", 20: "F497P1"}
        rows = [{"transactionType": 2, "amount": 100}, {"transactionType": "2", "amount": 50},
                {"transactionType": 4, "amount": 900}, {"transactionType": 20, "amount": 25},
                {"transactionType": 4, "amount": -10}]
        kept, left = lib.keep_gifts(rows, [2, 20])
        self.assertEqual((len(kept), len(left)), (3, 2))
        self.assertEqual(lib.keep_gifts(rows, [])[0], rows)
        summary = lib.type_summary(rows, labels)
        self.assertEqual((summary[2]["rows"], summary[2]["total"], summary[2]["kind"]), (1, 100.0, lib.GIFT))
        self.assertEqual((summary[4]["rows"], summary[4]["total"], summary[4]["negative"], summary[4]["kind"]), (2, 890.0, 1, lib.PAYMENT))
        self.assertEqual(summary["2"]["label"], "F460A")

    def test_controlled_ballot_measure_committee_is_tied_by_control(self):
        self.assertEqual(lib.committee_kind("Yes on 2024 Measure V, Controlled by Tiedemann & Jordan"),
                         "ballot measure controlled by a named candidate")
        self.assertEqual(lib.committee_kind("Sausalitans for a Thriving Waterfront, Yes on Measure X"), "ballot measure")

    def test_clerk_page_links_are_read(self):
        html = ('<a href="https://public.netfile.com/pub2/?AID=OAK">Campaign Statements</a>'
                '<a href="/DocumentCenter/View/5/Form-460-Amendment">amended</a>'
                '<a href="https://www.southtechhosting.com/WindsorTown/CampaignDocsWebRetrieval/">2022 on</a>'
                '<a href="mailto:clerk@example.org">mail</a>')
        found = lib.read_clerk_page(html, "https://www.example.org/189/x")
        self.assertEqual(found["netfile"], ["OAK"])
        self.assertEqual(len(found["southtech"]), 1)
        self.assertEqual((found["pdfs"], found["amendment_pdfs"], found["form460_links"]), (1, 1, 1))
        self.assertEqual(lib.clerk_page_verdict(found, "200"), "links NetFile (code OAK)")
        self.assertEqual(lib.clerk_page_verdict(found, "404"), "page not read (HTTP 404)")
        self.assertEqual(lib.netfile_code_in("https://netfile.com/public/PIN/campaign"), "PIN")
        self.assertEqual(lib.netfile_code_in("https://ssl.netfile.com/static/agency/toy/"), "TOY")

    def test_southtech_town_variant(self):
        self.assertEqual(lib.southtech_guesses("Windsor", "city")[1],
                         "https://www.southtechhosting.com/WindsorTown/CampaignDocsWebRetrieval/")
        self.assertEqual(len(lib.southtech_guesses("County of Napa", "county")), 1)


def _row(filer, tran, version, rpt, amount, name="Committee A"):
    return {"filer_id": filer, "tran_id": tran, "report_num": version, "rpt_date": rpt, "tran_amt1": amount,
            "filer_naml": name}


class AmendedRowTests(unittest.TestCase):
    ROWS = [
        _row("1", "a", 0, "2024-01-31", 100),            # an original, amended below with a changed amount
        _row("1", "a", 1, "2024-03-01", 150),
        _row("1", "b", 0, "2023-06-30", 50),             # the same version listed in two reports
        _row("1", "b", 0, "2024-01-31", 50),
        _row("1", "c", 2, "2024-05-01", 20),             # an amendment whose original is not present
        _row("2", "a", 0, "2024-01-31", 10),             # the same transaction id under another filer is another group
    ]

    def test_report(self):
        rep = lib.version_report(self.ROWS)
        self.assertEqual((rep["rows"], rep["groups"], rep["groups_with_several_rows"]), (6, 4, 2))
        self.assertEqual((rep["amended_beside"], rep["repeated_same_version"], rep["amount_changed"]), (1, 1, 1))
        self.assertEqual((rep["amended_rows"], rep["amended_rows_with_original"], rep["amended_rows_without_original"]), (2, 1, 1))
        self.assertEqual(rep["repeated_differing"], 0)
        self.assertEqual(rep["all_rows_total"], 380.0)
        self.assertEqual(rep["latest_total"], 150 + 50 + 20 + 10)

    def test_repeated_rows_that_differ_are_counted(self):
        rows = [dict(_row("1", "x", 0, "2024-01-31", 10), tran_date="2023-01-01"),
                dict(_row("1", "x", 0, "2024-07-31", 10), tran_date="2023-01-01"),
                dict(_row("1", "y", 0, "2024-01-31", 10), tran_date="2023-01-01"),
                dict(_row("1", "y", 0, "2024-07-31", 25), tran_date="2023-02-01")]
        self.assertEqual(lib.version_report(rows)["repeated_differing"], 1)

    def test_giver_totals_count_one_row_per_transaction_since_a_date(self):
        rows = [dict(_row("1", "a", 0, "2024-01-31", 100), tran_naml="Acme", tran_namf="", tran_date="2023-05-01"),
                dict(_row("1", "a", 0, "2024-07-31", 100), tran_naml="Acme", tran_namf="", tran_date="2023-05-01"),
                dict(_row("1", "b", 0, "2024-01-31", 40), tran_naml="Old", tran_namf="Al", tran_date="2019-05-01")]
        totals = lib.giver_totals(rows, "2022-01-01")
        self.assertEqual(totals, {("ACME", ""): 100.0})
        top = [{"last": "Acme", "first": "", "total": 200.0}, {"last": "Gone", "first": "", "total": 9.0}]
        self.assertEqual([t["total"] for t in lib.restate_top(top, totals)], [100.0, 0.0])

    def test_latest_row_per_transaction(self):
        latest = lib.latest_per_transaction(self.ROWS)
        self.assertEqual(len(latest), 4)
        by = {(r["filer_id"], r["tran_id"]): r for r in latest}
        self.assertEqual(by[("1", "a")]["tran_amt1"], 150)
        self.assertEqual(by[("1", "b")]["rpt_date"], "2024-01-31")

    def test_rows_without_a_transaction_id_are_all_kept(self):
        rows = [_row("1", "", 0, "2024-01-31", 5), _row("1", "", 0, "2024-01-31", 5)]
        self.assertEqual(len(lib.latest_per_transaction(rows)), 2)

    def test_examples_are_groups_with_several_versions(self):
        ex = lib.amended_examples(self.ROWS)
        self.assertEqual(len(ex), 1)
        self.assertEqual(ex[0][0], ("1", "a"))
        self.assertEqual([v[0] for v in ex[0][1]], [0, 1])


if __name__ == "__main__":
    unittest.main()
