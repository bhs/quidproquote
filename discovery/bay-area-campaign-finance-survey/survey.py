"""Probe where Bay Area counties and cities publish campaign filings, and profile what can be read.

Run once:  python survey.py
Writes results.md (comparable output) and prints it. Every request is a plain GET, a Socrata
query or a read-only JSON query to NetFile's public Connect2 routes; no login or browser check
is attempted, and a source that refuses is recorded as refused.

Parts:
  1. each jurisdiction's portal address in registry.py: status, system reached, markers;
     a SouthTech address guessed for every jurisdiction still marked unknown;
     how many NetFile portals say their reports are updated overnight;
     1c: the clerk page (or portal page) of every jurisdiction that is not a NetFile agency with a code is read: the NetFile
     codes, SouthTech sites, other portals and Form 460 / amendment PDFs it links, and each SouthTech site is opened
  2. each NetFile agency's public filing log (the feed NetFile documents for republishing), with a made-up
     code as a control, and a mark on the cities The Ballot Book's list names
     (2b: NetFile's agency list matched by name to every jurisdiction with no NetFile code)
  3. open-data catalogs of Bay Area portals: which hold campaign finance datasets
  4. Oakland's open-data Schedule A: columns, years, sitting officials' committees, top donors; 4b: every row read
     once to compare amended report versions with their originals and to total one row per transaction
  5. whether Oakland's top donors also appear by name in San Francisco's DataSF transactions
  6. the council roster of each profiled city from the Legistar Web API (one API shape for every Legistar city)
  7. NetFile: one request to the newer portal API; the older Connect2 API's OpenAPI document, the address its
     retired transaction export points to, the transaction types (read from the list's abbreviations: F460A and F497P1
     are gifts received, F460E and the like are payments), first year of transactions, and the latest years'
     itemized gift rows from the transaction search filtered to each agency's number and to the gift types (7b), matched
     to each profiled city's officials; 7c: the same search for every NetFile jurisdiction with a code, with a control
     agency that does not exist; 7e: one unfiltered page per profiled city tallied by transaction type, with an example row
     of each, to show what gifts and payments look like in the rows
     7d: the largest givers of every jurisdiction read in 7b and 7c, with report labels, government bodies, printers and
     other payees removed by rules and by a light model pass (donor_filter.py), ranked, and put through the priority rubric
  8. sitting officials and the committees whose name carries theirs, from the same rows
  9. the largest Oakland givers grouped into donors and put through the priority rubric
"""

import collections
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import donor_filter
import registry
import survey_lib as lib

HERE = os.path.dirname(os.path.abspath(__file__))
USER_AGENT = "bay-area-campaign-finance-survey (public-records research; low volume)"
if os.environ.get("FETCH_CONTACT_EMAIL"):
    USER_AGENT += "; contact: " + os.environ["FETCH_CONTACT_EMAIL"]
DEADLINE = time.time() + 12 * 60

OAKLAND = "data.oaklandca.gov"
OAKLAND_SCHEDULE_A = "3xq4-ermg"   # Campaign Finance - FPPC Form 460 - Schedule A - Monetary Contributions
DATASF = "https://data.sfgov.org/resource/pitq-e56w.json"
SOCRATA_DOMAINS = [
    "data.sfgov.org", "data.oaklandca.gov", "data.cityofberkeley.info", "data.acgov.org",
    "data.smcgov.org", "data.sonomacounty.ca.gov", "data.marincounty.org", "data.sccgov.org",
    "data.cccounty.us", "data.cityofpaloalto.org", "data.sanjoseca.gov",
]


LEGISTAR = "https://webapi.legistar.com/v1/%s/"
CONNECT2_HOST = "https://netfile.com/Connect2"
NEWER_NETFILE_API = "https://netfile.com/api/public/sites/api/filings/byDate"
TRANSACTION_YEARS = (2026, 2024)   # the latest year and the last other election year
PAGE_SIZE = 1000
MAX_PAGES = 6                      # per agency and year, so the run stays short


TOP_DONORS = 10                    # donors kept per jurisdiction in 7d
FAILURES = []                      # reasons a part could not run; main() writes the results and then exits nonzero


class FetchError(RuntimeError):
    pass


def get(url, timeout=30, retries=2, accept=None):
    """GET url -> (status, final_url, text). HTTP error statuses are returned, not raised;
    only a network failure raises FetchError."""
    headers = {"User-Agent": USER_AGENT}
    if accept:
        headers["Accept"] = accept
    last = None
    for attempt in range(retries + 1):
        if time.time() > DEADLINE:
            raise FetchError("run deadline reached")
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read(2_000_000).decode("utf-8", "replace")
                return resp.status, resp.geturl(), body
        except urllib.error.HTTPError as exc:
            body = exc.read(20000).decode("utf-8", "replace")
            if exc.code in (429, 502, 503, 504) and attempt < retries:
                time.sleep(2 * (attempt + 1))
                last = "HTTP %s" % exc.code
                continue
            return exc.code, url, body
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = str(exc)
            time.sleep(1)
    raise FetchError(last or "unknown network failure")


def get_json(url):
    status, _, text = get(url, accept="application/json")
    if status != 200:
        raise FetchError("HTTP %s: %s" % (status, text[:160].replace("\n", " ")))
    try:
        return json.loads(text)
    except ValueError as exc:
        raise FetchError("not JSON: %s" % exc)


def post_json(url, body, timeout=40):
    """POST a JSON body -> (status, text). HTTP error statuses are returned; a network failure raises FetchError."""
    if time.time() > DEADLINE:
        raise FetchError("run deadline reached")
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "User-Agent": USER_AGENT, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(5_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(20000).decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise FetchError(str(exc))


def soda(domain, dataset, **params):
    query = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    return get_json("https://%s/resource/%s.json?%s" % (domain, dataset, query))


# ---------------------------------------------------------------- 1. portal probes

def probe_portal(row):
    url = row["portal_url"]
    out = {"status": "-", "vendor": "-", "title": "", "markers": []}
    try:
        status, final, text = get(url)
    except FetchError as exc:
        out["status"] = "no answer: %s" % str(exc)[:60]
        return out
    out.update(status=str(status), vendor=lib.vendor_of(final), title=lib.html_title(text)[:70],
               markers=lib.page_markers(text))
    return out


def probe_all():
    rows = [r for r in registry.rows() if r["portal_url"]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(probe_portal, rows))
    for row, res in zip(rows, results):
        row["probe"] = res
    return rows


def section_probes(rows):
    lines = ["## 1. Filing sources by jurisdiction", ""]
    all_rows = registry.rows()
    by_system = lib.count_by(all_rows, "system")
    lines.append("Jurisdictions in the registry: %d (%d counties, %d cities). System named by a page or excerpt: %s. "
                 "No source confirmed: %d." % (
                     len(all_rows), sum(r["kind"] == "county" for r in all_rows),
                     sum(r["kind"] == "city" for r in all_rows),
                     ", ".join("%s %d" % (k, v) for k, v in sorted(by_system.items()) if k != "unknown"),
                     by_system.get("unknown", 0)))
    ok = [r for r in rows if r["probe"]["status"] == "200"]
    lines += ["", "Portal addresses probed: %d; answered 200: %d." % (len(rows), len(ok)), ""]
    table = []
    for r in rows:
        p = r["probe"]
        table.append([r["name"], r["county"], r["system"], r["aid"] or "-", p["status"], p["vendor"],
                      ", ".join(p["markers"]) or "-", p["title"]])
    lines.append(lib.md_table(["Jurisdiction", "County", "System (registry)", "AID", "HTTP", "Answered by", "Markers in page", "Page title"], table))
    netfile_ok = [r for r in ok if r["system"] == "netfile"]
    overnight = [r for r in netfile_ok if "updated overnight" in r["probe"]["markers"]]
    lines += ["", "NetFile portal pages that answered 200: %d; of those, pages saying the reports are updated overnight: %d (%s)." % (
        len(netfile_ok), len(overnight), ", ".join(r["name"] for r in overnight) or "none")]
    return "\n".join(lines), len(ok)


def probe_guess(row, url):
    out = {"url": url, "status": "-", "campaigndocs": False, "title": ""}
    try:
        status, final, text = get(url)
    except FetchError as exc:
        out["status"] = "no answer: %s" % str(exc)[:50]
        return out
    out.update(status=str(status), title=lib.html_title(text)[:60],
               campaigndocs="campaigndocs" in lib.page_markers(text))
    return out


def section_southtech_guesses():
    rows = [r for r in registry.rows() if r["system"] == "unknown"]
    pairs = [(r, url) for r in rows for url in lib.southtech_guesses(r["name"], r["kind"])]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda pair: probe_guess(*pair), pairs))
    hits = {r["name"] for (r, _), g in zip(pairs, results) if g["campaigndocs"]}
    lines = ["## 1b. SouthTech CampaignDocs addresses guessed for jurisdictions with no confirmed source", "",
             "Pattern: southtechhosting.com/<Name>City/CampaignDocsWebRetrieval/ and, for places that call themselves towns, "
             "<Name>Town/ (Windsor's site is WindsorTown; County for counties). A page "
             "counts only when it answers 200 and its text says CampaignDocs eRetrieval; a site that answers for "
             "every name would show as a hit for all of them, so a long list of hits is not evidence.", "",
             "Jurisdictions still marked unknown: %d; addresses tried: %d; jurisdictions with a guessed address answering as CampaignDocs: %d." % (
                 len(rows), len(pairs), len(hits)), ""]
    table = [[r["name"], r["county"], g["url"], g["status"], "yes" if g["campaigndocs"] else "no", g["title"]]
             for (r, _), g in zip(pairs, results)]
    lines.append(lib.md_table(["Jurisdiction", "County", "Address tried", "HTTP", "CampaignDocs page", "Page title"], table))
    return "\n".join(lines)


