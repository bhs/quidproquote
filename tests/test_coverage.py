"""The jurisdiction coverage table: the parsers of the survey files on fixture excerpts, the committed data (109 rows,
every cell with its file), the order of the rows, the corrections and the admin-only page. Each option of the page's
three switches is called directly, so this passes whichever option the environment chooses."""

import json
import os
import unittest
from unittest import mock

import jinja2
from fastapi.testclient import TestClient

from pairing_site import coverage, coverage_build as cb, db
from pairing_site.coverage_build import KNOWN, NOT_SEEN, NOT_SURVEYED, PARTLY

from test_site import SiteCase

MEETINGS = """# Coverage

## Table

| Jurisdiction | Platform seen | Video jump | Official text | Stamps / names in official text | Third-party text seen | Officials listed in `officials.md` |
|---|---|---|---|---|---|---|
| **San Francisco** (baseline) | Legistar + Granicus | Item column + clip | Legistar Transcript per meeting | Stamps yes | Machine transcripts | Yes |
| **Santa Clara (city)** | Granicus | Clip | Not seen | Not seen | Not seen | Full 6 and Mayor |
| **Marin County** | Granicus | Clip | **`TranscriptViewer.php`** caption transcript | No stamps | Not seen | Full 5 |
| **Atlantis** | Legistar | Clip | Not seen | Not seen | Not seen | Full 3 |

## Reading across the table
"""

OFFICIALS = """# Officials

## Cities

### San Francisco (baseline)
Mayor Daniel Lurie; Supervisors Connie Chan (1). Recorded: SFGovTV.

### Silicon Valley and other South Bay cities
- **Santa Clara (city)**: Mayor Lisa Gillmor. Recorded: Granicus.
- **Gotham**: Mayor Nobody. Recorded: nowhere.

## Counties

- **Marin County**: Mary Sackett (D1). Recorded: `marin.granicus.com`.

## Not covered

The remaining cities were not surveyed.
"""

NEWS = """## Coverage by jurisdiction (articles with a quote of a listed official)

| Jurisdiction | Articles | Kept quotes | Outlets (articles) | Officials quoted |
|---|---|---|---|---|
| Alameda County | 17 | 16 | The Oaklandside (3) | Nikki Fortunato Bas (21) |
| San Francisco | 91 | 121 | Kqed (8) | Daniel Lurie (61) |
| Metropolis | 2 | 2 | Patch (2) | Someone (1) |

## Why articles and quotes fell short

| Reason | Count |
|---|---|
| speaker_not_on_roster | 80 |
"""


def reg(name, county, kind, system, aid="", basis="read"):
    return {"name": name, "county": county, "kind": kind, "system": system, "aid": aid, "portal_url": "", "basis": basis,
            "note": ""}


REGISTRY = [
    reg("County of Alameda", "Alameda", "county", "netfile", "COA"),
    reg("City and County of San Francisco", "San Francisco", "county", "netfile", "SFO"),
    reg("County of Marin", "Marin", "county", "netfile", "CMAR"),
    reg("Santa Clara", "Santa Clara", "city", "netfile", "CSC"),
    reg("Alameda", "Alameda", "city", "netfile", "", "excerpt-third-party"),
    reg("Napa", "Napa", "city", "southtech"),
    reg("Clayton", "Contra Costa", "city", "southtech", "", "probe"),
    reg("Ross", "Marin", "city", "own-site"),
    reg("Atherton", "San Mateo", "city", "unknown", "", "none"),
]


def built():
    return cb.build(cb.registry_rows(REGISTRY), cb.parse_meeting_coverage(MEETINGS), cb.parse_officials(OFFICIALS),
                    cb.parse_news_coverage(NEWS))


