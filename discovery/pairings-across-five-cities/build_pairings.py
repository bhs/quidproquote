"""Five Bay Area places, one pairing each: money from the place's own filing source, the official's words from a
meeting transcript, the donor's stated priority from its own words or a news report.

`python build_pairings.py` (the results command) reads pairings_config.json, which holds what was read on pages
(the official's credit, the donor's priority, the meeting), and checks and fills it from the live sources:

  money       Oakland: the city's open-data Schedule A and late-contribution datasets. Other places: NetFile
              Connect2's transaction search, filtered to the agency by its number. A gift is counted once (a
              late-contribution row repeating a Schedule A row is dropped), totals are per receiving committee
              and never summed across committees, and outside spending is kept apart.
  words       each transcript is fetched (an OpenPublica meeting's verbatim text from the transcript file its API
              lists, since the page shows only a summary and the opening lines); a quote in the config is looked for
              word for word, and where there is none the passages where the official's cue is followed by the
              subject's words are listed as leads. A transcript far shorter than its recording (`min_chars` in the
              config) is reported as partial and not searched.
  news        each news article named in the config (a report that quotes the official or documents the official's
              action on the donor's subject) is fetched; the quote must be there word for word and the official named
              within a few hundred characters of it, else it is reported as not confirmed (a page that cannot be
              fetched keeps the status "not fetched" and its quote stays as read by the author, never as checked).
  priority    a donor page named in the config is fetched and its sentences on the subject are listed.
  givers      each place's largest givers, sorted into people and organisations by rules and a light model pass
              (survey.section_donors; needs ANTHROPIC_API_KEY), with "Previous Balance" and the like set aside.

Writes results.md (everything, with what did not answer), cards.md (one card per pairing that has money) and
money.json. A part that cannot be read is shown as such, never filled in. Exits nonzero only when no place's
money could be read at all.
"""

import collections
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bay-area-campaign-finance-survey"))
sys.path.insert(0, HERE)

import survey                     # noqa: E402  (the earlier survey's fetchers and the donor pass)
import survey_lib as lib          # noqa: E402
import pairing_lib as pl          # noqa: E402

CONFIG = os.path.join(HERE, "pairings_config.json")
survey.DEADLINE = time.time() + 15 * 60
survey.USER_AGENT = "pairings-across-five-cities (public-records research; low volume)"
if os.environ.get("FETCH_CONTACT_EMAIL"):
    survey.USER_AGENT += "; contact: " + os.environ["FETCH_CONTACT_EMAIL"]

OAKLAND_LATE = "qact-u8hq"        # Oakland open data: late contributions (Form 497)
SOCRATA_PAGE = 5000
SOCRATA_PAGES = 6
SEARCH_PAGES = 4                  # NetFile pages of 1,000 rows per agency, year and gift type
TEXT_LIMIT = 6_000_000


# ---------------------------------------------------------------- money