# ---------------------------------------------------------------- 1c. clerk pages and SouthTech sites read

def read_filing_page(row):
    """Open the page recorded for a jurisdiction and read what it links to (lib.read_clerk_page)."""
    out = {"status": "-", "title": "", "found": None, "text": "", "markers": []}
    try:
        status, final, text = get(row["portal_url"])
    except FetchError as exc:
        out["status"] = "no answer: %s" % str(exc)[:60]
        return out
    out.update(status=str(status), title=lib.html_title(text)[:70], found=lib.read_clerk_page(text, final),
               text=lib.visible_text(text, 160), markers=lib.page_markers(text))
    return out


def section_clerk_pages():
    """1c: the page recorded for every jurisdiction that is not a NetFile agency with a code (city clerk pages, SouthTech
    sites, city-posted lists) is opened and its links are read: NetFile codes, SouthTech sites, other portals and
    Form 460 and amendment PDFs. A NetFile code found here is a lead for registry.py; a page that lists PDFs is the
    city-hosted form."""
    rows = [r for r in registry.rows() if r["portal_url"] and not (r["system"] == "netfile" and r["aid"])]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(read_filing_page, rows))
    lines = ["## 1c. The clerk page or portal page of every jurisdiction without a NetFile code, opened and read", "",
             "Each address recorded in `registry.py` for a jurisdiction that is not a NetFile agency with a code is requested, and its "
             "links are read: NetFile agency codes, SouthTech sites, other e-filing portals, and links that are PDFs (a Form 460 file "
             "by name, an amendment by name). SouthTech sites are single-page applications, so the text shown is whatever the first "
             "response holds. 'Reading' is a reading of the page's links, not a statement of what the city does.", ""]
    table, new_codes = [], []
    for r, res in zip(rows, results):
        f = res["found"] or {"netfile": [], "southtech": [], "portals": [], "pdfs": 0, "amendment_pdfs": 0, "form460_links": 0}
        verdict = lib.clerk_page_verdict(f, res["status"]) if res["found"] else res["status"]
        if r["system"] in ("southtech",) and "campaigndocs" in res["markers"]:
            verdict = "CampaignDocs eRetrieval page"
        if f["netfile"] and not r["aid"]:
            new_codes.append("%s: %s" % (r["name"], ", ".join(f["netfile"])))
        table.append([r["name"], r["system"], r["portal_url"][:90], res["status"], res["title"],
                      "; ".join(["NetFile " + c for c in f["netfile"][:3]] + ["SouthTech " + u.split("southtechhosting.com/")[-1][:40] for u in f["southtech"][:2]] +
                                [u[:50] for u in f["portals"][:2]]) or "-",
                      "%d (%d named 460, %d named amendment)" % (f["pdfs"], f["form460_links"], f["amendment_pdfs"]),
                      verdict, res["text"] if r["basis"] == "probe" else ""])
    answered = sum(1 for res in results if res["status"] == "200")
    lines += ["Pages requested: %d; answered 200: %d. NetFile codes linked from pages of jurisdictions that have none recorded: %s." % (
        len(rows), answered, "; ".join(new_codes) or "none"), "",
        lib.md_table(["Jurisdiction", "System (registry)", "Address read", "HTTP", "Page title", "Systems linked", "PDF links", "Reading", "Start of the page (SouthTech sites found by address)"], table)]
    return "\n".join(lines)


# ---------------------------------------------------------------- 2. NetFile filing logs

def probe_log(row):
    url = lib.netfile_urls(row["aid"])["filing_log"]
    try:
        status, _, text = get(url, accept="application/rss+xml, application/xml")
    except FetchError as exc:
        return [row["name"], row["aid"], "no answer", str(exc)[:60], "-"]
    if status != 200:
        return [row["name"], row["aid"], "HTTP %d" % status, "-", "-"]
    try:
        items = lib.parse_filing_log(text)
    except ValueError as exc:
        return [row["name"], row["aid"], "200 but unreadable", str(exc)[:60], "-"]
    first = items[0] if items else {}
    return [row["name"], row["aid"], "%d items" % len(items), first.get("title", "")[:60], first.get("date", "")]


CONTROL_CODE = "ZZNOSUCHAGENCY"


def section_logs():
    rows = [r for r in registry.rows() if r["system"] == "netfile" and r["aid"]]
    control = {"name": "(control: a code that is not an agency)", "aid": CONTROL_CODE}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        table = list(pool.map(probe_log, rows + [control]))
    marked = []
    for row, line in zip(rows + [control], table):
        marked.append(line + ["yes" if row["name"] in lib.BALLOT_BOOK_CITIES else ""])
    lines = ["## 2. NetFile public filing logs (last 15 days or 1,000 items, per NetFile's own description)", "",
             "One feed per agency code in the registry, and one request with a code that is not an agency. The item "
             "count is how many filings, paper-only filings included, the agency received in the window; the newest "
             "item shows what an entry looks like. If the control answers like the agencies, an answer here does not "
             "show that a code exists. The last column marks the cities The Ballot Book's list names.", "",
             lib.md_table(["Agency", "AID", "Answer", "Newest item title", "Newest item date", "On The Ballot Book's list"], marked)]
    return "\n".join(lines)


def load_connect2_spec():
    """Connect2's OpenAPI document: (spec or None, text lines for section 7b, transaction-by-year route, search route)."""
    lines = []
    spec_url = CONNECT2_HOST + "/api/openapi.json"
    try:
        status, _, text = get(spec_url, retries=0, accept="application/json")
        lines.append("GET `%s` -> HTTP %s." % (spec_url, status))
        if status == 200:
            spec = json.loads(text)
            paths = sorted(spec.get("paths", {}))
            year_route = lib.connect2_year_route(spec)
            search_route = lib.route_containing(spec, "search/transaction/query")
            lines.append("The document lists %d paths. Paths about transactions, filers, entities or agencies: %s." % (
                len(paths), ", ".join("`%s`" % p for p in paths if re.search(r"transaction|filer|entit|candidate|agenc", p, re.I))[:2000] or "none"))
            lines.append("Transaction-by-year route chosen: %s. Transaction-search route chosen: %s." % (
                ("`%s`" % year_route) if year_route else "none found", ("`%s`" % search_route) if search_route else "none found"))
            if search_route:
                lines.append("Fields the document lists for the search request body: %s." % (
                    ", ".join(sorted(lib._body_properties(spec, search_route))) or "none listed"))
            return spec, lines, year_route, search_route
    except (FetchError, ValueError) as exc:
        lines.append("GET `%s` -> not read: %s" % (spec_url, str(exc)[:100]))
    return None, lines, None, None