OPTION_STYLES = (coverage.status_chips, coverage.plain_text_placeholders, coverage.row_completeness_count)
# what each way of drawing the cells puts on the page that the others do not
STYLE_MARK = {"_coverage_cell_chips.html": "cov-chip", "_coverage_cell_plain.html": "cov-plain-missing",
              "_coverage_cell_dash.html": "cov-dash-none"}


def app_env():
    """The page's templates with the page's own filter, to draw one cell on its own."""
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(os.path.join(os.path.dirname(coverage.__file__), "templates")),
                             autoescape=True)
    env.filters["survey_file"] = coverage.survey_file
    return env


def cells_of(data, key):
    return next(r for r in data["rows"] if r["key"] == key)["cells"]


class Names(unittest.TestCase):
    def test_every_way_of_writing_a_name_joins(self):
        key = cb.name_key
        self.assertEqual({key("County of Marin"), key("Marin County"), key("**Marin County**")}, {"county-marin"})
        self.assertEqual({key("Santa Clara (city)"), key("City of Santa Clara"), key("Santa Clara")}, {"santa-clara"})
        self.assertEqual(key("Town of Ross"), "ross")
        self.assertEqual({key("City and County of San Francisco"), key("San Francisco (baseline)"), key("San Francisco")},
                         {"san-francisco"})
        self.assertEqual(key("South San Francisco"), "south-san-francisco")
        self.assertNotEqual(key("Alameda"), key("Alameda County"))


class Parsers(unittest.TestCase):
    def test_meeting_table(self):
        rows = cb.parse_meeting_coverage(MEETINGS)
        self.assertEqual(sorted(rows), ["atlantis", "county-marin", "san-francisco", "santa-clara"])
        self.assertEqual(rows["county-marin"]["official_text"], "TranscriptViewer.php caption transcript")
        self.assertEqual(rows["santa-clara"]["officials"], "Full 6 and Mayor")
        self.assertEqual(rows["san-francisco"]["platform"], "Legistar + Granicus")

    def test_officials_sections_and_bullets(self):
        rows = cb.parse_officials(OFFICIALS)
        self.assertEqual(sorted(rows), ["county-marin", "gotham", "san-francisco", "santa-clara"])
        self.assertIn("Daniel Lurie", rows["san-francisco"]["text"])
        self.assertNotIn("silicon-valley-and-other-south-bay-cities", rows)  # a heading that only groups bullets
        self.assertNotIn("not-covered", rows)

    def test_news_table_stops_at_its_own_table(self):
        rows = cb.parse_news_coverage(NEWS)
        self.assertEqual(sorted(rows), ["county-alameda", "metropolis", "san-francisco"])
        self.assertEqual((rows["san-francisco"]["articles"], rows["san-francisco"]["kept_quotes"]), (91, 121))
        self.assertEqual(cb.parse_news_coverage("no table here"), {})

    def test_registry_rows_keep_order_and_keys(self):
        self.assertEqual(list(cb.registry_rows(REGISTRY))[:3], ["county-alameda", "san-francisco", "county-marin"])