def oakland_gifts(pairing):
    """(gifts, notes) for one Oakland pairing: Schedule A rows and late-contribution rows of the committees whose name
    carries the official's surname."""
    notes, gifts = [], []
    likes = [p for p in pairing["committee_patterns"]]
    where_names = " OR ".join("upper(filer_naml) like %s" % lib.soql_quote("%" + s.upper() + "%") for s in likes)
    cols = "filer_id,filer_naml,tran_id,report_num,rpt_date,tran_amt1,tran_date,tran_naml,tran_namf"
    got = 0
    try:
        for page in range(SOCRATA_PAGES):
            batch = survey.soda(survey.OAKLAND, survey.OAKLAND_SCHEDULE_A, **{
                "$select": cols, "$where": "(%s) AND tran_date >= '2022-01-01T00:00:00'" % where_names,
                "$order": ":id", "$limit": str(SOCRATA_PAGE), "$offset": str(page * SOCRATA_PAGE)})
            gifts += [pl.socrata_gift(r, "A") for r in batch]
            got += len(batch)
            if len(batch) < SOCRATA_PAGE:
                break
        notes.append("Schedule A (%s): %d rows read for committees whose name carries %s." % (
            survey.OAKLAND_SCHEDULE_A, got, ", ".join(likes)))
    except survey.FetchError as exc:
        notes.append("Schedule A not read: %s" % str(exc)[:160])
    try:
        meta = survey.get_json("https://%s/api/views/%s.json" % (survey.OAKLAND, OAKLAND_LATE))
        names = [c["fieldName"] for c in meta.get("columns", []) if not c["fieldName"].startswith(":")]
        rec = lib.pick_column(names, [r"filer.?naml", r"filer.?nam", r"committee", r"recipient"])
        if not rec:
            notes.append("Late contributions (%s): no committee-name column among %s." % (OAKLAND_LATE, ", ".join(names)[:200]))
        else:
            where = " OR ".join("upper(%s) like %s" % (rec, lib.soql_quote("%" + s.upper() + "%")) for s in likes)
            batch = survey.soda(survey.OAKLAND, OAKLAND_LATE, **{"$where": where, "$limit": str(SOCRATA_PAGE)})
            late = [pl.socrata_gift(r, "L") for r in batch]
            late = [g for g in late if g["amount"] and g["donor"]]
            gifts += late
            notes.append("Late contributions (%s): %d rows with a giver and an amount, for the same committees. They repeat Schedule A rows "
                         "after the filing deadline and are counted once." % (OAKLAND_LATE, len(late)))
    except survey.FetchError as exc:
        notes.append("Late contributions not read: %s" % str(exc)[:160])
    return gifts, notes


def netfile_search(route, number, aid, start, end, type_id, query=None, pages=SEARCH_PAGES):
    """Rows of one agency from Connect2's transaction search, one gift type, largest first; `query` is sent as the
    search's queryString (its effect is not documented, so callers filter rows themselves)."""
    rows = []
    for page in range(pages):
        body = lib.search_body(number, start, end, page, survey.PAGE_SIZE, lib.SORT_AMOUNT_DESCENDING, type_id)
        if query:
            body["queryString"] = query
        status, text = survey.post_json(survey.connect2_url(route), body)
        if status != 200:
            raise survey.FetchError("HTTP %s %s" % (status, " ".join(text.split())[:100]))
        try:
            data = json.loads(text)
        except ValueError:
            raise survey.FetchError("not JSON: " + " ".join(text.split())[:100])
        batch = data.get("results") if isinstance(data, dict) else data
        if not isinstance(batch, list) or not batch:
            break
        rows += batch
        if len(batch) < survey.PAGE_SIZE:
            break
    return rows


def netfile_gifts(place, pairing, ctx, years):
    """(gifts, pool_rows, notes): gift rows of the place's NetFile agency for the committees and donor of the pairing, and
    the agency's largest givers' rows for the donor sort."""
    aid = place["money_source"]["aid"]
    notes, gifts, pool_rows = [], [], []
    number = lib.agency_number(ctx["agency_recs"], aid)
    if not ctx["search_route"]:
        return gifts, pool_rows, ["No transaction-search route in Connect2's OpenAPI document."]
    if number is None:
        return gifts, pool_rows, ["NetFile's agency list has no number for code %s, so the search cannot be filtered to the agency." % aid]
    if not ctx["type_ids"]:
        return gifts, pool_rows, ["NetFile's type list gave no gift types (F460A, F497P1), so rows cannot be told from payments."]
    kept_rows, checks = [], []
    for year in years:
        start, end = survey.date_window(year)
        for tid in ctx["type_ids"]:
            for query in (None, place["pairing"]["donor"].get("query")):
                try:
                    rows = netfile_search(ctx["search_route"], number, aid, start, end, tid, query)
                except survey.FetchError as exc:
                    notes.append("%s type %s%s: %s" % (year, tid, " query %r" % query if query else "", str(exc)[:120]))
                    continue
                ok, check = lib.agency_filter_check(rows, number, aid)
                checks.append(check)
                gifts_only, _ = lib.keep_gifts(ok, ctx["type_ids"])
                kept_rows += gifts_only
                if query is None:
                    pool_rows += gifts_only
    seen, unique = set(), []
    for r in kept_rows:                       # the same row can come back from the plain and the queried search
        key = json.dumps(r, sort_keys=True, default=str)
        if key not in seen:
            seen.add(key)
            unique.append(r)
    gifts = [pl.netfile_gift(r, ctx["labels"]) for r in unique]
    notes.append("%d gift rows kept after the agency check (%d distinct), years %s. Agency check: %s." % (
        len(kept_rows), len(unique), ", ".join(map(str, years)), "; ".join(sorted(set(checks)))[:240] or "no rows"))
    return gifts, pool_rows, notes