def section_netfile_agencies(spec):
    """NetFile's own list of agencies, matched by name to every jurisdiction that has no NetFile code in the registry."""
    lines = ["## 2b. NetFile's agency list matched by name to jurisdictions with no NetFile code", ""]
    candidates = ["/public/campaign/agencies"] + [p for p in lib.agency_routes(spec) if p != "/public/campaign/agencies"]
    records, tried = [], []
    for path in candidates:
        for method in ("GET", "POST"):
            url = connect2_url(path)
            try:
                if method == "GET":
                    status, _, text = get(url, retries=0, accept="application/json")
                else:
                    status, text = post_json(url, {})
            except FetchError as exc:
                tried.append("%s `%s` -> no answer: %s" % (method, path, str(exc)[:60]))
                continue
            note = "%s `%s` -> HTTP %s" % (method, path, status)
            if status == 200:
                try:
                    got = lib.agency_records(json.loads(text))
                except ValueError:
                    got = []
                note += ", %d agencies read" % len(got)
                if got:
                    tried.append(note)
                    records = got
                    break
            else:
                note += " (%s)" % " ".join(text.split())[:80]
            tried.append(note)
        if records:
            break
    lines += ["Requests: " + "; ".join(tried) + ".", ""]
    if not records:
        return "\n".join(lines + ["No agency list was read, so no jurisdiction was matched."]), [], []
    lines += ["Agencies in the list: %d. Each jurisdiction marked unknown, and each NetFile jurisdiction with no code, is "
              "matched on its name (the words city, town and county of dropped); a match is a name match, then its "
              "filing log is requested (section 2 shows what a made-up code returns)." % len(records), ""]
    table, found = [], []
    for r in registry.rows():
        if r["aid"] or r["system"] not in ("unknown", "netfile"):
            continue
        hits = lib.match_agency(r["name"], r["kind"], records)
        if not hits:
            table.append([r["name"], r["system"], "no agency of that name", "", "", "yes" if r["name"] in lib.BALLOT_BOOK_CITIES else ""])
            continue
        for name, code, number in hits:
            answer = probe_log({"name": r["name"], "aid": code})[2] if code else "no code in the list"
            table.append([r["name"], r["system"], name, code or number, answer, "yes" if r["name"] in lib.BALLOT_BOOK_CITIES else ""])
            found.append(r["name"])
    lines.append(lib.md_table(["Jurisdiction", "System (registry)", "Agency name in NetFile's list", "Code or number", "Filing log answer", "On The Ballot Book's list"], table))
    lines += ["", "Jurisdictions with no code in the registry that match an agency: %d of %d." % (len(set(found)), len(table))]
    return "\n".join(lines), found, records


# ---------------------------------------------------------------- 3. open-data catalogs

def section_catalogs():
    lines = ["## 3. Campaign finance datasets on Bay Area open-data portals (Socrata catalog search 'campaign')", ""]
    table = []
    for domain in SOCRATA_DOMAINS:
        url = ("https://api.us.socrata.com/api/catalog/v1?only=datasets&limit=40&q=campaign&domains=%s&search_context=%s"
               % (domain, domain))
        try:
            data = get_json(url)
        except FetchError as exc:
            table.append([domain, "-", "-", "-", "not searched: %s" % str(exc)[:80]])
            continue
        hits = [d["resource"] for d in data.get("results", []) if "campaign" in d["resource"].get("name", "").lower()
                or "campaign" in (d["resource"].get("description") or "").lower()[:300]]
        if not hits:
            table.append([domain, "0", "-", "-", "no campaign dataset found"])
        for res in hits:
            table.append([domain, res.get("id"), res.get("name", "")[:70], (res.get("data_updated_at") or "")[:10],
                          (res.get("description") or "")[:100].replace("\n", " ")])
    lines.append(lib.md_table(["Portal", "Dataset id", "Name", "Data updated", "Description (start)"], table))
    return "\n".join(lines)


# ---------------------------------------------------------------- 4. Oakland profile

def oakland_columns():
    meta = get_json("https://%s/api/views/%s.json" % (OAKLAND, OAKLAND_SCHEDULE_A))
    cols = [(c["fieldName"], c.get("dataTypeName", ""), c.get("name", "")) for c in meta.get("columns", [])
            if not c["fieldName"].startswith(":")]
    return meta, cols


def section_oakland():
    lines = ["## 4. Oakland: Schedule A on the city's open-data portal", ""]
    try:
        meta, cols = oakland_columns()
    except FetchError as exc:
        return "\n".join(lines + ["Not computed: %s" % exc]), None
    names = [c[0] for c in cols]
    lines += ["Dataset %s: %s. Rows updated at: %s. %d columns." % (
        OAKLAND_SCHEDULE_A, meta.get("name"), meta.get("rowsUpdatedAt"), len(cols)), "",
        "Columns (field name, type): " + "; ".join("%s (%s)" % (n, t) for n, t, _ in cols), ""]

    rec = lib.pick_column(names, [r"filer.?nam", r"recipient", r"committee.?name", r"filer"])
    amt = lib.pick_column(names, [r"tran.?amt.?1", r"amount", r"amt"])
    date = lib.pick_column(names, [r"tran.?date", r"calculated.?date", r"rpt.?date", r"date"])
    dlast = lib.pick_column(names, [r"tran.?naml", r"contributor.?last", r"last.?name", r"naml"])
    dfirst = lib.pick_column(names, [r"tran.?namf", r"contributor.?first", r"first.?name", r"namf"])
    amend = [n for n in names if "amend" in n.lower() or "version" in n.lower() or "report_num" in n.lower()]
    lines += ["Columns chosen by name pattern: recipient=%s, amount=%s, date=%s, donor last=%s, donor first=%s; "
              "amendment-related columns: %s." % (rec, amt, date, dlast, dfirst, ", ".join(amend) or "none"), ""]
    if not (rec and amt and date):
        return "\n".join(lines + ["Not computed: the recipient, amount or date column was not recognised."]), None

    for col in amend:
        try:
            vals = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{"$select": "%s as v, count(*) as n" % col, "$group": "v", "$order": "n desc", "$limit": "8"})
            lines.append("Values of %s (most common 8): %s." % (col, ", ".join("%s: %s" % (v.get("v"), v.get("n")) for v in vals)))
        except FetchError as exc:
            lines.append("Values of %s not computed: %s" % (col, exc))
    if amend:
        lines.append("")

    try:
        total = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{"$select": "count(*) as n, min(%s) as first, max(%s) as last" % (date, date)})[0]
        lines.append("Itemized Schedule A rows: %s; transaction dates %s to %s." % (total.get("n"), (total.get("first") or "")[:10], (total.get("last") or "")[:10]))
    except FetchError as exc:
        lines.append("Row count not computed: %s" % exc)
    # Do amended versions sit beside the originals? A transaction id that appears in more than one report version says so.
    fid = lib.pick_column(names, [r"^filer_id$"])
    tid = lib.pick_column(names, [r"^tran_id$"])
    rnum = next((n for n in amend if "report_num" in n.lower()), None)
    if fid and tid and rnum:
        try:
            dups = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{
                "$select": "%s as f, %s as t, count(*) as n" % (fid, tid), "$group": "f, t",
                "$having": "count(*) > 1", "$order": "n desc", "$limit": "3"})
            distinct = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{"$select": "count(distinct %s) as n" % tid})[0].get("n")
            lines += ["", "Transaction ids that appear in more than one row (top 3 of the groups): %s. Distinct %s values: %s." % (
                ", ".join("%s / %s: %s rows" % (d.get("f"), d.get("t"), d.get("n")) for d in dups) or "none", tid, distinct)]
            for d in dups[:2]:
                versions = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{
                    "$select": "%s as report_num, rpt_date, %s as amount, %s as date" % (rnum, amt, date),
                    "$where": "%s=%s AND %s=%s" % (fid, lib.soql_quote(d.get("f")), tid, lib.soql_quote(d.get("t"))),
                    "$order": rnum, "$limit": "6"})
                lines.append("Versions of %s / %s: %s." % (d.get("f"), d.get("t"), "; ".join(
                    "report %s filed %s, amount %s" % (v.get("report_num"), (v.get("rpt_date") or "")[:10], v.get("amount")) for v in versions)))
        except (FetchError, IndexError) as exc:
            lines.append("Amended-row check not computed: %s" % str(exc)[:120])
    try:
        years = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{"$select": "date_extract_y(%s) as y, count(*) as n" % date, "$group": "y", "$order": "y desc", "$limit": "8"})
        lines += ["", "Rows by transaction year (latest 8): " + ", ".join("%s: %s" % (y.get("y"), y.get("n")) for y in years)]
    except FetchError as exc:
        lines.append("Rows by year not computed: %s" % exc)

    lines += ["", "### Sitting officials and the committees whose name carries theirs", "",
              "Matched by the official's surname inside the recipient-name column; every match is a committee name "
              "to be read, not a confirmed tie (a surname is not a person)."]
    table = []
    ofc = lib.pick_column(names, [r"tblcover_offic_dscr", r"offic.*dscr", r"office"])
    for off in lib.OAKLAND_OFFICIALS:
        where = "upper(%s) like %s" % (rec, lib.soql_quote("%" + off["last"].upper() + "%"))
        try:
            data = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{
                "$select": "%s as committee, count(*) as n, sum(%s) as total, min(%s) as first, max(%s) as last%s" % (
                    rec, amt, date, date, (", max(%s) as office_text" % ofc) if ofc else ""),
                "$where": where, "$group": rec, "$order": "total desc", "$limit": "12"})
        except FetchError:
            try:
                data = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{
                    "$select": "%s as committee, count(*) as n, min(%s) as first, max(%s) as last" % (rec, date, date),
                    "$where": where, "$group": rec, "$limit": "12"})
            except FetchError as exc:
                table.append([off["name"], off["office"], "not computed: %s" % str(exc)[:80], "", "", "", "", ""])
                continue
        if not data:
            table.append([off["name"], off["office"], "no committee name matched", "", "", "", "", ""])
        for d in data:
            table.append([off["name"], off["office"], d.get("committee"), d.get("n"), lib.money(d.get("total")),
                          (d.get("first") or "")[:10], (d.get("last") or "")[:10], d.get("office_text") or ""])
    lines.append(lib.md_table(["Official", "Office", "Committee (recipient name)", "Rows", "Schedule A total", "First", "Last", "Office on the filing's cover page (%s)" % (ofc or "no such column")], table))

    top = []
    if dlast:
        sel = "%s as last, %s as first, count(*) as n, sum(%s) as total" % (dlast, dfirst or dlast, amt)
        grp = "%s, %s" % (dlast, dfirst) if dfirst else dlast
        try:
            top = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{
                "$select": sel if dfirst else "%s as last, count(*) as n, sum(%s) as total" % (dlast, amt),
                "$where": "%s >= '2022-01-01T00:00:00'" % date, "$group": grp, "$order": "total desc", "$limit": "25"})
            lines += ["", "### Largest itemized givers since 2022-01-01 (all Oakland committees, name as filed)", "",
                      lib.md_table(["Name as filed", "First name", "Rows", "Total"],
                                   [[t.get("last"), t.get("first", ""), t.get("n"), lib.money(t.get("total"))] for t in top]),
                      "", "Totals add rows for every committee in the dataset, including measure and independent committees; "
                      "the same giver under two spellings is two lines."]
        except FetchError as exc:
            lines.append("\nTop givers not computed: %s" % exc)
    return "\n".join(lines), top


