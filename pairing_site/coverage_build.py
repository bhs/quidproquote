"""Builds pairing_site/data/coverage.json, the data of the admin coverage table, from the survey files under discovery/:

    python -m pairing_site.coverage_build            # rewrites the file and lists survey names that match no row
    python -m pairing_site.coverage_build --check    # exits 1 when the committed file is out of date

The rows are the 109 jurisdictions of the campaign finance survey's registry (nine counties and 100 cities). The other
three surveys name jurisdictions in their own way, so every name is normalised to one key (`name_key`) before the join.
Each cell is {status, value, source_file}: the file named is the survey file the value was read from. A jurisdiction a
survey does not mention is "not surveyed", never guessed, and a survey name that matches no registry row is listed
(and kept in the file under "unmatched"), never dropped quietly. Nothing is fetched. The site's image does not carry
the discovery files, which is why the result is a committed file.
"""

import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUTPUT = os.path.join(HERE, "data", "coverage.json")

REGISTRY_FILE = "discovery/bay-area-campaign-finance-survey/registry.py"
FINDINGS_FILE = "discovery/bay-area-campaign-finance-survey/findings.md"
COVERAGE_FILE = "discovery/bay-area-meeting-records-survey/jurisdiction-coverage.md"
OFFICIALS_FILE = "discovery/bay-area-meeting-records-survey/officials.md"
NEWS_FILE = "discovery/news-quotations-trial/results.md"

KNOWN, PARTLY, NOT_SEEN, NOT_SURVEYED = "known", "partly_known", "not_seen", "not_surveyed"
COLUMNS = ("roster", "meetings", "filing", "gifts", "news")

NOT_SURVEYED_VALUE = "Not surveyed"

SYSTEM_NAMES = {"netfile": "NetFile", "southtech": "SouthTech CampaignDocs", "own-site": "City-hosted filings",
                "unknown": "None found"}
BASIS_NOTES = {"read": "page read", "probe": "only a script probe answered", "excerpt-third-party": "third-party source only",
               "none": "nothing confirming found"}


# --------------------------------------------------------------------------- names

SF_ALIASES = {"san francisco county", "city and county of san francisco", "san francisco"}


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def name_key(name):
    """One key for a jurisdiction however a survey writes it: 'County of Marin' and 'Marin County' are county-marin,
    'City of Oakland', 'Town of Ross' and 'Santa Clara (city)' are oakland, ross and santa-clara, and San
    Francisco (the city and county, one row) is san-francisco."""
    text = re.sub(r"\s*\((?:baseline|city)\)", "", name.replace("**", "").replace("`", "")).strip()
    low = " ".join(text.lower().split())
    if low in SF_ALIASES:
        return "san-francisco"
    match = re.match(r"^county of (.+)$", low) or re.match(r"^(.+) county$", low)
    if match:
        return "county-" + slug(match.group(1))
    match = re.match(r"^(?:city|town) of (.+)$", low)
    return slug(match.group(1) if match else low)


# --------------------------------------------------------------------------- the surveys

def registry_rows(rows):
    """The registry's rows (dicts with the registry's fields) as {key: row}, in registry order."""
    out = {}
    for row in rows:
        out[name_key(row["name"])] = dict(row)
    return out


def table_rows(text, first_header):
    """The rows of the markdown table whose header row starts with `first_header`, each as a list of cell texts
    (header and divider left out)."""
    rows, inside = [], False
    for line in text.splitlines():
        stripped = line.strip()
        if not inside:
            inside = stripped.startswith("| " + first_header)
            continue
        if not stripped.startswith("|"):
            break
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append(cells)
    return rows


def plain(text):
    return " ".join(text.replace("**", "").replace("`", "").split())