class Build(unittest.TestCase):
    def setUp(self):
        self.data = built()

    def test_one_row_per_registry_row_each_cell_with_its_file(self):
        self.assertEqual(len(self.data["rows"]), len(REGISTRY))
        for row in self.data["rows"]:
            self.assertEqual(sorted(row["cells"]), sorted(cb.COLUMNS))
            for cell in row["cells"].values():
                self.assertTrue(cell["source_file"].startswith("discovery/"), cell)
                self.assertTrue(cell["value"])

    def test_a_place_no_survey_mentions_is_not_surveyed(self):
        cells = cells_of(self.data, "napa")
        for column in ("roster", "meetings", "news"):
            self.assertEqual((cells[column]["status"], cells[column]["value"]), (NOT_SURVEYED, "Not surveyed"))

    def test_roster_meetings_and_news_come_from_their_files(self):
        sf = cells_of(self.data, "san-francisco")
        self.assertEqual(sf["roster"]["status"], KNOWN)
        self.assertEqual(sf["roster"]["source_file"], cb.OFFICIALS_FILE)
        self.assertEqual(sf["meetings"]["source_file"], cb.COVERAGE_FILE)
        self.assertEqual(sf["news"]["status"], KNOWN)
        self.assertIn("91 articles", sf["news"]["value"])
        self.assertEqual(sf["news"]["source_file"], cb.NEWS_FILE)
        self.assertEqual(cells_of(self.data, "santa-clara")["roster"]["value"], "Roster listed (Full 6 and Mayor)")

    def test_official_text_not_seen_is_partly_known(self):
        meetings = cells_of(self.data, "santa-clara")["meetings"]
        self.assertEqual(meetings["status"], PARTLY)
        self.assertIn("official text: Not seen", meetings["value"])
        self.assertEqual(cells_of(self.data, "county-marin")["meetings"]["status"], KNOWN)

    def test_news_is_not_surveyed_outside_the_places_it_covers(self):
        self.assertEqual(cells_of(self.data, "county-marin")["news"]["status"], NOT_SURVEYED)
        self.assertEqual(cells_of(self.data, "county-alameda")["news"]["status"], KNOWN)
        self.assertNotRegex(json.dumps(self.data), r"\b0 articles")

    def test_gift_rows_are_derived_from_the_filing_system_and_cite_findings(self):
        gifts = {key: cells_of(self.data, key)["gifts"] for key in
                 ("county-marin", "alameda", "napa", "clayton", "ross", "atherton")}
        self.assertEqual(gifts["county-marin"]["status"], KNOWN)
        self.assertIn("NetFile", gifts["county-marin"]["value"])
        self.assertEqual(gifts["alameda"]["status"], PARTLY)  # NetFile, but no agency code seen
        for key in ("napa", "clayton", "ross"):
            self.assertEqual(gifts[key]["status"], PARTLY)
            self.assertIn("untested", gifts[key]["value"])
        self.assertEqual(gifts["atherton"]["status"], NOT_SEEN)
        for cell in gifts.values():
            self.assertEqual(cell["source_file"], cb.FINDINGS_FILE)

    def test_filing_source_cell_follows_the_registry_basis(self):
        self.assertEqual(cells_of(self.data, "county-marin")["filing"]["status"], KNOWN)
        self.assertEqual(cells_of(self.data, "clayton")["filing"]["status"], PARTLY)
        self.assertEqual(cells_of(self.data, "atherton")["filing"]["status"], NOT_SEEN)
        self.assertEqual(cells_of(self.data, "county-marin")["filing"]["source_file"], cb.REGISTRY_FILE)

    def test_survey_names_with_no_registry_row_are_listed(self):
        self.assertEqual(self.data["unmatched"], {cb.COVERAGE_FILE: ["Atlantis"], cb.OFFICIALS_FILE: ["Gotham"],
                                                  cb.NEWS_FILE: ["Metropolis"]})


class CommittedData(unittest.TestCase):
    def setUp(self):
        self.survey = coverage.load_survey()

    def test_all_109_jurisdictions_are_there_once(self):
        rows = self.survey["rows"]
        self.assertEqual(len(rows), 109)
        self.assertEqual(len({r["key"] for r in rows}), 109)
        self.assertEqual(sum(1 for r in rows if r["kind"] == "county"), 9)
        self.assertEqual(self.survey["unmatched"], {})

    def test_every_cell_has_a_known_status_a_value_and_a_file(self):
        for row in self.survey["rows"]:
            self.assertEqual(sorted(row["cells"]), sorted(coverage.COLUMN_KEYS))
            for cell in row["cells"].values():
                self.assertIn(cell["status"], coverage.STATUS_LABELS)
                self.assertTrue(cell["value"] and cell["source_file"])
                if cell["status"] == NOT_SURVEYED:
                    self.assertEqual(cell["value"], "Not surveyed")

    def test_news_is_known_only_for_the_four_places_the_trial_covers(self):
        known = {r["key"] for r in self.survey["rows"] if r["cells"]["news"]["status"] == KNOWN}
        self.assertEqual(known, {"county-alameda", "oakland", "san-francisco", "san-jose"})

    def test_it_is_the_survey_files_current_reading(self):
        if not all(os.path.exists(os.path.join(cb.ROOT, f)) for f in cb.build_from_files_sources()):
            self.skipTest("the survey files are not in this image")
        self.assertEqual(cb.dump(cb.build_from_files()), cb.dump(self.survey))