OAKLAND_PAGE = 5000
OAKLAND_MAX_PAGES = 20


def section_oakland_versions():
    """Every Schedule A row read once (a few columns): do amended versions sit beside originals, and what do
    the totals come to with one row per transaction? Returns (text, giver totals since 2022 with one row per transaction)."""
    lines = ["### 4b. Amended report versions against their originals, and totals with one row per transaction", ""]
    cols = "filer_id,filer_naml,tran_id,report_num,rpt_date,tran_amt1,tran_date,tran_naml,tran_namf"
    rows = []
    try:
        for page in range(OAKLAND_MAX_PAGES):
            batch = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{"$select": cols, "$order": ":id",
                                                         "$limit": str(OAKLAND_PAGE), "$offset": str(page * OAKLAND_PAGE)})
            rows += batch
            if len(batch) < OAKLAND_PAGE:
                break
        else:
            lines.append("Stopped after %d pages of %d rows; the figures below cover those rows only." % (OAKLAND_MAX_PAGES, OAKLAND_PAGE))
    except FetchError as exc:
        return "\n".join(lines + ["Not computed after %d rows: %s" % (len(rows), str(exc)[:120])]), {}
    rep = lib.version_report(rows)
    lines += [
        "Rows read: %d, in %d groups (a group is the rows sharing a filer id and a transaction id); %d groups hold more than one row." % (
            rep["rows"], rep["groups"], rep["groups_with_several_rows"]),
        "", "- Groups holding more than one report version (an amended row sits beside an earlier one): %d. In %d of them the amount differs between versions." % (
            rep["amended_beside"], rep["amount_changed"]),
        "- Groups whose several rows are all one report version, filed on different dates (the same transaction listed in more than one report): %d. In %d of those groups the rows differ in amount or transaction date (a transaction id reused for different transactions, which one row per group would merge)." % (
            rep["repeated_same_version"], rep["repeated_differing"]),
        "- Rows of report version 1 or higher: %d. Of those, rows whose group also holds a version 0 row: %d; rows with no version 0 row in their group (the original is not in the dataset, or the transaction is new in the amendment): %d." % (
            rep["amended_rows"], rep["amended_rows_with_original"], rep["amended_rows_without_original"]),
        "- Sum of every row's amount: %s. Sum with one row per group (highest report version, then latest report date): %s." % (
            lib.money(rep["all_rows_total"]), lib.money(rep["latest_total"])), ""]
    examples = lib.amended_examples(rows)
    if examples:
        lines.append("Groups with more than one version (filer id / transaction id: report, report date, amount): " + "; ".join(
            "%s / %s: %s" % (k[0], k[1], ", ".join("%d, %s, %s" % (v, d, a) for v, d, a in vs)) for k, vs in examples) + ".")
    else:
        lines.append("No group holds more than one report version.")
    table = []
    for off in lib.OAKLAND_OFFICIALS:
        mine = [r for r in rows if lib.committee_match(r.get("filer_naml") or "", off)]
        for name in sorted({r.get("filer_naml") for r in mine}):
            rs = [r for r in mine if r.get("filer_naml") == name]
            latest = lib.latest_per_transaction(rs)
            table.append([off["name"], name, len(rs), len(latest),
                          lib.money(sum(lib._to_float(r.get("tran_amt1")) for r in rs)),
                          lib.money(sum(lib._to_float(r.get("tran_amt1")) for r in latest))])
    lines += ["", "Committees whose name carries a sitting official's surname (as in the table above): rows, rows with one per transaction, "
              "and the Schedule A total both ways.", "",
              lib.md_table(["Official", "Committee (recipient name)", "Rows", "Rows, one per transaction", "Total, every row", "Total, one row per transaction"], table)]
    return "\n".join(lines), lib.giver_totals(rows, "2022-01-01")


# ---------------------------------------------------------------- 5. cross-jurisdiction check

def section_cross(top):
    lines = ["## 5. Do Oakland's largest givers appear by name in San Francisco's Schedule A?", ""]
    if not top:
        return "\n".join(lines + ["Not computed: no Oakland donor list."])
    table = []
    for t in top:
        last, first = t.get("last") or "", t.get("first") or ""
        key_last, key_first = lib.normalize_donor(last, first)
        if not key_last:
            continue
        where = "form_type='A' AND upper(transaction_last_name)=%s" % lib.soql_quote(last.upper().strip())
        if first.strip():
            where += " AND upper(transaction_first_name)=%s" % lib.soql_quote(first.upper().strip())
        try:
            res = get_json(DATASF + "?" + urllib.parse.urlencode(
                {"$select": "count(*) as n, sum(calculated_amount) as total, max(calculated_date) as last", "$where": where},
                quote_via=urllib.parse.quote))
            r = res[0] if res else {}
            table.append([("%s %s" % (first, last)).strip(), lib.money(t.get("total")), r.get("n", "0"), lib.money(r.get("total")), (r.get("last") or "")[:10]])
        except FetchError as exc:
            table.append([("%s %s" % (first, last)).strip(), lib.money(t.get("total")), "not computed", str(exc)[:60], ""])
    lines += ["Exact match on the name as filed (upper-cased), form_type A only. A match is a spelling that agrees, "
              "not proof of one giver; an organisation that files under a different spelling in the other city shows 0.", "",
              lib.md_table(["Oakland giver", "Oakland total since 2022", "SF Schedule A rows (same name)", "SF total", "SF latest date"], table)]
    return "\n".join(lines)



