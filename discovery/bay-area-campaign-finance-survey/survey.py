"""Probe where Bay Area counties and cities publish campaign filings, and profile what can be read.

Run once:  python survey.py
Writes results.md (comparable output) and prints it. Every request is a plain GET or a
Socrata query; nothing is posted, no login or browser check is attempted, and a source
that refuses is recorded as refused.

Parts:
  1. each jurisdiction's portal address in registry.py: status, system reached, markers;
     a SouthTech address guessed for every jurisdiction still marked unknown;
     how many NetFile portals say their reports are updated overnight
  2. each NetFile agency's public filing log (the feed NetFile documents for republishing)
  3. open-data catalogs of Bay Area portals: which hold campaign finance datasets
  4. Oakland's open-data Schedule A: columns, years, sitting officials' committees, top donors
  5. whether Oakland's top donors also appear by name in San Francisco's DataSF transactions
"""

import concurrent.futures
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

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


def probe_guess(row):
    url = lib.southtech_guess(row["name"], row["kind"])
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
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(probe_guess, rows))
    hits = [(r, g) for r, g in zip(rows, results) if g["campaigndocs"]]
    lines = ["## 1b. SouthTech CampaignDocs addresses guessed for jurisdictions with no confirmed source", "",
             "Pattern: southtechhosting.com/<Name>City/CampaignDocsWebRetrieval/ (County for counties). A page "
             "counts only when it answers 200 and its text says CampaignDocs eRetrieval; a site that answers for "
             "every name would show as a hit for all of them, so a long list of hits is not evidence.", "",
             "Jurisdictions still marked unknown: %d; guessed addresses answering as CampaignDocs: %d." % (len(rows), len(hits)), ""]
    table = [[r["name"], r["county"], g["url"], g["status"], "yes" if g["campaigndocs"] else "no", g["title"]]
             for r, g in zip(rows, results)]
    lines.append(lib.md_table(["Jurisdiction", "County", "Address tried", "HTTP", "CampaignDocs page", "Page title"], table))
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


def section_logs():
    rows = [r for r in registry.rows() if r["system"] == "netfile" and r["aid"]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        table = list(pool.map(probe_log, rows))
    lines = ["## 2. NetFile public filing logs (last 15 days or 1,000 items, per NetFile's own description)", "",
             "One feed per agency code in the registry. The item count is how many filings, paper-only filings "
             "included, the agency received in the window; the newest item shows what an entry looks like.", "",
             lib.md_table(["Agency", "AID", "Answer", "Newest item title", "Newest item date"], table)]
    return "\n".join(lines)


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
    try:
        years = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{"$select": "date_extract_y(%s) as y, count(*) as n" % date, "$group": "y", "$order": "y desc", "$limit": "8"})
        lines += ["", "Rows by transaction year (latest 8): " + ", ".join("%s: %s" % (y.get("y"), y.get("n")) for y in years)]
    except FetchError as exc:
        lines.append("Rows by year not computed: %s" % exc)

    lines += ["", "### Sitting officials and the committees whose name carries theirs", "",
              "Matched by the official's surname inside the recipient-name column; every match is a committee name "
              "to be read, not a confirmed tie (a surname is not a person)."]
    table = []
    for off in lib.OAKLAND_OFFICIALS:
        where = "upper(%s) like %s" % (rec, lib.soql_quote("%" + off["last"].upper() + "%"))
        try:
            data = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{
                "$select": "%s as committee, count(*) as n, sum(%s) as total, min(%s) as first, max(%s) as last" % (rec, amt, date, date),
                "$where": where, "$group": rec, "$order": "total desc", "$limit": "12"})
        except FetchError:
            try:
                data = soda(OAKLAND, OAKLAND_SCHEDULE_A, **{
                    "$select": "%s as committee, count(*) as n, min(%s) as first, max(%s) as last" % (rec, date, date),
                    "$where": where, "$group": rec, "$limit": "12"})
            except FetchError as exc:
                table.append([off["name"], off["office"], "not computed: %s" % str(exc)[:80], "", "", "", ""])
                continue
        if not data:
            table.append([off["name"], off["office"], "no committee name matched", "", "", "", ""])
        for d in data:
            table.append([off["name"], off["office"], d.get("committee"), d.get("n"), lib.money(d.get("total")),
                          (d.get("first") or "")[:10], (d.get("last") or "")[:10]])
    lines.append(lib.md_table(["Official", "Office", "Committee (recipient name)", "Rows", "Schedule A total", "First", "Last"], table))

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


def main():
    parts = ["# Bay Area campaign finance survey: live probe results", "",
             "Generated by `python survey.py` on %s UTC. Each section says what answered; a source that did not answer is shown as such." % time.strftime("%Y-%m-%d %H:%M", time.gmtime()), ""]
    rows = probe_all()
    text, ok = section_probes(rows)
    parts += [text, ""]
    parts += [section_southtech_guesses(), ""]
    parts += [section_logs(), ""]
    parts += [section_catalogs(), ""]
    text, top = section_oakland()
    parts += [text, ""]
    parts += [section_cross(top), ""]
    report = "\n".join(parts)
    with open(os.path.join(HERE, "results.md"), "w", encoding="utf-8") as fh:
        fh.write(report + "\n")
    print(report)
    if not ok:
        sys.exit("no portal answered; nothing here can be trusted")


if __name__ == "__main__":
    main()