def row_of(key, county, kind, name):
    return {"key": key, "county": county, "kind": kind, "sort_name": name, "name": name}


class Order(unittest.TestCase):
    def test_county_then_name_with_the_county_first_and_san_francisco_alone(self):
        rows = [row_of("san-mateo-city", "San Mateo", "city", "San Mateo"),
                row_of("san-francisco", "San Francisco", "county", "San Francisco"),
                row_of("alameda", "Alameda", "city", "Alameda"),
                row_of("county-alameda", "Alameda", "county", "Alameda"),
                row_of("county-san-mateo", "San Mateo", "county", "San Mateo"),
                row_of("albany", "Alameda", "city", "Albany"),
                row_of("south-san-francisco", "San Mateo", "city", "South San Francisco"),
                row_of("belmont", "San Mateo", "city", "belmont")]
        ordering = coverage.click_to_sort_columns()
        self.assertTrue(ordering.client_sort)
        self.assertEqual([r["key"] for r in sorted(rows, key=ordering.key)],
                         ["county-alameda", "alameda", "albany", "san-francisco", "county-san-mateo", "belmont",
                          "san-mateo-city", "south-san-francisco"])

    def test_the_real_table_opens_in_that_order(self):
        rows = coverage.table(coverage.load_survey(), {}, coverage.click_to_sort_columns())
        self.assertEqual(rows[0]["key"], "county-alameda")
        sf = next(i for i, r in enumerate(rows) if r["key"] == "san-francisco")
        self.assertEqual(rows[sf - 1]["county"], "Napa")
        self.assertEqual(rows[sf + 1]["county"], "San Mateo")
        self.assertEqual(rows[sf + 1]["kind"], "county")

    def test_grouped_by_county_is_the_county_order_under_headings(self):
        ordering = coverage.grouped_by_county()
        self.assertEqual((ordering.key, ordering.client_sort, ordering.group_by_county),
                         (coverage.county_then_name, False, True))
        self.assertFalse(coverage.click_to_sort_columns().group_by_county)
        rows = coverage.table(coverage.load_survey(), {}, ordering)
        self.assertEqual(rows[0]["key"], "county-alameda")
        sf = [r for r in rows if r["county"] == "San Francisco"]
        self.assertEqual([r["key"] for r in sf], ["san-francisco"])  # its own county, its own group
        counties = [r["county"] for i, r in enumerate(rows) if i == 0 or rows[i - 1]["county"] != r["county"]]
        self.assertEqual(len(counties), len(set(counties)))  # each county's rows are together under one heading

    def test_by_combined_coverage_is_most_known_first_then_county_then_name(self):
        ordering = coverage.by_combined_coverage()
        self.assertFalse(ordering.client_sort)
        self.assertFalse(ordering.group_by_county)
        rows = [dict(row_of("b", "Napa", "city", "B"), known=2), dict(row_of("a", "Napa", "city", "A"), known=2),
                dict(row_of("z", "Alameda", "city", "Z"), known=2), dict(row_of("top", "San Mateo", "city", "T"), known=5),
                dict(row_of("none", "Alameda", "city", "N"), known=0),
                dict(row_of("county-napa", "Napa", "county", "Napa"), known=2)]
        self.assertEqual([r["key"] for r in sorted(rows, key=ordering.key)],
                         ["top", "z", "county-napa", "a", "b", "none"])
        real = coverage.table(coverage.load_survey(), {}, ordering)
        counts = [r["known"] for r in real]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertEqual(counts[0], 5)
        self.assertEqual(len(real), 109)
        fix = {"status": KNOWN, "value": "v", "source_url": "https://example.org/x", "note": ""}
        fixed = coverage.table(coverage.load_survey(), {("atherton", "filing"): fix}, ordering)
        self.assertEqual(next(r["known"] for r in fixed if r["key"] == "atherton"), 1)

    def test_known_cells_are_counted_per_row_with_corrections(self):
        survey = coverage.load_survey()
        plain = {r["key"]: r["known"] for r in coverage.table(survey, {}, coverage.click_to_sort_columns())}
        self.assertEqual(plain["san-francisco"], 5)
        self.assertEqual(plain["atherton"], 0)
        fix = {"status": KNOWN, "value": "v", "source_url": "https://example.org/x", "note": ""}
        rows = coverage.table(survey, {("atherton", "filing"): fix}, coverage.click_to_sort_columns())
        atherton = next(r for r in rows if r["key"] == "atherton")
        self.assertEqual(atherton["known"], 1)
        self.assertEqual(atherton["cells"]["filing"]["survey"]["status"], NOT_SEEN)  # the survey's cell is kept