def pairing_money(place, gifts, pairing):
    """The money part of one pairing from a place's gift rows (every row of the committees read)."""
    official = pairing["official"]
    patterns = [p.upper() for p in pairing["committee_patterns"]]
    to_official = pl.match_committees(gifts, ["\\b%s\\b" % re.escape(p) if " " not in p else re.escape(p) for p in patterns])
    kept, dropped = pl.dedupe_gifts(to_official)
    donor_gifts, unconfirmed = pl.split_donor_gifts(kept, pairing["donor"]["patterns"], pairing["donor"].get("unconfirmed_patterns", []))
    totals = pl.committee_totals(donor_gifts)
    context = pl.committee_totals(kept)
    lines = []
    for committee, t in sorted(totals.items(), key=lambda kv: -kv[1]["total"]):
        kind = lib.committee_kind(committee)
        lines.append({"committee": committee, "kind": kind, "outside": kind == "outside or independent",
                      "rows": t["rows"], "total": t["total"], "first": t["first"], "last": t["last"],
                      "filed": t["filed"], "names": dict(t["names"]),
                      "committee_total_all_givers": context[committee]["total"], "committee_rows_all_givers": context[committee]["rows"]})
    return {"committees_read": sorted(context), "rows_read": len(to_official), "rows_kept": len(kept),
            "dropped": dict(dropped), "lines": lines, "gifts": donor_gifts, "unconfirmed": unconfirmed,
            "official": official["name"]}


# ---------------------------------------------------------------- words and priorities

def fetch_text(url):
    status, _, body = survey.get(url, retries=1)
    if status != 200:
        raise survey.FetchError("HTTP %s" % status)
    return pl.strip_markup(body[:TEXT_LIMIT])


OPENPUBLICA_API = "https://api.openpublica.com/v1/meetings/"


def fetch_transcript(url):
    """(text, route): the words of a meeting transcript. An OpenPublica meeting page shows only a summary and the first
    lines of the transcript as text, so for those the verbatim transcript is read from the free API's transcript file
    (the meeting record's transcript_url), then from the page's JSON-LD; the page's visible text is the last resort."""
    meeting_id = pl.openpublica_meeting_id(url)
    if meeting_id:
        try:
            meeting = survey.get_json(OPENPUBLICA_API + meeting_id)
            record = meeting.get("data") if isinstance(meeting, dict) else None
            tr_url = (record or {}).get("transcript_url")
            if tr_url:
                text = pl.flatten_transcript_json(survey.get_json(tr_url))
                if text:
                    return text, "OpenPublica transcript file (%s)" % tr_url
        except survey.FetchError as exc:
            note = "OpenPublica API not read: %s" % str(exc)[:100]
        else:
            note = "OpenPublica API gave no transcript file"
        status, _, body = survey.get(url, retries=1)
        if status == 200:
            ld = pl.jsonld_transcript(body)
            if ld:
                return ld, "the page's JSON-LD transcript (%s)" % note
            return pl.strip_markup(body[:TEXT_LIMIT]), "the page's visible text only, which holds the summary and the opening lines (%s)" % note
        raise survey.FetchError("HTTP %s (%s)" % (status, note))
    return fetch_text(url), "the page's text"