# ---------------------------------------------------------------- 6. Legistar rosters

def legistar_roster(profile):
    client = profile["legistar"]
    base = LEGISTAR % client
    try:
        bodies = get_json(base + "Bodies?" + urllib.parse.urlencode({"$top": "300"}, quote_via=urllib.parse.quote))
    except FetchError as exc:
        return [profile["city"], client, "no Legistar answer: %s" % str(exc)[:70], "", "", ""]
    body = lib.council_body(bodies)
    if not body:
        return [profile["city"], client, "answers (%d bodies)" % len(bodies), "no council body found", "", ""]
    records = None
    for url in (base + "Bodies/%s/OfficeRecords?$top=300" % body["BodyId"],
                base + "OfficeRecords?$top=300&$filter=" + urllib.parse.quote("OfficeRecordBodyId eq %s" % body["BodyId"])):
        try:
            records = get_json(url)
            break
        except FetchError:
            continue
    if records is None:
        return [profile["city"], client, "answers (%d bodies)" % len(bodies), body.get("BodyName"), "office records not read", ""]
    members = lib.current_members(records)
    missing, extra = lib.roster_diff(profile["officials"], members)
    return [profile["city"], client, "answers", body.get("BodyName"),
            "; ".join("%s (%s)" % (m["name"], m["title"] or "member") for m in members) or "none in force",
            "roster not in Legistar: %s. Legistar not in roster: %s." % (", ".join(missing) or "none", ", ".join(extra) or "none")]


def section_legistar():
    lines = ["## 6. Council rosters from the Legistar Web API", "",
             "Legistar's Web API has one shape for every city that runs Legistar (`webapi.legistar.com/v1/<client>/`): "
             "the bodies, and the office records of each body with start and end dates. The client name is a guess from the "
             "city's name; a city that does not run Legistar answers with an error. Members shown are office records still "
             "in force today. The roster the other sections use is in `survey_lib.py` (read from each city's own page).", ""]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        table = list(pool.map(legistar_roster, lib.CITY_PROFILES))
    lines.append(lib.md_table(["City", "Client tried", "Answer", "Council body", "Members in force", "Compared with the roster used here"], table))
    return "\n".join(lines)


# ---------------------------------------------------------------- 7. NetFile: newer API and Connect2

def section_newer_api():
    lines = ["## 7. NetFile: the newer portal API, then the Connect2 API", "",
             "### 7a. The newer portal API, requested once", ""]
    try:
        status, _, text = get(NEWER_NETFILE_API, retries=0, accept="application/json")
        body = " ".join(text.split())[:200]
        lines.append("GET `%s` -> HTTP %s. Start of the body: `%s`" % (NEWER_NETFILE_API, status, body))
        lines.append("")
        lines.append("A 401 with 'A valid session is required' matches the access change two developer reports describe "
                     "(openoakland/disclosure-alert #181, nikolai-laba/votestack #16); any other answer is what the portal API does today.")
    except FetchError as exc:
        lines.append("GET `%s` -> no answer: %s" % (NEWER_NETFILE_API, str(exc)[:100]))
    return "\n".join(lines)


def connect2_url(path):
    if path.lower().startswith("/api/"):
        return CONNECT2_HOST + path
    return CONNECT2_HOST + "/api" + (path if path.startswith("/") else "/" + path)


def read_search(route, number, aid, date_start, date_end, sort_order, type_id=None, max_pages=MAX_PAGES):
    """Itemized rows of one agency from Connect2's transaction search, filtered to the agency by its number and
    to a date window: (status, rows, note). The search ignores a body that does not name its fields, so the body
    is lib.search_body and each caller checks the rows' agency field (lib.agency_filter_check)."""
    rows, note = [], ""
    for page in range(max_pages):
        body = lib.search_body(number, date_start, date_end, page, PAGE_SIZE, sort_order, type_id)
        try:
            status, text = post_json(connect2_url(route), body)
        except FetchError as exc:
            return "no answer", rows, str(exc)[:80]
        if status != 200:
            return "HTTP %d" % status, rows, " ".join(text.split())[:120]
        try:
            data = json.loads(text)
        except ValueError:
            return "200 but not JSON", rows, " ".join(text.split())[:120]
        batch = data.get("results") if isinstance(data, dict) else data
        if not isinstance(batch, list) or not batch:
            break
        rows += batch
        if len(batch) < PAGE_SIZE:
            break
    else:
        note = "stopped after %d pages of %d rows" % (max_pages, PAGE_SIZE)
    return "200", rows, note


def read_receipt_types():
    """Connect2's list of transaction types (GET, then POST): (ids of gifts received, {id: label}, text for the report).
    The list's objects carry an id and an abbreviation such as F460A (monetary contributions) or F460E (payments made);
    lib.receipt_type_ids reads the gifts received (F460A and F497P1) from them."""
    path = "/public/campaign/list/transaction/types"
    note = ""
    for method in ("GET", "POST"):
        try:
            if method == "GET":
                status, _, text = get(connect2_url(path), retries=0, accept="application/json")
            else:
                status, text = post_json(connect2_url(path), {})
        except FetchError as exc:
            note = "%s `%s` -> no answer: %s" % (method, path, str(exc)[:80])
            continue
        note = "%s `%s` -> HTTP %s. Start of the body: `%s`" % (method, path, status, " ".join(text.split())[:300])
        if status == 200:
            try:
                data = json.loads(text)
            except ValueError:
                data = None
            labels = lib.transaction_type_labels(data) if data is not None else {}
            ids = lib.receipt_type_ids(data) if data is not None else []
            if labels:
                return ids, labels, note + ". %d types read; gifts received: %s." % (len(labels), ids or "none")
    return [], {}, note + ". No type could be read, so rows cannot be told apart by type."


def read_gift_rows(route, number, aid, date_start, date_end, sort_order, type_ids, max_pages=MAX_PAGES):
    """Itemized gift rows of one agency: one series of searches per gift type id (the search takes one transactionType),
    merged. With no type ids, one unfiltered series. Returns (status, rows, note); status is '200' when every series
    answered, else the failures."""
    rows, failures, notes = [], [], []
    for tid in list(type_ids) or [None]:
        status, got, note = read_search(route, number, aid, date_start, date_end, sort_order, tid, max_pages=max_pages)
        rows += got
        if status != "200":
            failures.append("%s (type %s)" % (status, tid))
        if note:
            notes.append(note)
    return ("200" if not failures else "; ".join(failures)), rows, "; ".join(notes)


def date_window(year):
    return "%d-01-01T00:00:00" % year, "%d-12-31T23:59:59" % year