class Options(unittest.TestCase):
    def test_each_option_directly(self):
        style = coverage.status_chips()
        self.assertEqual(style.template, "_coverage_cell_chips.html")
        self.assertEqual(set(style.labels.values()), {"Known", "Partly known", "Not seen", "Not yet surveyed"})
        self.assertEqual((style.legend, style.row_count), ("_coverage_legend_chips.html", False))
        self.assertTrue(coverage.correction_with_source_link().enabled)
        self.assertEqual(coverage.click_to_sort_columns().key, coverage.county_then_name)
        self.assertEqual(coverage.grouped_by_county().key, coverage.county_then_name)
        self.assertEqual(coverage.by_combined_coverage().key, coverage.most_known_then_county_then_name)
        self.assertIn(coverage.row_order(None).key, {coverage.county_then_name, coverage.most_known_then_county_then_name})
        self.assertIn(coverage.unknown_cells(None).template, {s().template for s in OPTION_STYLES})
        self.assertFalse(coverage.reload_only().enabled)
        self.assertIn(coverage.correcting(None), {coverage.Correcting(True), coverage.Correcting(False)})

    def test_the_unknown_cell_options_each_have_their_own_template_and_legend(self):
        styles = [s() for s in OPTION_STYLES]
        self.assertEqual(len({s.template for s in styles}), 3)
        self.assertEqual(len({s.legend for s in styles}), 3)
        self.assertEqual([s.row_count for s in styles], [False, False, True])
        for style in styles:
            self.assertEqual(style.labels, coverage.STATUS_LABELS)

    def test_the_options_draw_a_cell_as_they_say(self):
        survey = coverage.load_survey()
        rows = {r["key"]: r for r in coverage.table(survey, {}, coverage.click_to_sort_columns())}
        env = app_env()
        known, partly = rows["san-francisco"]["cells"]["meetings"], rows["alameda"]["cells"]["gifts"]
        missing, unsurveyed = rows["atherton"]["cells"]["filing"], rows["atherton"]["cells"]["roster"]
        self.assertEqual((missing["status"], unsurveyed["status"]), (NOT_SEEN, NOT_SURVEYED))

        def draw(option, cell):
            style = option()
            return env.get_template(style.template).render(cell=cell, row=rows["atherton"], column="filing",
                                                           cell_style=style, fixing=coverage.Correcting(False))

        plain = {name: draw(coverage.plain_text_placeholders, c) for name, c in
                 (("known", known), ("missing", missing), ("unsurveyed", unsurveyed), ("partly", partly))}
        self.assertNotIn("cov-chip", "".join(plain.values()))
        self.assertIn(known["value"], plain["known"])
        self.assertIn("jurisdiction-coverage.md", plain["known"])
        self.assertIn(">Not seen<", plain["missing"])
        self.assertIn("cov-plain-missing", plain["missing"])
        self.assertIn(">Not yet surveyed<", plain["unsurveyed"])
        self.assertIn("partly known", plain["partly"])

        dash = {name: draw(coverage.row_completeness_count, c) for name, c in
                (("known", known), ("missing", missing), ("unsurveyed", unsurveyed), ("partly", partly))}
        self.assertNotIn("cov-chip", "".join(dash.values()))
        self.assertIn(known["value"], dash["known"])
        for name in ("missing", "unsurveyed"):
            self.assertIn("&ndash;", dash[name])
            self.assertNotIn(">Not seen<", dash[name])
        self.assertIn("cov-partly-mark", dash["partly"])
        self.assertIn(partly["value"], dash["partly"])

    def test_a_corrected_cell_keeps_its_badge_link_and_survey_value_in_every_style(self):
        survey = coverage.load_survey()
        fix = {"status": KNOWN, "value": "Posted as PDFs", "source_url": "https://example.org/x", "note": "n"}
        rows = {r["key"]: r for r in coverage.table(survey, {("atherton", "filing"): fix}, coverage.click_to_sort_columns())}
        env = app_env()
        for option in OPTION_STYLES:
            style = option()
            html = env.get_template(style.template).render(
                cell=rows["atherton"]["cells"]["filing"], row=rows["atherton"], column="filing", cell_style=style,
                fixing=coverage.Correcting(True))
            for needle in ("corrected</span>", 'href="https://example.org/x"', "Posted as PDFs", "Survey said: Not seen",
                           "No filing source found", "Correct</a>"):
                self.assertIn(needle, html, (style.template, needle))

    def test_a_correction_needs_a_value_a_status_and_a_web_address(self):
        good = {"status": "known", "value": " The  clerk posts PDFs ", "source_url": "https://example.org/p", "note": " n "}
        values, error = coverage.check_correction(good)
        self.assertEqual((error, values["value"], values["note"]), ("", "The clerk posts PDFs", "n"))
        for change in ({"source_url": ""}, {"source_url": "javascript:alert(1)"}, {"source_url": "example.org"},
                       {"value": "  "}, {"status": "not_surveyed"}, {"status": ""},
                       {"value": "x" * (coverage.VALUE_MAX + 1)}, {"note": "x" * (coverage.NOTE_MAX + 1)}):
            values, error = coverage.check_correction(dict(good, **change))
            self.assertIsNone(values, change)
            self.assertTrue(error)