def check_speech(pairing):
    sp = pairing["speech"]
    out = {"url": sp.get("transcript_url"), "status": "no transcript route", "found": None, "leads": [], "text_chars": 0,
           "route": "", "partial": False}
    if not sp.get("transcript_url"):
        return out
    try:
        text, out["route"] = fetch_transcript(sp["transcript_url"])
    except survey.FetchError as exc:
        out["status"] = "not fetched: %s" % str(exc)[:120]
        return out
    out["status"] = "fetched"
    out["text_chars"] = len(text)
    if len(text) < sp.get("min_chars", 0):
        # Far too short for the recording: whatever is not found in it says nothing about the meeting.
        out["partial"] = True
        out["status"] = "fetched, but only %d characters for a recording that needs at least %d: partial, nothing searched" % (
            len(text), sp["min_chars"])
        return out
    quote = sp.get("quote")
    if quote:
        span = pl.find_quote(text, quote)
        if span:
            before, q, after = pl.quote_context(text, span)
            out["found"] = {"share": pl.position_in_text(text, span), "before": before[-300:], "after": after[:200],
                            "cues": pl.speaker_cues(before, pairing["official"]["last"])}
        else:
            out["found"] = False
    surname = pairing["official"].get("last") or ""
    surnames = pairing["official"].get("surnames") or ([surname] if surname else [])
    for s in surnames:
        for share, passage, before in pl.candidate_passages(text, s, sp.get("terms") or []):
            out["leads"].append({"surname": s, "share": share, "passage": passage, "before": before})
    if sp.get("lead_quote") and not quote:
        span = pl.find_quote(text, sp["lead_quote"])
        out["lead_quote_found"] = bool(span)
        if span:
            out["lead_quote_share"] = pl.position_in_text(text, span)
    return out


def check_news(pairing):
    """One result per article in the config's `news` list: fetched or not, the quote found word for word or not, and
    whether the official is named beside it. The article's date, outlet and link come from the config (read on the page)."""
    results = []
    for art in pairing.get("news") or []:
        out = {"id": art["id"], "url": art["url"], "status": "not fetched", "found": None, "named": None, "text_chars": 0}
        try:
            text = fetch_text(art["url"])
        except survey.FetchError as exc:
            out["status"] = "not fetched: %s" % str(exc)[:120]
            results.append(out)
            continue
        out["status"] = "fetched"
        out["text_chars"] = len(text)
        span = pl.find_quote(text, art["quote"])
        out["found"] = bool(span)
        if span:
            _, _, after = pl.quote_context(text, span, width=200)
            out["named"] = pl.named_near(text, span, art.get("names") or [art["speaker"].split()[-1]])
            out["share"] = pl.position_in_text(text, span)
            out["after"] = after[:160]
        results.append(out)
    return results


def news_lines(pairing, checks):
    """results.md lines for a pairing's news articles."""
    by_id = {c["id"]: c for c in checks}
    lines = []
    for art in pairing.get("news") or []:
        c = by_id.get(art["id"], {})
        if c.get("found") and c.get("named"):
            verdict = "quote found word for word, %s named beside it (%.0f%% of the way into the page text)" % (c["named"], 100 * c["share"])
        elif c.get("found"):
            verdict = "quote found word for word but the official is NOT named within 700 characters of it: not credited"
        elif c.get("found") is False:
            verdict = "quote NOT found word for word in the live page"
        else:
            verdict = c.get("status", "not checked")
        lines.append("- News (%s, %s, %s; %s; %s): \"%s\" - %s [as read by the author: %s]" % (
            art["outlet"], art["published"], art["url"], art["speaker"], art["kind"], art["quote"], verdict, art["read"]))
    return lines