def parse_meeting_coverage(text):
    """jurisdiction-coverage.md's table: {key: {name, platform, official_text, stamps, third_party, officials}}."""
    out = {}
    for cells in table_rows(text, "Jurisdiction"):
        if len(cells) < 7:
            continue
        name = plain(cells[0])
        out[name_key(name)] = {"name": name, "platform": plain(cells[1]), "official_text": plain(cells[3]),
                               "stamps": plain(cells[4]), "third_party": plain(cells[5]), "officials": plain(cells[6])}
    return out


def parse_officials(text):
    """officials.md: the jurisdictions that have a roster entry, {key: {name, text}}. An entry is a '- **Name**: ...'
    bullet, or a '### Name' section of prose; a '###' section that only groups bullets is not an entry itself. Only
    the 'Cities' and 'Counties' sections are read: 'Not covered' is the file saying what was not surveyed."""
    out = {}
    section, heading, lines = None, None, []

    def close():
        bullets = [l for l in lines if l.startswith("- **")]
        for l in bullets:
            name, _, body = l[2:].partition(":")
            out[name_key(plain(name))] = {"name": plain(name), "text": plain(body)}
        body = plain(" ".join(l for l in lines if l.strip()))
        if heading and not bullets and body:
            out[name_key(heading)] = {"name": heading, "text": body}

    for line in text.splitlines():
        if line.startswith("## "):
            close()
            section, heading, lines = line[3:].strip(), None, []
        elif line.startswith("### ") and section in ("Cities", "Counties"):
            close()
            heading, lines = line[4:].strip(), []
        elif section in ("Cities", "Counties"):
            lines.append(line)
    close()
    return out


def parse_news_coverage(text):
    """The news trial's 'Coverage by jurisdiction' table: {key: {name, articles, kept_quotes}}."""
    start = text.find("## Coverage by jurisdiction")
    out = {}
    if start < 0:
        return out
    for cells in table_rows(text[start:], "Jurisdiction"):
        if len(cells) < 3 or not cells[1].isdigit() or not cells[2].isdigit():
            continue
        out[name_key(cells[0])] = {"name": plain(cells[0]), "articles": int(cells[1]), "kept_quotes": int(cells[2])}
    return out


# --------------------------------------------------------------------------- cells

def cell(status, value, source_file):
    return {"status": status, "value": value, "source_file": source_file}


def roster_cell(key, officials, coverage):
    listed = coverage.get(key, {}).get("officials", "")
    if key in officials:
        detail = "" if listed.lower() in ("", "yes") else " (%s)" % listed
        return cell(KNOWN, "Roster listed" + detail, OFFICIALS_FILE)
    if listed:
        return cell(PARTLY, "The coverage table says %s, but officials.md has no entry" % listed, COVERAGE_FILE)
    return cell(NOT_SURVEYED, NOT_SURVEYED_VALUE, OFFICIALS_FILE)


def meetings_cell(key, coverage):
    row = coverage.get(key)
    if not row:
        return cell(NOT_SURVEYED, NOT_SURVEYED_VALUE, COVERAGE_FILE)
    value = "%s; official text: %s" % (row["platform"], row["official_text"])
    status = PARTLY if row["official_text"].lower().startswith("not seen") else KNOWN
    return cell(status, value, COVERAGE_FILE)


def filing_cell(reg):
    system = SYSTEM_NAMES[reg["system"]]
    note = BASIS_NOTES.get(reg["basis"], reg["basis"])
    if reg["system"] == "unknown":
        return cell(NOT_SEEN, "No filing source found", REGISTRY_FILE)
    status = KNOWN if reg["basis"] == "read" else PARTLY
    code = ", code %s" % reg["aid"] if reg["aid"] else ""
    return cell(status, "%s%s (%s)" % (system, code, note), REGISTRY_FILE)