class CoverageCase(SiteCase):
    option = None  # the option of correcting a cell the tests of the class are about

    def setUp(self):
        with db.session(write=True) as conn:
            conn.execute("DELETE FROM coverage_corrections WHERE corrected_by <> 'seed'")
            conn.execute("DELETE FROM audit_log WHERE action LIKE 'coverage%' AND actor <> 'seed'")
        if self.option:
            self.use_option(self.option)
        self.anon = TestClient(self.client.app, follow_redirects=False)
        self.admin = TestClient(self.client.app, follow_redirects=False)
        self.assertEqual(self.admin.post("/login", data={"token": "tok-123", "next": "/review"}).status_code, 303)

    def use_option(self, option):
        """These tests are about one option of correcting, so they run it whichever the environment chooses."""
        patcher = mock.patch.object(coverage, "correcting", lambda request: option())
        patcher.start()
        self.addCleanup(patcher.stop)

    def correct(self, **data):
        form = {"row": "rio-vista", "column": "filing", "status": "known", "value": "The clerk posts PDFs",
                "source_url": "https://example.org/rio-vista", "note": "Read on the clerk's page"}
        form.update(data)
        return self.admin.post("/coverage/correct", data=form)

    def audit_rows(self):
        with db.session() as conn:
            return conn.execute("SELECT * FROM audit_log WHERE action LIKE 'coverage%' ORDER BY id").fetchall()