def check_priority(pairing):
    pr = pairing["donor"]["priority"]
    out = {"page": None, "sentences": []}
    url = pr.get("fetch_url")
    if not url:
        return out
    out["page"] = url
    try:
        text = fetch_text(url)
    except survey.FetchError as exc:
        out["page"] = "%s (not fetched: %s)" % (url, str(exc)[:100])
        return out
    terms = re.compile("|".join(re.escape(t) for t in pr.get("terms") or []), re.I) if pr.get("terms") else None
    for s in re.split(r"(?<=[.!?])\s+", " ".join(text.split())):
        if terms and terms.search(s) and 40 <= len(s) <= 400:
            out["sentences"].append(s)
        if len(out["sentences"]) >= 5:
            break
    return out


# ---------------------------------------------------------------- the large givers of each place

def oakland_pool():
    """The 30 largest givers to Oakland committees since 2022 as pseudo-rows for survey.section_donors (one row per giver)."""
    rows = survey.soda(survey.OAKLAND, survey.OAKLAND_SCHEDULE_A, **{
        "$select": "tran_naml as last, tran_namf as first, count(*) as n, sum(tran_amt1) as total",
        "$where": "tran_date >= '2022-01-01T00:00:00'", "$group": "tran_naml, tran_namf", "$order": "total desc", "$limit": "40"})
    return lib.giver_pool([{"name": lib.donor_display(r.get("last"), r.get("first")), "amount": r.get("total"),
                            "date": "", "filerName": ""} for r in rows])


def pool_from_rows(rows, labels):
    keys = sorted({k for r in rows[:200] for k in r})
    name_key = lib.pick_key(keys, [r"^name$", r"^entityName$", r"entity.?name", r"contributor", r"last.?name"])
    amount_key = lib.pick_key(keys, [r"^amount$", r"amount"])
    date_key = lib.pick_key(keys, [r"^date$", r"tran.?date", r"date"])
    if not (name_key and amount_key):
        return []
    return lib.giver_pool([dict(r, name=r.get(name_key), amount=r.get(amount_key), date=r.get(date_key or "date")) for r in rows])


# ---------------------------------------------------------------- the report

def money_lines(m):
    out = []
    for ln in m["lines"]:
        out.append("- **%s** (%s%s): %s from the donor in %d rows, gifts dated %s to %s; reports filed %s. Givers as filed: %s. "
                   "The committee's whole Schedule A total in the rows read: %s in %d rows." % (
                       ln["committee"], ln["kind"], ", outside spending, kept apart" if ln["outside"] else "",
                       pl.money(ln["total"]), ln["rows"], ln["first"] or "?", ln["last"] or "?",
                       ", ".join(ln["filed"][:6]) or "the source's rows carry no report date",
                       "; ".join(sorted(ln["names"])), pl.money(ln["committee_total_all_givers"]), ln["committee_rows_all_givers"]))
    return out


def gift_table(m):
    rows = [[g["committee"][:60], g["donor"][:50], pl.money(g["amount"]), g["date"], g["filed"] or "-", g["form"],
             g["filing_id"] or g["tran_id"] or "-"] for g in m["gifts"][:60]]
    return lib.md_table(["Receiving committee", "Giver as filed", "Amount", "Gift date", "Report filed", "Form (A = Schedule A, L = late)", "Filing or transaction id"], rows)


