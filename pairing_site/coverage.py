"""The admin coverage table: the 109 Bay Area jurisdictions against what the surveys found, one cell per column.

The cells are read from data/coverage.json, which coverage_build.py writes from the survey files; nothing is fetched
here. Three switches of the page are Traits (see traits.py), each with its dispatch in this file: how a cell that is
not known is shown, how the rows are ordered, and whether the maintainer can correct a cell (or the table is read-only, reloaded from the generator). A correction is a row of
coverage_corrections shown over the survey's value, which stays in the file and is shown beneath it; every change
is written to the audit log.
"""

import collections
import json
import os
import urllib.parse

from . import auth, db, traits
from .coverage_build import KNOWN, NOT_SEEN, NOT_SURVEYED, PARTLY

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(HERE, "data", "coverage.json")

COLUMNS = (("roster", "Roster"), ("meetings", "Meeting records"), ("filing", "Filing source"),
           ("gifts", "Gift rows readable"), ("news", "Local news"))
COLUMN_KEYS = tuple(k for k, _ in COLUMNS)
STATUS_LABELS = {KNOWN: "Known", PARTLY: "Partly known", NOT_SEEN: "Not seen", NOT_SURVEYED: "Not yet surveyed"}
STATUS_MEANING = {
    KNOWN: "A survey found it and its file says so.",
    PARTLY: "A survey found part of it, or found it only through a probe or a third party, or did not test it.",
    NOT_SEEN: "A survey looked and found nothing.",
    NOT_SURVEYED: "No survey has looked at this place yet.",
}
STATUS_RANK = {KNOWN: 0, PARTLY: 1, NOT_SEEN: 2, NOT_SURVEYED: 3}
CORRECTABLE = (KNOWN, PARTLY, NOT_SEEN)  # a correction says what a person found, so it is never "not yet surveyed"
VALUE_MAX, NOTE_MAX, URL_MAX = 300, 500, 500
SET_ACTION, REMOVE_ACTION = "coverage cell corrected", "coverage correction removed"

UNKNOWN_CELLS = traits.Trait("how-unknown-cells-are-shown", "HOW_UNKNOWN_CELLS_ARE_SHOWN", "status-chips",
                             traits.EACH_REQUEST)
ROW_ORDER = traits.Trait("how-rows-are-ordered", "HOW_ROWS_ARE_ORDERED", "click-to-sort-columns", traits.EACH_REQUEST)
CORRECTING = traits.Trait("correcting-a-cell", "CORRECTING_A_CELL", "correction-with-source-link", traits.EACH_REQUEST)

# template: the template that draws one cell (given `cell`, `row` and `column`); labels: the words of each status;
# legend: the template that explains the cells above the table; row_count: each row's name carries its count of known cells.
CellStyle = collections.namedtuple("CellStyle", "template labels legend row_count",
                                   defaults=("_coverage_legend_chips.html", False))
# key: the sort key of a row, the order the page opens in; client_sort: the column headings sort in the browser;
# group_by_county: a heading row of the county's name opens each county's rows.
Ordering = collections.namedtuple("Ordering", "key client_sort group_by_county", defaults=(False,))
# enabled: a cell can be corrected, and corrections are shown over the survey's values.
Correcting = collections.namedtuple("Correcting", "enabled")


# --------------------------------------------------------------------------- how unknown cells are shown

def unknown_cells(request):
    """The dispatch: how a cell is drawn, so 'not yet surveyed' reads differently from 'surveyed, nothing seen'."""
    return traits.dispatch(UNKNOWN_CELLS, request, {"status-chips": status_chips,
                                                    "plain-text-placeholders": plain_text_placeholders,
                                                    "row-completeness-count": row_completeness_count})


def status_chips():
    """Each cell carries a text chip in a style of its own, with the value and the source file beneath it."""
    return CellStyle("_coverage_cell_chips.html", STATUS_LABELS)


def plain_text_placeholders():
    """A known cell shows its value and source; a cell with nothing to show says 'Not seen' or 'Not yet surveyed' in
    grey plain text, with no chip."""
    return CellStyle("_coverage_cell_plain.html", STATUS_LABELS, "_coverage_legend_plain.html")


def row_completeness_count():
    """Each row says how many of its five cells are known; a cell shows its value or a dash, and the legend explains
    the dashes and the partly known mark."""
    return CellStyle("_coverage_cell_dash.html", STATUS_LABELS, "_coverage_legend_dash.html", True)


# --------------------------------------------------------------------------- how the rows are ordered

def row_order(request):
    """The dispatch: the order the rows open in and whether the headings re-sort them."""
    return traits.dispatch(ROW_ORDER, request, {"click-to-sort-columns": click_to_sort_columns,
                                               "grouped-by-county": grouped_by_county,
                                               "by-combined-coverage": by_combined_coverage})


def county_then_name(row):
    """A county's rows together, the county's own government first, then its cities by name. The city and county of
    San Francisco is one row of kind county in a county of its own, so it stands alone."""
    return (row["county"].casefold(), row["kind"] != "county", row["sort_name"].casefold(), row["key"])


def most_known_then_county_then_name(row):
    """The rows with the most known cells first (corrections counted), equal rows in county-then-name order."""
    return (-row["known"],) + county_then_name(row)


def click_to_sort_columns():
    return Ordering(county_then_name, True)


def grouped_by_county():
    """Fixed county order, each county under its own heading; the headings do not sort."""
    return Ordering(county_then_name, False, True)