class CoveragePage(CoverageCase):
    option = staticmethod(coverage.correction_with_source_link)

    def test_only_the_admin_sees_it(self):
        res = self.anon.get("/coverage")
        self.assertEqual((res.status_code, res.headers["location"]), (303, "/login?next=/coverage"))
        self.assertEqual(self.anon.get("/coverage/correct?row=rio-vista&column=filing").status_code, 303)
        res = self.anon.post("/coverage/correct", data={"row": "rio-vista", "column": "filing", "status": "known",
                                                         "value": "x", "source_url": "https://example.org"})
        self.assertEqual(res.status_code, 303)
        self.assertEqual(self.anon.post("/coverage/correct/remove", data={"row": "rio-vista", "column": "filing"}).status_code, 303)
        self.assertEqual([r for r in self.audit_rows() if r["actor"] != "seed"], [])
        self.assertNotIn("/coverage", self.anon.get("/").text)

    def test_the_table_has_every_row_chips_and_source_files(self):
        res = self.admin.get("/coverage")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.text.count('<tr id="row-'), 109)
        style = coverage.unknown_cells(None)
        for needle in ("jurisdiction-coverage.md", "officials.md", "registry.py", "findings.md", "results.md",
                       STYLE_MARK[style.template]):
            self.assertIn(needle, res.text)
        ordering = coverage.row_order(None)
        for needle in ('data-sort="known"', "/static/coverage.js"):
            self.assertEqual(needle in res.text, ordering.client_sort, needle)
        self.assertEqual(res.text.count('class="cov-county"'), 9 if ordering.group_by_county else 0)
        self.assertEqual(res.text.count(" of 5 known</div>"), 109 if style.row_count else 0)
        if ordering.key is not coverage.most_known_then_county_then_name:
            self.assertLess(res.text.index('id="row-county-alameda"'), res.text.index('id="row-albany"'))

    def test_admin_pages_link_to_it(self):
        self.assertIn('href="/coverage"', self.admin.get("/review").text)

    def test_a_correction_shows_over_the_survey_value_and_is_logged(self):
        res = self.correct()
        self.assertEqual((res.status_code, res.headers["location"].split("#")[1]), (303, "row-rio-vista"))
        page = self.admin.get("/coverage").text
        self.assertIn("corrected</span>", page)
        self.assertIn('href="https://example.org/rio-vista"', page)
        self.assertIn("The clerk posts PDFs", page)
        self.assertEqual(page.count("Survey said: Not seen"), 2)  # the survey's value is kept beneath (the seed's cell is the other)
        self.assertIn("No filing source found", page)
        entries = [r for r in self.audit_rows() if r["actor"] == "maintainer"]
        self.assertEqual(len(entries), 1)
        detail = json.loads(entries[0]["detail"])
        self.assertEqual((entries[0]["action"], detail["jurisdiction"], detail["column"]),
                         ("coverage cell corrected", "rio-vista", "filing"))
        self.assertEqual(detail["before"]["value"], "No filing source found")
        self.assertEqual(detail["before"]["corrected"], False)
        self.assertEqual(detail["after"]["source_url"], "https://example.org/rio-vista")

    def test_a_second_change_logs_the_first_as_it_was_and_remove_restores_the_survey(self):
        self.correct()
        self.correct(value="Filings are on paper", status="partly_known")
        entries = [r for r in self.audit_rows() if r["actor"] == "maintainer"]
        self.assertEqual(len(entries), 2)
        second = json.loads(entries[1]["detail"])
        self.assertEqual((second["before"]["value"], second["before"]["corrected"]), ("The clerk posts PDFs", True))
        with db.session() as conn:
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM coverage_corrections WHERE jurisdiction = 'rio-vista'").fetchone()["n"], 1)
        res = self.admin.post("/coverage/correct/remove", data={"row": "rio-vista", "column": "filing"})
        self.assertEqual(res.status_code, 303)
        self.assertEqual(self.admin.get("/coverage").text.count("Survey said: Not seen"), 1)  # the seed's correction only
        self.assertEqual([r["action"] for r in self.audit_rows() if r["actor"] == "maintainer"],
                         ["coverage cell corrected", "coverage cell corrected", "coverage correction removed"])

    def test_a_correction_without_a_source_link_is_refused_and_nothing_is_saved(self):
        res = self.correct(source_url="")
        self.assertEqual(res.status_code, 422)
        self.assertIn("address of the page", res.text)
        self.assertEqual([r for r in self.audit_rows() if r["actor"] == "maintainer"], [])
        with db.session() as conn:
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM coverage_corrections WHERE jurisdiction = 'rio-vista'").fetchone()["n"], 0)

    def test_an_unknown_cell_is_a_404_and_a_cross_site_post_is_refused(self):
        self.assertEqual(self.correct(row="nowhere").status_code, 404)
        self.assertEqual(self.correct(column="mood").status_code, 404)
        self.assertEqual(self.admin.get("/coverage/correct?row=rio-vista&column=filing").status_code, 200)
        res = self.admin.post("/coverage/correct", headers={"origin": "https://evil.example"},
                              data={"row": "rio-vista", "column": "filing"})
        self.assertEqual(res.status_code, 403)

    def test_the_seed_wrote_one_corrected_cell(self):
        page = self.admin.get("/coverage").text
        self.assertIn("Demo entry, not a finding", page)
        self.assertEqual(page.count('class="badge corrected"'), 1)