def gifts_cell(reg):
    """Whether gift rows (Schedule A contributions) can be read by script, from the filing system alone: NetFile's
    filing search answers scripts (findings.md, item 2), SouthTech and city-hosted files are PDFs for which no script
    route was found, and a jurisdiction with no filing source has no rows to read."""
    system = reg["system"]
    if system == "netfile":
        if reg["aid"]:
            return cell(KNOWN, "Readable by script: NetFile transaction search", FINDINGS_FILE)
        return cell(PARTLY, "NetFile, but no agency code seen: transaction search untested", FINDINGS_FILE)
    if system == "southtech":
        return cell(PARTLY, "PDFs only: no script route found, untested", FINDINGS_FILE)
    if system == "own-site":
        return cell(PARTLY, "PDFs on the city's site: no script route found, untested", FINDINGS_FILE)
    return cell(NOT_SEEN, "No filing source, so no gift rows", FINDINGS_FILE)


def news_cell(key, news):
    row = news.get(key)
    if not row:
        return cell(NOT_SURVEYED, NOT_SURVEYED_VALUE, NEWS_FILE)
    return cell(KNOWN, "%d articles with a quote of a listed official, %d kept quotes" % (row["articles"], row["kept_quotes"]),
                NEWS_FILE)


def sort_name(reg):
    """The name a row sorts by within its county: the county's own row carries no 'County of' or 'City and County of'."""
    return re.sub(r"^(?:city and county|county) of ", "", reg["name"], flags=re.I)


def build(registry, coverage, officials, news):
    """The whole table as plain data. `registry` is {key: row}; the other three are the parsers' results."""
    rows = []
    for key, reg in registry.items():
        rows.append({"key": key, "name": reg["name"], "sort_name": sort_name(reg), "county": reg["county"],
                     "kind": reg["kind"],
                     "cells": {"roster": roster_cell(key, officials, coverage),
                               "meetings": meetings_cell(key, coverage),
                               "filing": filing_cell(reg), "gifts": gifts_cell(reg), "news": news_cell(key, news)}})
    unmatched = {}
    for file, found in ((COVERAGE_FILE, coverage), (OFFICIALS_FILE, officials), (NEWS_FILE, news)):
        names = [v["name"] for k, v in found.items() if k not in registry]
        if names:
            unmatched[file] = names
    return {"columns": list(COLUMNS), "rows": rows, "unmatched": unmatched,
            "sources": [REGISTRY_FILE, COVERAGE_FILE, OFFICIALS_FILE, NEWS_FILE, FINDINGS_FILE]}


# --------------------------------------------------------------------------- running it

def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def load_registry():
    path = os.path.join(ROOT, REGISTRY_FILE)
    spec = importlib.util.spec_from_file_location("campaign_finance_registry", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.rows()


def build_from_files_sources():
    return (REGISTRY_FILE, COVERAGE_FILE, OFFICIALS_FILE, NEWS_FILE)


def build_from_files():
    return build(registry_rows(load_registry()), parse_meeting_coverage(_read(COVERAGE_FILE)),
                 parse_officials(_read(OFFICIALS_FILE)), parse_news_coverage(_read(NEWS_FILE)))


def dump(data):
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def main(argv):
    data = build_from_files()
    for file, names in data["unmatched"].items():
        print("%s: no registry row for %s" % (file, ", ".join(names)), file=sys.stderr)
    if "--check" in argv:
        with open(OUTPUT, encoding="utf-8") as f:
            current = f.read()
        if current != dump(data):
            print("%s is out of date; run python -m pairing_site.coverage_build" % os.path.relpath(OUTPUT, ROOT),
                  file=sys.stderr)
            return 1
        return 0
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write(dump(data))
    counts = {}
    for row in data["rows"]:
        for col, c in row["cells"].items():
            counts.setdefault(col, {}).setdefault(c["status"], 0)
            counts[col][c["status"]] += 1
    print("Wrote %d rows to %s" % (len(data["rows"]), os.path.relpath(OUTPUT, ROOT)))
    for col, by in counts.items():
        print("  %-9s %s" % (col, ", ".join("%s %d" % (s, n) for s, n in sorted(by.items()))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