def unconfirmed_lines(place, m):
    """Rows whose giver name fits the donor only loosely (for example the international association of a local union):
    listed apart with the fields of the source row that could say which body gave, and never counted in a total."""
    out = []
    for g in m.get("unconfirmed", []):
        out.append("- **Not counted:** %s gave %s to %s on %s (filing or transaction id %s, form %s). The name as filed does not name the donor's "
                   "local, so the run cannot tell which body gave." % (g["donor"], pl.money(g["amount"]), g["committee"], g["date"],
                                                                      g["filing_id"] or g["tran_id"] or "-", g["form"]))
        if place["money_source"]["type"] == "oakland-open-data" and g.get("tran_id"):
            try:
                rows = survey.soda(survey.OAKLAND, survey.OAKLAND_SCHEDULE_A, **{
                    "$where": "tran_id = %s" % lib.soql_quote(g["tran_id"]), "$limit": "5"})
            except survey.FetchError as exc:
                out.append("  - The source row was not read: %s" % str(exc)[:120])
                continue
            keep = re.compile(r"adr|city|state|zip|emp|occ|cmte|filer_id|entity|ctype|tran_id|report", re.I)
            for r in rows:
                if pl.norm(str(r.get("filer_naml") or "")) != pl.norm(g["committee"]):
                    continue
                out.append("  - Fields of the source row (%s): %s" % (survey.OAKLAND_SCHEDULE_A, "; ".join(
                    "%s=%s" % (k, str(v)[:60]) for k, v in sorted(r.items()) if keep.search(k) and v not in (None, ""))))
    return out


def card(place, pairing, m, sp, pr, retrieved, nw=()):
    off, don, speech = pairing["official"], pairing["donor"], pairing["speech"]
    lines = ["### %s: %s and %s" % (place["jurisdiction"], off["name"], don["name"]), "",
             "**Money in (left).** Receiving committees tied to the official by name, one line each, never summed across committees. "
             "Source: %s. Retrieved %s." % (place["money_source"]["name"], retrieved), ""]
    inside = [l for l in m["lines"] if not l["outside"]]
    outside = [l for l in m["lines"] if l["outside"]]
    for title, group in (("Committees of the official", inside), ("Outside spending (kept apart)", outside)):
        if group:
            lines += ["*%s:*" % title] + money_lines({"lines": group}) + [""]
    lines += ["**Donor's priority (left, beneath the money).** %s." % don["name"], ""]
    for st in don["priority"].get("statements", []):
        lines.append("- \"%s\" (%s; %s; %s; retrieved %s)" % (st["words"], st["who"], st["kind"], st["url"], don["priority"].get("retrieved", "")))
    for s in pr.get("sentences", []):
        lines.append("- \"%s\" (%s; the donor's own page; retrieved %s)" % (s, pr["page"], don["priority"].get("retrieved", "")))
    lines += ["", "**Official (centre).** %s, %s." % (off["name"], off["office"]), ""]
    for ev in off.get("in_office_evidence", []):
        lines.append("- In office: %s (%s)" % (ev["what"], ev["url"]))
    lines += ["", "**Words (right).** %s, %s." % (speech.get("meeting") or "meeting not found", speech.get("date") or "date not found"), ""]
    if speech.get("quote") and sp.get("found"):
        lines += ["> %s" % speech["quote"], "",
                  "Transcript: %s. Where: %s; the quote starts %.0f%% of the way into the transcript text. Cues before it: %s." % (
                      speech["transcript_url"], speech.get("where"), 100 * sp["found"]["share"], "; ".join(sp["found"]["cues"]) or "none"), ""]
    elif speech.get("quote"):
        lines += ["The quote was not found word for word in the live transcript, so it is not shown: %s" % sp.get("status"), ""]
    else:
        lines += ["No verified quote yet (%s). Leads for a person to read are in results.md." % sp.get("status"), ""]
    checks = {c["id"]: c for c in nw}
    for art in pairing.get("news") or []:
        c = checks.get(art["id"], {})
        if c.get("found") and c.get("named"):
            lines += ["News (%s): \"%s\" - %s, %s; %s, %s, %s (%s)" % (
                art["kind"], art["quote"], art["speaker"], art["event"], art["outlet"], art["published"], art["url"], art["event_date"]), ""]
    shared = []
    if speech.get("quote"):
        priority_text = " ".join(s["words"] for s in don["priority"].get("statements", [])) + " " + " ".join(pr.get("sentences", []))
        shared = pl.shared_words(speech["quote"], priority_text)
    if not shared:
        confirmed = [a for a in pairing.get("news") or [] if checks.get(a["id"], {}).get("found") and checks[a["id"]].get("named") and a["kind"] == "quote"]
        if confirmed:
            priority_text = " ".join(s["words"] for s in don["priority"].get("statements", [])) + " " + " ".join(pr.get("sentences", []))
            shared = pl.shared_words(confirmed[0]["quote"], priority_text)
    cred = speech.get("speaker_credit")
    lines += ["**Reading, not a finding.** The words and the priority share these literal words: %s. Whether the money bears on the words is not "
              "claimed, and nothing here says it does. Speaker credit doubt: **%s**%s." % (
                  ", ".join(shared) or "none found by the run", (cred or {}).get("doubt", "not assessed"),
                  (" (%s)" % cred["how"]) if cred else ""), "",
              "**Sources.** transcript %s; donor %s; filings: %s." % (speech.get("transcript_url") or "none", "; ".join(
                  s["url"] for s in don["priority"].get("statements", [])) or pr.get("page") or "none",
                  ", ".join(sorted({g["filing_id"] or g["tran_id"] for g in m["gifts"] if g["filing_id"] or g["tran_id"]})[:8]) or "ids in the table of results.md"), ""]
    return lines