class ReloadOnlyPage(CoverageCase):
    """The reload-only option: the table is read-only, so a stored correction is not shown and none can be made."""

    option = staticmethod(coverage.reload_only)

    def test_the_table_has_no_correction_links_badges_or_survey_notes(self):
        page = self.admin.get("/coverage").text
        self.assertEqual(page.count('<tr id="row-'), 109)
        for needle in ("Correct</a>", "/coverage/correct", 'class="badge corrected"', "Survey said:",
                       "Demo entry, not a finding", "Use <b>Correct</b>"):
            self.assertNotIn(needle, page)
        self.assertIn("jurisdiction-coverage.md", page)

    def test_the_survey_value_shows_even_where_a_correction_is_stored(self):
        with db.session() as conn:
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM coverage_corrections").fetchone()["n"], 1)
        page = self.admin.get("/coverage").text
        # the seed's corrected cell shows the survey's own reading ("Not seen"); how much of that reading each way of
        # drawing an unknown cell spells out differs, so the row is checked for the status, not the survey's sentence
        row = page.split('id="row-atherton"')[1].split("</tr>")[0]
        self.assertIn("Not seen", row)
        self.assertNotIn("Demo entry, not a finding", row)

    def test_no_cell_can_be_corrected_or_uncorrected(self):
        self.assertEqual(self.admin.get("/coverage/correct?row=rio-vista&column=filing").status_code, 404)
        self.assertEqual(self.correct().status_code, 404)
        res = self.admin.post("/coverage/correct/remove", data={"row": "atherton", "column": "filing"})
        self.assertEqual(res.status_code, 404)
        with db.session() as conn:
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM coverage_corrections").fetchone()["n"], 1)
        self.assertEqual([r for r in self.audit_rows() if r["actor"] != "seed"], [])

    def test_the_table_is_still_admin_only(self):
        self.assertEqual(self.anon.get("/coverage").status_code, 303)

    def test_the_option_directly(self):
        self.assertFalse(coverage.reload_only().enabled)


if __name__ == "__main__":
    unittest.main()