def by_combined_coverage():
    """Fixed order of how many of the five columns are known, most first; the headings do not sort."""
    return Ordering(most_known_then_county_then_name, False)


# --------------------------------------------------------------------------- correcting a cell

def correcting(request):
    """The dispatch: whether a cell can be corrected."""
    return traits.dispatch(CORRECTING, request, {"correction-with-source-link": correction_with_source_link,
                                                 "reload-only": reload_only})


def correction_with_source_link():
    return Correcting(True)


def reload_only():
    """The table is read-only: no Correct link, no correction form, and no stored correction is shown. It changes
    only when the survey files are regenerated and coverage_build.py is run again."""
    return Correcting(False)


# --------------------------------------------------------------------------- the data

def load_survey(path=None):
    with open(path or DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def survey_file(path):
    """A survey file as the page names it: the folder of its survey and its name."""
    return path[len("discovery/"):] if path.startswith("discovery/") else path


def corrections(conn):
    """{(jurisdiction, column): row} of every correction."""
    return {(r["jurisdiction"], r["column_name"]): r for r in conn.execute("SELECT * FROM coverage_corrections")}


def table(survey, fixes, ordering):
    """The rows in the order given. A corrected cell shows the correction (status, value, the row of the correction as
    `corrected`) and keeps the survey's cell as `survey`; each row's `known` counts its known cells, corrections
    included."""
    rows = []
    for row in survey["rows"]:
        cells = {}
        for column in COLUMN_KEYS:
            cell = dict(row["cells"][column], corrected=None, survey=None)
            fix = fixes.get((row["key"], column))
            if fix:
                cell.update(status=fix["status"], value=fix["value"], source_file="", corrected=fix,
                            survey=row["cells"][column])
            cells[column] = cell
        rows.append(dict(row, cells=cells, known=sum(1 for c in cells.values() if c["status"] == KNOWN)))
    rows.sort(key=ordering.key)
    return rows


def find_cell(survey, key, column):
    """(row, survey's cell) for a row key and column, or (None, None) when there is no such cell."""
    if column not in COLUMN_KEYS:
        return None, None
    for row in survey["rows"]:
        if row["key"] == key:
            return row, row["cells"][column]
    return None, None


def check_correction(form):
    """The values to store from a submitted correction, or (None, a sentence saying what to fix)."""
    status = (form.get("status") or "").strip()
    if status not in CORRECTABLE:
        return None, "Choose how well known the value is."
    value = " ".join((form.get("value") or "").split())
    if not value:
        return None, "Write the value the cell should show."
    if len(value) > VALUE_MAX:
        return None, "The value is %d characters; the limit is %d." % (len(value), VALUE_MAX)
    url = (form.get("source_url") or "").strip()
    parts = urllib.parse.urlsplit(url)
    if not url or parts.scheme not in ("http", "https") or not parts.netloc or any(c.isspace() for c in url):
        return None, "A correction needs the address of the page it comes from (starting http:// or https://)."
    if len(url) > URL_MAX:
        return None, "The address is %d characters; the limit is %d." % (len(url), URL_MAX)
    note = " ".join((form.get("note") or "").split())
    if len(note) > NOTE_MAX:
        return None, "The note is %d characters; the limit is %d." % (len(note), NOTE_MAX)
    return {"status": status, "value": value, "source_url": url, "note": note}, ""


def _as_logged(cell):
    return {k: cell.get(k) for k in ("status", "value", "source_url", "note", "source_file") if cell.get(k)}


def save_correction(conn, row, column, survey_cell, values, actor=auth.ACTOR):
    """Sets the cell's correction (replacing an earlier one) and writes the audit row, in the caller's write
    transaction. The audit detail holds the cell as it was just before: the earlier correction, or the survey's cell."""
    old = conn.execute("SELECT * FROM coverage_corrections WHERE jurisdiction = ? AND column_name = ?",
                       (row["key"], column)).fetchone()
    conn.execute(
        "INSERT INTO coverage_corrections (jurisdiction, column_name, status, value, source_url, note, corrected_by) "
        "VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (jurisdiction, column_name) DO UPDATE SET status = excluded.status, "
        "value = excluded.value, source_url = excluded.source_url, note = excluded.note, "
        "corrected_by = excluded.corrected_by, corrected_at = ?",
        (row["key"], column, values["status"], values["value"], values["source_url"], values["note"], actor, db.now()))
    before = dict(_as_logged(old), corrected=True) if old else dict(_as_logged(survey_cell), corrected=False)
    db.audit(conn, actor, SET_ACTION, None, json.dumps(
        {"jurisdiction": row["key"], "name": row["name"], "column": column, "before": before, "after": values},
        ensure_ascii=False))


def remove_correction(conn, row, column, survey_cell):
    """Takes a correction off, so the survey's value shows again. Returns False when the cell had none."""
    old = conn.execute("SELECT * FROM coverage_corrections WHERE jurisdiction = ? AND column_name = ?",
                       (row["key"], column)).fetchone()
    if not old:
        return False
    conn.execute("DELETE FROM coverage_corrections WHERE id = ?", (old["id"],))
    db.audit(conn, auth.ACTOR, REMOVE_ACTION, None, json.dumps(
        {"jurisdiction": row["key"], "name": row["name"], "column": column, "before": dict(_as_logged(old), corrected=True),
         "after": dict(_as_logged(survey_cell), corrected=False)}, ensure_ascii=False))
    return True