def profile_connect2(profile, route, number, type_ids, labels):
    """Per city: first year, row keys, committees matched to officials, top givers. Rows come from the transaction
    search filtered to the agency's number and to the gift types (F460A, F497P1), largest amounts first, and are kept
    only if their agency field agrees and their type is a gift; payments, loans and in-kind rows are counted, not added."""
    out = {"city": profile["city"], "aid": profile["aid"], "number": number, "first_year": "-", "status": [],
           "keys": [], "types": "", "matches": [], "givers": [], "pool": [], "rows": 0, "note": "", "filter": [], "left_out": ""}
    aid = profile["aid"]
    try:
        status, text = post_json(connect2_url("/public/campaign/export/cal201/transaction/firstyear/" + aid), {"aid": aid})
        out["first_year"] = str(json.loads(text).get("year", "-")) if status == 200 else "HTTP %d" % status
    except (FetchError, ValueError) as exc:
        out["first_year"] = "no answer: %s" % str(exc)[:50]
    if not route:
        out["note"] = "no transaction search route found in the OpenAPI document"
        return out
    if number is None:
        out["note"] = "no agency number in NetFile's agency list for code %s, so the search cannot be filtered to it" % aid
        return out
    rows, left_out = [], collections.Counter()
    for year in TRANSACTION_YEARS:
        start, end = date_window(year)
        status, got, note = read_gift_rows(route, number, aid, start, end, lib.SORT_AMOUNT_DESCENDING, type_ids)
        kept, check = lib.agency_filter_check(got, number, aid)
        gifts, other = lib.keep_gifts(kept, type_ids)
        left_out.update(str(labels.get(lib._as_int(r.get("transactionType")), r.get("transactionType"))) for r in other)
        out["status"].append("%s: %s, %d rows read%s" % (year, status, len(got), (" (%s)" % note) if note else ""))
        out["filter"].append("%s: %s" % (year, check))
        rows += gifts
    out["rows"] = len(rows)
    out["left_out"] = ", ".join("%s %d" % kv for kv in left_out.most_common(6))
    if not rows:
        return out
    keys = sorted({k for r in rows[:200] if isinstance(r, dict) for k in r})
    out["keys"] = keys
    name_key = lib.pick_key(keys, [r"^filerName$", r"filer.?name"])
    amount_key = lib.pick_key(keys, [r"^amount$", r"amount"])
    date_key = lib.pick_key(keys, [r"^date$", r"tran.?date", r"date"])
    donor_key = lib.pick_key(keys, [r"^name$", r"^entityName$", r"entity.?name", r"contributor", r"last.?name"])
    summary = lib.type_summary(rows, labels)
    out["types"] = "transactionType: " + ", ".join("%s %s %d" % (k, v["label"] or "?", v["rows"]) for k, v in sorted(summary.items(), key=lambda kv: -kv[1]["rows"])[:8])
    receipts = rows
    if not type_ids:
        out["note"] = "gift types not identified in NetFile's type list: totals add every itemized row, payments included"
    if not (name_key and amount_key):
        out["note"] = "filer name or amount field not recognised (keys: %s)" % ", ".join(keys)[:200]
        return out
    by_filer = lib.summarise_by_filer(receipts, name_key, amount_key, date_key or "date")
    out["matches"] = lib.match_officials(profile["officials"], by_filer)
    if donor_key:
        by_donor = lib.summarise_by_filer(receipts, donor_key, amount_key, date_key or "date")
        out["givers"] = sorted(by_donor.items(), key=lambda kv: -kv[1]["total"])[:10]
        out["pool"] = lib.giver_pool([dict(r, name=r.get(donor_key), amount=r.get(amount_key), date=r.get(date_key or "date"))
                                      for r in receipts])
    return out


def probe_retired_export_target():
    """The address the retired export's refusal names: what a plain GET returns."""
    url = "https://netfile.com/connect2/public/"
    try:
        status, final, text = get(url, retries=0)
    except FetchError as exc:
        return ["GET `%s` -> no answer: %s" % (url, str(exc)[:100])]
    out = ["GET `%s` -> HTTP %s (final address `%s`). Title: `%s`. Start of the body: `%s`." % (
        url, status, final, lib.html_title(text)[:80], " ".join(text.split())[:200])]
    return out


COVERAGE_FROM = "2024-01-01T00:00:00"


def coverage_row(row, route, number, type_ids):
    """One NetFile agency: one page of its largest receipts since 2024, to show what a search returns per city.
    Returns (table row, pool of its largest givers for 7d)."""
    name, aid = row["name"], row["aid"]
    if number is None:
        return [name, aid, "-", "no agency number in NetFile's list", "", "", "", "", ""], []
    status, got, _ = read_gift_rows(route, number, aid, COVERAGE_FROM, None, lib.SORT_AMOUNT_DESCENDING, type_ids, max_pages=1)
    kept, check = lib.agency_filter_check(got, number, aid)
    kept, _other = lib.keep_gifts(kept, type_ids)
    if not kept:
        return [name, aid, number, status, len(got), check, "", "", ""], []
    keys = sorted({k for r in kept[:50] for k in r})
    amount_key = lib.pick_key(keys, [r"^amount$", r"amount"]) or "amount"
    date_key = lib.pick_key(keys, [r"^date$", r"date"]) or "date"
    committees = lib.summarise_by_filer(kept, "filerName", amount_key, date_key)
    givers = lib.summarise_by_filer(kept, "name", amount_key, date_key)
    dates = sorted(str(r.get(date_key) or "")[:10] for r in kept if r.get(date_key))
    top_c = sorted(committees.items(), key=lambda kv: -kv[1]["total"])[:3]
    top_g = sorted(givers.items(), key=lambda kv: -kv[1]["total"])[:3]
    pool = lib.giver_pool([dict(r, amount=r.get(amount_key), date=r.get(date_key)) for r in kept])
    return [name, aid, number, status, len(kept), check,
            "%s to %s" % (dates[0], dates[-1]) if dates else "",
            "; ".join("%s (%s)" % (n[:50], lib.money(st["total"])) for n, st in top_c),
            "; ".join("%s (%s)" % (n[:40], lib.money(st["total"])) for n, st in top_g)], pool


def section_coverage(route, agency_recs, type_ids):
    """7c: the same search for every NetFile jurisdiction with a code, plus a control with an agency number that does not exist.
    Returns (text, pools): pools maps each jurisdiction to its largest givers on the page read."""
    lines = ["### 7c. The transaction search for every NetFile jurisdiction with a code", "",
             "One request per gift type and jurisdiction: the agency's number (from NetFile's agency list, found by code), gifts received (types F460A and F497P1) dated "
             "%s or later, largest first, one page of %d rows. A row counts only if its agency field agrees (section 7b explains "
             "the check). The control asks for an agency number that does not exist; if the search filters, it returns no rows." % (
                 COVERAGE_FROM[:10], PAGE_SIZE), ""]
    if not route or not agency_recs:
        return "\n".join(lines + ["Not run: no search route or no agency list."]), {}
    rows = [r for r in registry.rows() if r["system"] == "netfile" and r["aid"]]
    try:
        status, got, _ = read_search(route, 999999, "ZZ", COVERAGE_FROM, None, lib.SORT_AMOUNT_DESCENDING, None, max_pages=1)
        lines += ["Control (agency number 999999): %s, %d rows returned." % (status, len(got)), ""]
    except FetchError as exc:
        lines += ["Control not run: %s" % str(exc)[:100], ""]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        done = list(pool.map(lambda r: coverage_row(r, route, lib.agency_number(agency_recs, r["aid"]), type_ids), rows))
    table = [d[0] for d in done]
    pools = {r["name"]: d[1] for r, d in zip(rows, done) if d[1]}
    usable = [t for t in table if isinstance(t[4], int) and t[4] > 0 and t[7]]
    lines += ["Jurisdictions with a NetFile code: %d. Agency number found: %d. Returned rows of their own agency: %d." % (
        len(rows), sum(1 for t in table if t[2] not in ("-", None)), len(usable)), "",
        lib.md_table(["Jurisdiction", "Code", "Agency number", "Answer", "Rows of the agency", "Agency check", "Transaction dates", "Largest committees by receipts (page read)", "Largest givers (page read)"], table),
        "", "Totals add the rows of one page only, so they are a lower bound on a committee's or giver's total. "
        "The givers column is the page's raw largest names among gift rows (a gift row can still name a candidate's own committee or a label such as \"Previous Balance\" as its source); 7d filters them."]
    return "\n".join(lines), pools