def main():
    cfg = json.load(open(CONFIG))
    retrieved = time.strftime("%Y-%m-%d", time.gmtime())
    parts = ["# Five-city pairings: live results", "",
             "Generated by `python build_pairings.py` on %s UTC. A part that did not answer is shown as such; nothing is filled in." % time.strftime("%Y-%m-%d %H:%M", time.gmtime()), ""]
    summary, cards, pools = {}, ["# Pairing cards, one per pairing that has money", "",
                                 "Generated by `python build_pairings.py` on %s UTC. A card is written only when the place's own filing source returned a gift "
                                 "from the donor to a committee tied to the official; the other pairings are listed at the end." % retrieved, ""], {}
    ctx = {"agency_recs": [], "search_route": None, "type_ids": [], "labels": {}}
    spec, spec_lines, _, search_route = survey.load_connect2_spec()
    ctx["search_route"] = search_route
    try:
        _, _, ctx["agency_recs"] = survey.section_netfile_agencies(spec)
    except survey.FetchError as exc:
        parts.append("NetFile's agency list was not read: %s" % exc)
    ctx["type_ids"], ctx["labels"], type_note = survey.read_receipt_types()
    parts += ["## 1. NetFile's search and gift types", ""] + spec_lines + ["", "Transaction types: " + type_note, ""]

    def work(place):
        pairing = place["pairing"]
        notes, pool = [], []
        try:
            if place["money_source"]["type"] == "oakland-open-data":
                gifts, notes = oakland_gifts(pairing)
                pool = oakland_pool()
            else:
                gifts, rows, notes = netfile_gifts(place, pairing, ctx, cfg["years"])
                pool = pool_from_rows(rows, ctx["labels"]) if rows else []
        except survey.FetchError as exc:
            gifts, notes = [], ["money source not read: %s" % str(exc)[:160]]
        return place, gifts, notes, pool

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        worked = list(ex.map(work, cfg["places"]))
    parts += ["## 2. Money by pairing", "",
              "Rows are the receiving committees' gifts from the donor, counted once (a late-contribution row that repeats a Schedule A row, "
              "and one transaction listed in several reports, are dropped). Each committee has its own total; none is summed across "
              "committees. A committee tied to the official by its name only (a surname is not a person) is read by a person.", ""]
    readable = 0
    for place, gifts, notes, pool in worked:
        pairing = place["pairing"]
        m = pairing_money(place, gifts, pairing)
        readable += 1 if gifts else 0
        sp, pr, nw = check_speech(pairing), check_priority(pairing), check_news(pairing)
        if pool:
            pools[place["jurisdiction"]] = pool
        summary[pairing["id"]] = {"money": {k: v for k, v in m.items() if k != "gifts"}, "speech": sp, "priority": pr, "news": nw, "notes": notes}
        parts += ["### %s (%s)" % (place["jurisdiction"], pairing["id"]), "", "Source: %s (%s)." % (place["money_source"]["name"], place["money_source"]["page"]), ""]
        parts += ["- " + n for n in notes] + ["- Gift rows of committees whose name carries the official's name: %d; after counting each gift once: %d. Dropped: %s." % (
            m["rows_read"], m["rows_kept"], ", ".join("%s %d" % kv for kv in m["dropped"].items()) or "none"),
            "- Committees read: %s." % ("; ".join(m["committees_read"][:12]) or "none")]
        if m["lines"]:
            parts += [""] + money_lines(m) + ["", gift_table(m), ""]
            cards += card(place, pairing, m, sp, pr, retrieved, nw)
            if m["unconfirmed"]:
                parts += unconfirmed_lines(place, m) + [""]
        else:
            parts += ["- **No gift from the donor to a committee tied to the official was found in these rows**, so no card is written.", ""]
            if m["unconfirmed"]:
                parts += unconfirmed_lines(place, m) + [""]
            cards.append("- Not shown (no money found): %s, %s and %s." % (place["jurisdiction"], pairing["official"]["name"], pairing["donor"]["name"]))
        parts += ["Words: %s. Transcript text read: %d characters%s." % (sp["status"], sp["text_chars"], (", from " + sp["route"]) if sp["route"] else "")]
        if sp["found"] is False:
            parts.append("- The config's quote was **not** found word for word in the live transcript.")
        elif sp["found"]:
            parts.append("- The quote is in the transcript, %.0f%% of the way in. Words before it: \"%s\" Cues: %s." % (
                100 * sp["found"]["share"], sp["found"]["before"][-220:], "; ".join(sp["found"]["cues"]) or "none"))
        if "lead_quote_found" in sp:
            parts.append("- The news-reported words were %sfound in the transcript%s." % (
                "" if sp["lead_quote_found"] else "not ", (" (%.0f%% of the way in)" % (100 * sp["lead_quote_share"])) if sp["lead_quote_found"] else ""))
        for ld in sp["leads"]:
            parts.append("- Lead (%s, %.0f%% of the way in): \"%s\"" % (ld["surname"], 100 * ld["share"], ld["passage"]))
            parts.append("  - Text just before that cue: \"%s\"" % ld.get("before", ""))
        parts += news_lines(pairing, nw)
        if pr["page"]:
            parts.append("- Donor page %s: %s" % (pr["page"], ("; ".join('"%s"' % s for s in pr["sentences"])) or "no sentence on the subject found"))
        parts.append("")
    parts += ["## 3. Each place's largest givers, sorted into people and organisations", "",
              "Report labels (\"Previous Balance\"), government bodies, printers and the like are removed by rules, and a light model pass "
              "removes payees and candidates' own committees; see the survey's section 7d for the method. Oakland's pool is the 40 largest givers since 2022.", "",
              survey.section_donors(pools), ""]
    parts += ["## 4. Failures", ""] + (["- " + f for f in survey.FAILURES] or ["none"])
    with open(os.path.join(HERE, "results.md"), "w") as fh:
        fh.write("\n".join(parts) + "\n")
    with open(os.path.join(HERE, "cards.md"), "w") as fh:
        fh.write("\n".join(cards) + "\n")
    with open(os.path.join(HERE, "money.json"), "w") as fh:
        json.dump(summary, fh, indent=2, default=str)
    print("\n".join(parts))
    print("\n".join(cards))
    if not readable:
        sys.exit("no place's money could be read; see results.md")


if __name__ == "__main__":
    main()