def section_donors(pools):
    """7d: each jurisdiction's largest givers with plain non-donors removed, ranked, and put through the priority rubric.

    `pools` maps a jurisdiction to its largest giver names (lib.giver_pool). Report labels, government bodies, printers
    and mailers are removed by rules; a light model pass reads what is left and removes payees, vendors and candidates'
    own committees. A call that fails is shown here as a failure and makes the run exit nonzero."""
    lines = ["### 7d. Largest donors per jurisdiction, with report labels, government bodies and payees removed", "",
             "The rows of 7b and 7c include every itemized row the search returns, so the party on a row can be a donor, a payee "
             "(a printer, a consultant), a government body or a report label such as \"Previous Balance\". For each jurisdiction the "
             "%d largest names are read (merged where they differ only in case or punctuation). Rules remove report labels, "
             "government bodies, banks and printers; `donor_filter.py` then asks a light model (%s, set by `DONOR_FILTER_MODEL`) to say "
             "from the name, the totals and a few row fields whether each remaining name is a person, union, business, trade "
             "association, nonprofit or political committee (kept) or a candidate's own committee, a vendor, a government body "
             "or a label (removed). Kept givers that match a group in `survey_lib.py` (`DONOR_GROUPS`) are merged into it and carry its "
             "priority class (A to D, the rubric of section 9); the rest are 'not looked up'. Totals add the rows read, so each is a "
             "lower bound; a reading of a name is not a fact about the filing, and the list is a large chunk of the major donors, not "
             "a complete top N." % (lib.GIVER_POOL_SIZE, donor_filter.settings()["model"]), ""]
    if not pools:
        return "\n".join(lines + ["Not computed: no giver rows were read."])
    try:
        flt = donor_filter.DonorFilter()
    except donor_filter.DonorFilterError as exc:
        FAILURES.append("donor filter: %s" % exc)
        return "\n".join(lines + ["**Not computed: %s.**" % exc])

    def work(city):
        todo = [e for e in pools[city] if not lib.non_donor_reason(e["name"])]
        try:
            answers = flt.classify(city, todo)
        except donor_filter.DonorFilterError as exc:
            return city, None, str(exc)
        return city, {e["name"]: a for e, a in zip(todo, answers)}, ""

    cities = sorted(pools)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        answered = list(pool.map(work, cities))
    failed = [(c, err) for c, k, err in answered if k is None]
    if failed:
        FAILURES.append("donor filter failed for %d of %d jurisdictions (first: %s)" % (len(failed), len(cities), failed[0][1][:200]))
        lines += ["**The model pass failed for %d of %d jurisdictions, which are left out below: %s.**" % (
            len(failed), len(cities), "; ".join("%s (%s)" % (c, e[:120]) for c, e in failed)), ""]
    donor_kinds = set(donor_filter.DONOR_KINDS)
    ranked, dropped_all = {}, {}
    for city, kinds, _ in answered:
        if kinds is None:
            continue
        kept, dropped = lib.rank_donors(pools[city], kinds, donor_kinds)
        ranked[city] = lib.merge_donors(kept, city, TOP_DONORS)
        dropped_all[city] = dropped
    read = sum(len(pools[c]) for c in ranked)
    by_rule = sum(1 for d in dropped_all.values() for e in d if e["by"] == "rule")
    by_model = collections.Counter(e["kind"] for d in dropped_all.values() for e in d if e["by"] == "model")
    lines += ["Jurisdictions with givers read: %d. Names read: %d. Removed by the rules: %d. Removed by the model: %d (%s). "
              "Model calls: %d, %d input and %d output tokens." % (
                  len(ranked), read, by_rule, sum(by_model.values()),
                  ", ".join("%s %d" % kv for kv in by_model.most_common()) or "none", flt.calls, flt.input_tokens, flt.output_tokens), ""]
    table, counts = [], {}
    for city in sorted(ranked):
        for i, d in enumerate(ranked[city], 1):
            table.append([city if i == 1 else "", i, d["donor"] + (" (as filed: %s)" % "; ".join(n[:40] for n in d["names"][:3]) if len(d["names"]) > 1 or d["names"][0] != d["donor"] else ""),
                          d["kind"], d["rows"], lib.money(d["total"]), d["to"][:50], d["cls"]])
            counts.setdefault(city, collections.Counter())[d["cls"]] += 1
    lines += [lib.md_table(["Jurisdiction", "Rank", "Donor (name as filed where it differs)", "Kind", "Rows", "Total (rows read)", "Largest receiving committee", "Priority class"], table), ""]
    classes = ["A", "B", "C", "D", "not looked up"]
    total_counts = collections.Counter()
    for c in counts.values():
        total_counts.update(c)
    n_all = sum(total_counts.values()) or 1
    lines += ["Priority class of the donors listed above (one count per donor per jurisdiction):", "",
              lib.md_table(["Jurisdiction", "Donors listed"] + classes,
                           [[c, sum(counts[c].values())] + [counts[c].get(k, 0) for k in classes] for c in sorted(counts)] +
                           [["All", n_all] + ["%d (%.0f%%)" % (total_counts.get(k, 0), 100.0 * total_counts.get(k, 0) / n_all) for k in classes]]), "",
              "Removed from each jurisdiction's pool (name, kind, why), largest first:", ""]
    for city in sorted(dropped_all):
        if dropped_all[city]:
            lines.append("- **%s**: %s" % (city, "; ".join("%s (%s, %s)" % (e["name"][:45], e["kind"], lib.money(e["total"])) for e in dropped_all[city][:15])))
    return "\n".join(lines)


def section_type_sample(route, agency_recs, labels, profiles):
    """7e: one page of each profiled city's largest itemized rows with no type filter, tallied by transaction type, with an
    example row of each type, so what a gift and what a payment look like in the rows can be read."""
    lines = ["### 7e. Transaction types in the rows: gifts and payments", "",
             "One page (%d rows) per profiled city, dated %s or later, largest amounts first, with no transaction type in the "
             "request, tallied by the `transactionType` each row carries and read through NetFile's type list (7b). The tally covers "
             "the largest rows only, so its shares are not shares of a city's whole filing." % (PAGE_SIZE, COVERAGE_FROM[:10]), ""]
    if not route or not agency_recs:
        return "\n".join(lines + ["Not run: no search route or no agency list."])
    table, examples = [], []
    for p in profiles:
        number = lib.agency_number(agency_recs, p["aid"])
        if number is None:
            continue
        status, got, _ = read_search(route, number, p["aid"], COVERAGE_FROM, None, lib.SORT_AMOUNT_DESCENDING, None, max_pages=1)
        kept, _check = lib.agency_filter_check(got, number, p["aid"])
        summary = lib.type_summary(kept, labels)
        for tid, d in sorted(summary.items(), key=lambda kv: -kv[1]["total"]):
            table.append([p["city"], tid, d["label"] or "not in the type list", d["kind"], d["rows"], lib.money(d["total"]), d["negative"]])
            example = next((r for r in kept if r.get("transactionType") == tid), {})
            examples.append([p["city"], tid, d["label"], str(example.get("name") or "")[:32], lib.money(example.get("amount")),
                             example.get("amountType", ""), str(example.get("date") or "")[:10], str(example.get("filerName") or "")[:40]])
    if not table:
        return "\n".join(lines + ["No rows of the profiled agencies were read."])
    lines += [lib.md_table(["City", "Type id", "Label", "Read as", "Rows", "Sum of amounts", "Rows with a negative amount"], table), "",
              "An example row of each type (first of that type on the page; name as filed):", "",
              lib.md_table(["City", "Type id", "Label", "Name", "Amount", "Amount type", "Date", "Committee"], examples)]
    return "\n".join(lines)


def section_connect2(spec_lines, year_route, search_route, agency_recs):
    lines = ["### 7b. Connect2: the older public API NetFile documents", ""] + spec_lines
    lines += ["", "The transaction-by-year export's refusal names a new address; a plain GET of it:", ""]
    lines += probe_retired_export_target()
    type_ids, labels, type_note = read_receipt_types()
    lines += ["", "Transaction types: " + type_note, ""]
    if labels:
        lines += [lib.md_table(["Type id", "Label in NetFile's list", "Read as"],
                               [[i, labels[i], lib.type_kind(labels[i])] for i in sorted(labels)]), "",
                  "A gift is a row of type F460A (Schedule A, monetary contributions) or F497P1 (late contributions received). "
                  "Payments made (F460E and its relatives), loans, in-kind gifts, unpaid bills and other increases to cash are not gifts "
                  "and are not added to any total below.", ""]
    lines += ["The transaction search is a POST whose body names its fields. Connect2's service description lists them as agency "
              "(the agency's number), queryString, dateStart, dateEnd, amountLow, amountHigh, transactionType, showSuperceded, "
              "pageSize, currentPageIndex, sourceAddress and sortOrder (0 date ascending, 1 date descending, 2 amount ascending, "
              "3 amount descending); the OpenAPI document lists none of them. A body without `agency` returns the same rows for "
              "every agency. Each request below sends `agency` as the number found by code in the agency list, a date window, "
              "`sortOrder` 3 and `transactionType` set to a gift type (one series per type), and keeps only rows whose agency field "
              "agrees and whose type is a gift.", ""]
    profiles = [p for p in lib.CITY_PROFILES if p["aid"]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda p: profile_connect2(p, search_route, lib.agency_number(agency_recs, p["aid"]), type_ids, labels), profiles))
    lines += [lib.md_table(["City", "NetFile code", "Agency number", "First year with transactions", "Gift rows kept (years %s)" % ", ".join(map(str, TRANSACTION_YEARS)), "Search answers by year", "Agency check by year", "Rows of other types left out", "Note"],
                           [[r["city"], r["aid"], r["number"] if r["number"] is not None else "-", r["first_year"], r["rows"],
                             "; ".join(r["status"]) or "-", "; ".join(r["filter"]) or "-", r["left_out"] or "-", r["note"]] for r in results]), ""]
    for r in results:
        if r["keys"]:
            lines.append("Fields in %s rows: %s." % (r["city"], ", ".join(r["keys"])))
            if r["types"]:
                lines.append("Row types in %s (%s)." % (r["city"], r["types"]))
    type_sample = section_type_sample(search_route, agency_recs, labels, profiles)
    coverage_text, pools = section_coverage(search_route, agency_recs, type_ids)
    for r in results:   # the profiled cities' larger reads (two years, up to 6,000 rows each) replace the one-page pool
        if r["pool"]:
            pools[r["city"]] = r["pool"]
    lines += ["", coverage_text, "", section_donors(pools), "", type_sample, ""]
    lines += ["", "## 8. Sitting officials and the committees whose name carries theirs, from Connect2 rows", "",
              "Matched by the official's surname as a whole word in the committee name; 'first and last name' is the stronger match. "
              "Every match is a committee name to be read, not a confirmed tie (a surname is not a person). Totals add gift rows only "
              "(types F460A and F497P1, section 7b), for the years above, largest amounts first, at most %d rows a year per type, so a "
              "small committee can be missing and a total is a lower bound; payments the committee made are not in them. The committee "
              "kind is a reading of the name: a ballot-measure committee whose name says 'Controlled by' a candidate is tied to that "
              "candidate by control (FPPC rules put a controlling candidate's last name in the name of a ballot-measure committee the "
              "candidate controls), where any other measure committee is tied to an official at most by endorsement. Oakland's own "
              "match from its open-data portal is in section 4." % (MAX_PAGES * PAGE_SIZE), ""]
    table = []
    for r in results:
        for m in r["matches"]:
            table.append([r["city"], m["official"], m["office"], m["committee"], m["how"], m["kind"], m["rows"],
                          lib.money(m["total"]), m["first"], m["last"]])
        matched = {m["official"] for m in r["matches"]}
        for off in next(p for p in profiles if p["city"] == r["city"])["officials"]:
            if r["rows"] and off["name"] not in matched:
                table.append([r["city"], off["name"], off["office"], "no committee name matched in these rows", "", "", "", "", "", ""])
    if table:
        lines.append(lib.md_table(["City", "Official", "Office", "Committee (filer name)", "Match", "Kind (from name)", "Rows", "Total", "First", "Last"], table))
    else:
        lines.append("No itemized rows of the agency were read, so no official was matched.")
    lines += ["", "### Largest itemized givers per city in the rows read (name as filed, top 10, before the filters of 7d)", ""]
    for r in results:
        if r["givers"]:
            lines += ["**%s**" % r["city"], "", lib.md_table(["Name as filed", "Rows", "Total"],
                                                              [[n, st["rows"], lib.money(st["total"])] for n, st in r["givers"]]), ""]
    return "\n".join(lines)


# ---------------------------------------------------------------- 9. donor rubric

def section_donor_rubric(top, dedup_totals=None):
    lines = ["## 9. Oakland's largest givers grouped into donors and put through the priority rubric", "",
             "Rubric: A = the donor's own statement of a priority about a local-government issue at a stable address; "
             "B = own words seen only through someone else's page, or not about local government; C = known only from news "
             "or other third-party pages; D = nothing found. Classes come from search-result excerpts and news pages named in "
             "`survey_lib.py` (`DONOR_GROUPS`); they are leads for a journalist to check, not verdicts.", ""]
    if not top:
        return "\n".join(lines + ["Not computed: no Oakland donor list."])
    entities, classes = lib.tally_donors(top)
    dedup = dedup_totals or {}
    entities_d, classes_d = lib.tally_donors(lib.restate_top(top, dedup)) if dedup else ({}, {})
    total_all = sum(e["total"] for e in entities.values()) or 1.0
    total_d = sum(e["total"] for e in entities_d.values()) or 1.0
    n_all = len(entities)
    rows = []
    for name, e in sorted(entities.items(), key=lambda kv: -kv[1]["total"]):
        group = next((g for g in lib.DONOR_GROUPS if g["entity"] == name), None)
        rows.append([name, e["cls"], e["lines"], lib.money(e["total"]),
                     lib.money(entities_d[name]["total"]) if name in entities_d else "not computed",
                     " ".join(group["bullets"]) if group else "no group defined for this giver",
                     "; ".join(group["sources"]) if group else ""])
    lines += ["The lines are the 25 largest by the sum of every row (section 4). 'One row per transaction' restates each line's "
              "total from section 4b's rows, one per filer id and transaction id.", "",
              lib.md_table(["Donor", "Class", "Lines in the top 25", "Total, every row", "Total, one row per transaction", "Likely priorities (from the sources)", "Sources"], rows), "",
              "Share of the %d donors behind the top 25 lines, and of their dollars:" % n_all, ""]
    lines.append(lib.md_table(["Class", "Donors", "Share of donors", "Dollars, every row", "Share", "Dollars, one row per transaction", "Share"],
                              [[c, v["entities"], "%.0f%%" % (100.0 * v["entities"] / n_all), lib.money(v["total"]),
                                "%.0f%%" % (100.0 * v["total"] / total_all),
                                lib.money(classes_d[c]["total"]) if c in classes_d else "not computed",
                                ("%.0f%%" % (100.0 * classes_d[c]["total"] / total_d)) if c in classes_d else ""]
                               for c, v in sorted(classes.items())]))
    return "\n".join(lines)


def main():
    parts = ["# Bay Area campaign finance survey: live probe results", "",
             "Generated by `python survey.py` on %s UTC. Each section says what answered; a source that did not answer is shown as such." % time.strftime("%Y-%m-%d %H:%M", time.gmtime()), ""]
    # Computed in the order that matters most if the run's time limit is reached, written in section order.
    rows = probe_all()
    probes, ok = section_probes(rows)
    clerk = section_clerk_pages()
    logs = section_logs()
    legistar = section_legistar()
    newer = section_newer_api()
    spec, spec_lines, year_route, search_route = load_connect2_spec()
    agencies, _, agency_recs = section_netfile_agencies(spec)
    connect2 = section_connect2(spec_lines, year_route, search_route, agency_recs)
    guesses = section_southtech_guesses()
    catalogs = section_catalogs()
    oakland, top = section_oakland()
    versions, dedup_totals = section_oakland_versions()
    cross = section_cross(top)
    rubric = section_donor_rubric(top, dedup_totals)
    for text in (probes, clerk, guesses, logs, agencies, catalogs, oakland, versions, cross, legistar, newer, connect2, rubric):
        parts += [text, ""]
    report = "\n".join(parts)
    with open(os.path.join(HERE, "results.md"), "w", encoding="utf-8") as fh:
        fh.write(report + "\n")
    print(report)
    if FAILURES:
        sys.exit("part of the survey could not run: " + "; ".join(FAILURES))
    if not ok:
        sys.exit("no portal answered; nothing here can be trusted")


if __name__ == "__main__":
    main()
