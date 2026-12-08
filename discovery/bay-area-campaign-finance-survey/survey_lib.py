"""Pure helpers for the Bay Area campaign finance survey (no network access).

Deterministic and unit-tested; survey.py does the fetching.
"""

import collections
import datetime
import re
import urllib.parse
import unicodedata
import xml.etree.ElementTree as ET

# Oakland's mayor and eight councilmembers, as listed on the City of Oakland's
# "City Council & Leadership" page (oaklandca.gov/Government/City-Council-Leadership):
# Mayor Barbara Lee; Councilmember At Large Rowena Brown; Districts 1 to 7 Zac Unger,
# Charlene Wang, Carroll Fife, Janani Ramachandran, Noel Gallo, Kevin Jenkins, Ken Houston.
OAKLAND_OFFICIALS = [
    {"name": "Barbara Lee", "office": "Mayor", "first": "Barbara", "last": "Lee"},
    {"name": "Rowena Brown", "office": "Councilmember At Large", "first": "Rowena", "last": "Brown"},
    {"name": "Zac Unger", "office": "Council District 1", "first": "Zac", "last": "Unger"},
    {"name": "Charlene Wang", "office": "Council District 2", "first": "Charlene", "last": "Wang"},
    {"name": "Carroll Fife", "office": "Council District 3", "first": "Carroll", "last": "Fife"},
    {"name": "Janani Ramachandran", "office": "Council District 4", "first": "Janani", "last": "Ramachandran"},
    {"name": "Noel Gallo", "office": "Council District 5", "first": "Noel", "last": "Gallo"},
    {"name": "Kevin Jenkins", "office": "Council District 6", "first": "Kevin", "last": "Jenkins"},
    {"name": "Ken Houston", "office": "Council District 7", "first": "Ken", "last": "Houston"},
]

# Cities The Ballot Book's list (a subscription aggregator over NetFile) names that the registry had no filing source for.
BALLOT_BOOK_CITIES = ("Hercules", "Martinez", "Oakley", "Fairfax", "Larkspur", "Calistoga", "Yountville",
                      "Burlingame", "Half Moon Bay", "Millbrae", "Sonoma")

VENDOR_HOSTS = [
    ("netfile.com", "NetFile"),
    ("southtechhosting.com", "SouthTech"),
    ("granicus.com", "Granicus"),
]

MARKERS = [
    ("updated overnight", re.compile(r"updated overnight", re.I)),
    ("export amended / all versions", re.compile(r"Export Amended|Export All", re.I)),
    ("electronic filings only", re.compile(r"electronic filings only", re.I)),
    ("paper filings not included", re.compile(r"paper filings are not included", re.I)),
    ("browser check", re.compile(r"turnstile|valid session is required|captcha", re.I)),
    ("pdf listing", re.compile(r"\.pdf", re.I)),
    ("form 460", re.compile(r"form\s*460|fppc\s*460", re.I)),
    ("campaigndocs", re.compile(r"CampaignDocs\s*eRetrieval", re.I)),
]


def soql_quote(value):
    """Quote a string literal for SoQL."""
    return "'" + str(value).replace("'", "''") + "'"


def netfile_urls(aid):
    """The NetFile addresses worth probing for one agency code."""
    return {
        "legacy_portal": "https://public.netfile.com/pub2/?aid=%s" % aid,
        "portal": "https://netfile.com/public/%s/campaign" % aid,
        "filing_log": "https://netfile.com/connect2/api/public/list/filing/rss/%s/campaign.xml" % aid,
    }


def southtech_guess(name, kind):
    """Address a SouthTech CampaignDocs site would have for a jurisdiction, by the pattern
    seen on known sites (Napa County: NapaCounty, American Canyon: AmericanCanyonCity).
    A guess to probe, not a finding."""
    words = re.sub(r"^(city and county of|county of|city of|town of)\s+", "", name.strip(), flags=re.I)
    words = re.sub(r"[^A-Za-z0-9 ]+", "", words)
    camel = "".join(w[:1].upper() + w[1:] for w in words.split())
    suffix = "County" if kind == "county" else "City"
    return "https://www.southtechhosting.com/%s%s/CampaignDocsWebRetrieval/" % (camel, suffix)


def southtech_guesses(name, kind):
    """SouthTech addresses to try for a jurisdiction: the `City` form (American Canyon: AmericanCanyonCity) and the
    `Town` form (Windsor: WindsorTown) for places that call themselves towns; counties get the `County` form only."""
    base = southtech_guess(name, kind)
    if kind == "county":
        return [base]
    return [base, base.replace("City/CampaignDocs", "Town/CampaignDocs")]


_HREF = re.compile(r"""<a\b[^>]*?\bhref\s*=\s*["']([^"'#][^"']*)["'][^>]*>(.*?)</a>""", re.I | re.S)


def page_links(html, base=""):
    """(absolute address, link text) for every link in an HTML page."""
    out = []
    for href, text in _HREF.findall(html or ""):
        href = href.replace("&amp;", "&").strip()
        if href.lower().startswith(("mailto:", "tel:", "javascript:")):
            continue
        out.append((urllib.parse.urljoin(base, href), re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()))
    return out


def netfile_code_in(url):
    """The NetFile agency code in an address (`?AID=OAK`, `/public/PIN/campaign`, `/static/agency/toy/`), or ''."""
    m = re.search(r"[?&]aid=([A-Za-z0-9]+)", url or "", re.I) or re.search(
        r"netfile\.com/(?:public|static/agency|agency)/(?:landing/)?([A-Za-z0-9]+)(?:/|$|\?)", url or "", re.I)
    code = m.group(1).upper() if m else ""
    return "" if code in ("PUB", "PUB2", "STATIC", "LANDING") else code


def visible_text(html, limit=240):
    """The start of a page's visible text: scripts, styles and tags removed, white space collapsed."""
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", html or "", flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text.replace("&nbsp;", " ")).strip()[:limit]


def read_clerk_page(html, base):
    """What a city's clerk page links to: NetFile agency codes, SouthTech sites, other e-filing portals, and PDFs.

    Returns {"netfile": [codes], "southtech": [addresses], "portals": [addresses], "pdfs": count,
    "amendment_pdfs": count (PDF links whose text or file name says amend), "form460_links": count}."""
    links = page_links(html, base)
    netfile, southtech, portals = [], [], []
    pdfs = amend = form460 = 0
    for url, text in links:
        low = url.lower()
        host = re.sub(r"^https?://", "", low).split("/")[0]
        if host.endswith("netfile.com"):
            code = netfile_code_in(url)
            if code and code not in netfile:
                netfile.append(code)
        elif host.endswith("southtechhosting.com"):
            if url not in southtech:
                southtech.append(url)
        elif re.search(r"efile|e-file|campaigndocs|campaign-?finance-?portal|public-?portal", host + low.split(host, 1)[-1]) and url not in portals:
            portals.append(url)
        is_pdf = ".pdf" in low or "documentcenter/view" in low or "viewfile/item" in low or "/media/campaignstatements/" in low
        if is_pdf:
            pdfs += 1
            if re.search(r"amend", low + " " + text.lower()):
                amend += 1
            if re.search(r"460", low + " " + text):
                form460 += 1
    return {"netfile": netfile, "southtech": southtech, "portals": portals, "pdfs": pdfs,
            "amendment_pdfs": amend, "form460_links": form460}


def clerk_page_verdict(found, status):
    """One phrase on what a clerk page shows, from read_clerk_page output and the HTTP status. A reading of the page."""
    if status != "200":
        return "page not read (HTTP %s)" % status
    if found["netfile"]:
        return "links NetFile (code %s)" % ", ".join(found["netfile"][:3])
    if found["southtech"]:
        return "links a SouthTech site"
    if found["portals"]:
        return "links another portal"
    if found["form460_links"] >= 2 or found["pdfs"] >= 5:
        return "lists Form 460 PDFs on the city site"
    return "no filing links found on this page"


def vendor_of(url):
    host = re.sub(r"^https?://", "", url or "").split("/")[0].lower()
    for part, name in VENDOR_HOSTS:
        if host.endswith(part):
            return name
    return host or "-"


def html_title(text):
    m = re.search(r"<title[^>]*>(.*?)</title>", text or "", re.I | re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def page_markers(text):
    """Names of the markers found in a page's text."""
    return [name for name, rx in MARKERS if rx.search(text or "")]


def parse_filing_log(xml_text):
    """Items of a NetFile filing-log RSS feed as a list of {'title', 'link', 'date'}.

    Raises ValueError when the text is not an RSS document, so an HTML error page
    never reads as an empty feed.
    """
    try:
        root = ET.fromstring(xml_text.strip())
    except ET.ParseError as exc:
        raise ValueError("not XML: %s" % exc)
    if not root.tag.lower().endswith(("rss", "feed")):
        raise ValueError("not an RSS or Atom document: <%s>" % root.tag)
    items = []
    for item in root.iter():
        if not item.tag.lower().endswith(("item", "entry")):
            continue
        fields = {}
        for child in item:
            tag = child.tag.rsplit("}", 1)[-1].lower()
            fields[tag] = (child.text or child.attrib.get("href") or "").strip()
        items.append({
            "title": fields.get("title", ""),
            "link": fields.get("link", ""),
            "date": fields.get("pubdate") or fields.get("updated") or fields.get("published") or "",
        })
    return items


def pick_column(columns, patterns):
    """First column field name matching any pattern (tried in order), or None."""
    for pattern in patterns:
        rx = re.compile(pattern, re.I)
        for col in columns:
            if rx.search(col):
                return col
    return None


def normalize_donor(last, first=""):
    """Key for comparing a donor name across sources: lowercase letters and digits only,
    first token of the first name. Organisations arrive with the whole name in `last`."""
    def clean(text):
        text = (text or "").lower().replace("&", " and ")
        return re.sub(r"[^a-z0-9 ]+", " ", text).split()

    suffixes = {"inc", "llc", "llp", "lp", "ltd", "corp", "corporation", "company", "co", "the"}
    last_words = [w for w in clean(last) if w not in suffixes]
    first_words = clean(first)
    return " ".join(last_words), (first_words[0] if first_words else "")


def count_by(rows, key):
    return collections.Counter(r.get(key) for r in rows)


def md_table(headers, rows):
    def cell(v):
        return str(v if v is not None else "").replace("|", "\\|").replace("\n", " ")

    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def money(value):
    try:
        return "${:,.0f}".format(float(value))
    except (TypeError, ValueError):
        return "-"


# ---------------------------------------------------------------- cities whose officials are profiled
#
# Rosters are read from each city's own council page, agenda or county registrar page (sources in
# officials-and-committees.md) and describe the council sitting on 2026-12-05, before the members
# elected on 3 November 2026 are sworn in. `last` is the word or words matched against committee names;
# `legistar` is the Legistar client name tried for the same city (a guess: the API answers or it does not).
# `aid` is the NetFile agency code, or "" where the city is not on NetFile.

def _o(name, office, first, last):
    return {"name": name, "office": office, "first": first, "last": last}


CITY_PROFILES = [
    {"city": "Oakland", "size": "large", "aid": "COAK", "legistar": "oakland",
     "officials": OAKLAND_OFFICIALS},
    {"city": "San Jose", "size": "large", "aid": "", "legistar": "sanjose",
     "officials": [_o("Matt Mahan", "Mayor", "Matt", "Mahan"),
                   _o("Pam Foley", "Vice Mayor", "Pam", "Foley"),
                   _o("Rosemary Kamei", "Council District 1", "Rosemary", "Kamei"),
                   _o("Pamela Campos", "Council District 2", "Pamela", "Campos"),
                   _o("Anthony Tordillos", "Council District 3", "Anthony", "Tordillos"),
                   _o("David Cohen", "Council District 4", "David", "Cohen"),
                   _o("Peter Ortiz", "Council District 5", "Peter", "Ortiz")]},
    {"city": "Berkeley", "size": "medium", "aid": "BRK", "legistar": "berkeley",
     "officials": [_o("Adena Ishii", "Mayor", "Adena", "Ishii"),
                   _o("Rashi Kesarwani", "Council District 1", "Rashi", "Kesarwani"),
                   _o("Terry Taplin", "Council District 2", "Terry", "Taplin"),
                   _o("Ben Bartlett", "Council District 3", "Ben", "Bartlett"),
                   _o("Igor Tregub", "Council District 4", "Igor", "Tregub"),
                   _o("Shoshana O'Keefe", "Council District 5", "Shoshana", "O'Keefe"),
                   _o("Brent Blackaby", "Council District 6", "Brent", "Blackaby"),
                   _o("Cecilia Lunaparra", "Council District 7", "Cecilia", "Lunaparra"),
                   _o("Mark Humbert", "Council District 8", "Mark", "Humbert")]},
    {"city": "Hayward", "size": "medium", "aid": "HWD", "legistar": "hayward",
     "officials": [_o("Mark Salinas", "Mayor", "Mark", "Salinas"),
                   _o("Julie Roche", "Councilmember", "Julie", "Roche"),
                   _o("George Syrop", "Councilmember", "George", "Syrop"),
                   _o("Ray Bonilla Jr.", "Councilmember", "Ray", "Bonilla"),
                   _o("Angela Andrews", "Councilmember", "Angela", "Andrews"),
                   _o("Francisco Zermeno", "Councilmember", "Francisco", "Zermeno"),
                   _o("Dan Goldstein", "Councilmember", "Dan", "Goldstein")]},
    {"city": "Redwood City", "size": "medium", "aid": "RWC", "legistar": "redwoodcity",
     "officials": [_o("Elmer Martinez Saballos", "Mayor, District 4", "Elmer", "Saballos"),
                   _o("Kaia Eakin", "Vice Mayor, District 5", "Kaia", "Eakin"),
                   _o("Jeff Gee", "Council District 1", "Jeff", "Gee"),
                   _o("Chris Sturken", "Council District 2", "Chris", "Sturken"),
                   _o("Isabella Chu", "Council District 3", "Isabella", "Chu"),
                   _o("Diane Howard", "Council District 6", "Diane", "Howard"),
                   _o("Marcella Padilla", "Council District 7", "Marcella", "Padilla")]},
    {"city": "Albany", "size": "small", "aid": "ALB", "legistar": "albany",
     "officials": [_o("Peggy McQuaid", "Mayor", "Peggy", "McQuaid"),
                   _o("Jennifer Hansen-Romero", "Vice Mayor", "Jennifer", "Hansen-Romero"),
                   _o("Preston Jordan", "Councilmember", "Preston", "Jordan"),
                   _o("Robin D. Lopez", "Councilmember", "Robin", "Lopez"),
                   _o("John Anthony Miki", "Councilmember", "John", "Miki")]},
    {"city": "Piedmont", "size": "small", "aid": "PMT", "legistar": "piedmont",
     "officials": [_o("Betsy Smegal Andersen", "Mayor", "Betsy", "Andersen"),
                   _o("Conna McCarthy", "Vice Mayor", "Conna", "McCarthy"),
                   _o("Jennifer Long", "Councilmember", "Jennifer", "Long"),
                   _o("Lorrel Plimier", "Councilmember", "Lorrel", "Plimier"),
                   _o("Tom Ramsey", "Councilmember", "Tom", "Ramsey")]},
    {"city": "Sausalito", "size": "small", "aid": "SAU", "legistar": "sausalito",
     "officials": [_o("Steven Woodside", "Mayor", "Steven", "Woodside"),
                   _o("Melissa Blaustein", "Vice Mayor", "Melissa", "Blaustein"),
                   _o("Joan Cox", "Councilmember", "Joan", "Cox"),
                   _o("Jill Hoffman", "Councilmember", "Jill", "Hoffman"),
                   _o("Ian Sobieski", "Councilmember", "Ian", "Sobieski")]},
]


def norm_name(text):
    """Upper-case ASCII words: accents and apostrophes dropped, every other mark a space."""
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii").upper()
    t = t.replace("'", "")
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", t).split())


def committee_match(filer_name, official):
    """How a committee name carries an official's name: 'first and last name', 'surname only', or None.

    A surname is not a person: every match is a name to be read, not a confirmed tie."""
    hay = " %s " % norm_name(filer_name)
    if " %s " % norm_name(official["last"]) not in hay:
        return None
    return "first and last name" if " %s " % norm_name(official["first"]) in hay else "surname only"


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def committee_kind(filer_name):
    """A reading of the committee's name, never a filing fact: officeholder, ballot measure, independent
    (names a candidate it supports or opposes), or campaign."""
    n = norm_name(filer_name)
    if "OFFICEHOLDER" in n:
        return "officeholder"
    if re.search(r"\b(MEASURE|PROPOSITION|PROP)\b", n):
        # FPPC rules put a controlling candidate's last name in the name of a ballot-measure committee the candidate
        # controls ("... Controlled by Smith"); such a committee is tied to that official by control, not endorsement.
        if re.search(r"\bCONTROLLED BY\b", n):
            return "ballot measure controlled by a named candidate"
        return "ballot measure"
    if re.search(r"\b(SPONSORED BY|SUPPORTING|OPPOSING|OPPOSE|SUPPORT|COALITION|COMMITTEE TO)\b", n):
        return "outside or independent"
    return "campaign"


def summarise_by_filer(rows, name_key, amount_key, date_key):
    """Per committee name: rows, amount sum, first and last date, from a list of transaction dicts."""
    out = {}
    for row in rows:
        name = str(row.get(name_key) or "").strip()
        if not name:
            continue
        d = out.setdefault(name, {"rows": 0, "total": 0.0, "first": "", "last": ""})
        d["rows"] += 1
        d["total"] += _to_float(row.get(amount_key))
        date = str(row.get(date_key) or "")[:10]
        if date:
            d["first"] = min(d["first"], date) if d["first"] else date
            d["last"] = max(d["last"], date)
    return out


def match_officials(officials, by_filer):
    """For each official, the committees (from summarise_by_filer) whose name carries theirs."""
    table = []
    for off in officials:
        for name, st in sorted(by_filer.items(), key=lambda kv: -kv[1]["total"]):
            how = committee_match(name, off)
            if how:
                table.append({"official": off["name"], "office": off["office"], "committee": name,
                              "how": how, "kind": committee_kind(name), **st})
    return table


def pick_key(keys, patterns):
    """First key of a JSON row matching any pattern (tried in order), or None."""
    return pick_column(list(keys), patterns)


def connect2_year_route(spec):
    """The OpenAPI path of NetFile Connect2's transaction export by year, from its OpenAPI document, or None."""
    paths = (spec or {}).get("paths", {}) if isinstance(spec, dict) else {}
    for path in sorted(paths):
        low = path.lower()
        if "export/cal201/transaction" in low and "year" in low and "firstyear" not in low:
            return path
    return None


def route_containing(spec, *fragments, exclude=()):
    """First OpenAPI path (sorted) whose lower-cased text holds every fragment and none of exclude, or None."""
    paths = (spec or {}).get("paths", {}) if isinstance(spec, dict) else {}
    for path in sorted(paths):
        low = path.lower()
        if all(f in low for f in fragments) and not any(x in low for x in exclude):
            return path
    return None


def agency_routes(spec):
    """OpenAPI paths that look like a list of agencies."""
    paths = (spec or {}).get("paths", {}) if isinstance(spec, dict) else {}
    return [p for p in sorted(paths) if "agenc" in p.lower() and "{" not in p]


def _body_properties(spec, path):
    """Property name -> JSON type of the POST body the OpenAPI document describes for path; {} when it says none."""
    paths = (spec or {}).get("paths", {}) if isinstance(spec, dict) else {}
    op = (paths.get(path) or {}).get("post") or {}
    schema = ((((op.get("requestBody") or {}).get("content") or {}).get("application/json") or {}).get("schema")) or {}
    ref = schema.get("$ref")
    if ref:
        node = spec
        for part in ref.lstrip("#/").split("/"):
            node = node.get(part, {}) if isinstance(node, dict) else {}
        schema = node if isinstance(node, dict) else {}
    props = schema.get("properties") or {}
    return {k: (v or {}).get("type", "") for k, v in props.items()}


def request_body(spec, path, values):
    """The POST body for path: the properties the OpenAPI document lists for it that values (keyed by lower-case
    name) can fill, with integer properties given integers. When the document lists none, values under their
    camel-case names (aid, year, currentPageIndex, pageSize, showSuperceded)."""
    props = _body_properties(spec, path)
    if not props:
        names = {"aid": "aid", "year": "year", "currentpageindex": "currentPageIndex", "pagesize": "pageSize",
                 "showsuperceded": "showSuperceded"}
        return {names[k]: v for k, v in values.items() if k in names}
    body = {}
    for name, kind in props.items():
        key = name.lower()
        if key not in values:
            continue
        value = values[key]
        if kind == "integer":
            try:
                value = int(value)
            except (TypeError, ValueError):
                continue
        body[name] = value
    return body


# Fields of the transaction search's request (Connect2's "Query" class, from NetFile's service description):
# agency is the agency's number (an integer from the agency list), not its code; dates bound the transaction date;
# sortOrder is 0 date ascending, 1 date descending, 2 amount ascending, 3 amount descending.
SORT_DATE_DESCENDING = 1
SORT_AMOUNT_DESCENDING = 3


def search_body(agency, date_start=None, date_end=None, page=0, page_size=1000, sort_order=None,
                transaction_type=None, show_superceded=False):
    """The POST body of Connect2's transaction search, filtered to one agency by its number."""
    body = {"agency": int(agency), "showSuperceded": bool(show_superceded), "pageSize": int(page_size),
            "currentPageIndex": int(page)}
    if date_start:
        body["dateStart"] = date_start
    if date_end:
        body["dateEnd"] = date_end
    if sort_order is not None:
        body["sortOrder"] = int(sort_order)
    if transaction_type is not None:
        body["transactionType"] = int(transaction_type)
    return body


def agency_number(records, aid):
    """The agency's number (int) from agency_records output, found by its code; None when the list has no such code."""
    for _name, code, number in records or []:
        if code and code.upper() == (aid or "").upper():
            try:
                return int(float(number))
            except (TypeError, ValueError):
                return None
    return None


def agency_filter_check(rows, number, aid):
    """Did the search keep to one agency? (rows to use, note). Rows carry an agency field. Rows whose agency field
    is the number or the code are kept; when none match and the rows name one agency only, the field's format is
    unknown but the search was filtered, so all are kept; when none match and several agencies appear, the filter
    was ignored and no row is used."""
    if not rows:
        return [], "no rows"
    values = collections.Counter(str(r.get("agency")) for r in rows if isinstance(r, dict))
    wanted = {str(number), (aid or "").upper()}
    kept = [r for r in rows if isinstance(r, dict) and str(r.get("agency")).upper() in wanted]
    shown = ", ".join("%s: %d" % kv for kv in values.most_common(3))
    if kept:
        return kept, "%d of %d rows carry the agency; agency values %s" % (len(kept), len(rows), shown)
    if len(values) == 1:
        return list(rows), "all rows name one agency (%s), not the number or code asked for" % shown
    return [], "filter ignored: %d agency values (%s)" % (len(values), shown)


def _type_pairs(data):
    """(id, text) pairs from a transaction-types answer: a list of objects, an object holding one, or an id-to-name
    object. The text joins every descriptive field of an object (Connect2's list carries `abbreviation`, for example
    "F460A"), so a type can be read from its abbreviation or from a longer name."""
    if isinstance(data, dict):
        for key in ("results", "items", "data", "list", "types", "transactionTypes"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
    pairs = []
    if isinstance(data, dict):
        pairs = [(k, v) for k, v in data.items() if isinstance(v, str)]
    for rec in data if isinstance(data, list) else []:
        if not isinstance(rec, dict):
            continue
        keys = list(rec)
        idk = pick_key(keys, [r"^id$", r"^value$", r"^code$", r"id$"])
        textk = [k for k in keys if k != idk and isinstance(rec[k], str)]
        if idk is not None and textk:
            pairs.append((rec[idk], " ".join(rec[k] for k in textk)))
    out = []
    for ident, text in pairs:
        try:
            out.append((int(float(ident)), str(text).strip()))
        except (TypeError, ValueError):
            continue
    return out


def transaction_type_labels(data):
    """{type id: label as the list gives it} from the transaction-types answer."""
    return dict(_type_pairs(data))


# What a transaction row is, from the type's label. The public portal names the types "F460A (Monetary contributions)",
# "F460C (Nonmonetary contributions)", "F460E (Payments made)", "F497P1 (Late contributions received)" and so on.
GIFT = "gift received"
IN_KIND = "in-kind gift"
PAYMENT = "payment made"
LOAN = "loan"
OTHER = "other"
TYPE_KINDS = [
    (IN_KIND, re.compile(r"non.?monetary|in.?kind|\bF?460C\b", re.I)),
    (LOAN, re.compile(r"loan|\bF?460(B1|B2|H)\b", re.I)),
    (GIFT, re.compile(r"\bF?460A\b|\bF?497P1\b|late contributions? received|monetary contributions?(?! (refund|made))", re.I)),
    (PAYMENT, re.compile(r"payments? made|payment made by agent|expenditure|\bF?460(D|E|G)\b|\bF?(461P5|465P3|450P5)\b|contributions made|refund", re.I)),
]


def type_kind(label):
    """gift received, in-kind gift, payment made, loan or other, from a type's label. A reading of the label."""
    for kind, rx in TYPE_KINDS:
        if rx.search(label or ""):
            return kind
    return OTHER


def receipt_type_ids(data):
    """Ids of the transaction types that are monetary gifts received (Schedule A and late contributions received),
    from the transaction-types list. In-kind gifts, loans, refunds and payments are left out."""
    return [ident for ident, text in _type_pairs(data) if type_kind(text) == GIFT]


def type_summary(rows, labels, amount_key="amount", type_key="transactionType"):
    """Per transaction type found in rows: {type id: {"label", "kind", "rows", "total", "negative"}}, so the values a
    search returns can be read as gifts or payments. `negative` counts rows with a negative amount."""
    out = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        tid = r.get(type_key)
        d = out.setdefault(tid, {"label": labels.get(tid, labels.get(_as_int(tid), "")), "rows": 0, "total": 0.0, "negative": 0})
        d["kind"] = type_kind(d["label"]) if d["label"] else "unlabelled"
        amount = _to_float(r.get(amount_key))
        d["rows"] += 1
        d["total"] += amount
        d["negative"] += 1 if amount < 0 else 0
    return out


def _as_int(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def keep_gifts(rows, gift_ids, type_key="transactionType"):
    """(gift rows, rows left out): rows whose type id is one of gift_ids. With no ids, every row is kept (the types
    were not read, and the caller says so)."""
    if not gift_ids:
        return list(rows), []
    wanted = {int(i) for i in gift_ids}
    kept = [r for r in rows if _as_int(r.get(type_key)) in wanted]
    return kept, [r for r in rows if _as_int(r.get(type_key)) not in wanted]


def agency_records(data):
    """(name, code, number) per agency from an agency-list answer: a list of objects, or an object holding one
    (under agencies, results, items, data or list)."""
    if isinstance(data, dict):
        for key in ("agencies", "results", "items", "data", "list"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
    out = []
    for rec in data if isinstance(data, list) else []:
        if not isinstance(rec, dict):
            continue
        keys = list(rec)
        name = pick_key(keys, [r"^agencyname$", r"^name$", r"name"])
        code = pick_key(keys, [r"^shortcut$", r"^aid$", r"^code$", r"^abbr", r"shortcut", r"aid$"])
        number = pick_key(keys, [r"^id$", r"^agencyid$", r"^number$", r"id$"])
        if name and rec.get(name):
            out.append((str(rec[name]).strip(), str(rec.get(code) or "").strip(), str(rec.get(number) or "").strip()))
    return out


def _agency_core(name):
    n = norm_name(name).lower()
    n = re.sub(r"\b(city and county of|city of|town of|county of|the)\b", " ", n)
    n = re.sub(r"\b(electronic filing system|public portal|clerk department|city|town)\b", " ", n)
    return " ".join(n.split())


def match_agency(name, kind, records):
    """Agency records whose name is the jurisdiction's own: 'City of X', 'Town of X' or 'X' for a city,
    'County of X' or 'X County' for a county. Exact on the name once those words are dropped."""
    want = _agency_core(name)
    out = []
    for rec in records:
        low = rec[0].lower()
        if _agency_core(rec[0]) != want:
            continue
        if kind == "county" and "count" not in low:
            continue
        if kind == "city" and re.search(r"\bcounty\b", low):
            continue
        out.append(rec)
    return out


def fill_route(path, aid, year):
    out = re.sub(r"\{aid\}", aid, path, flags=re.I)
    return re.sub(r"\{year\}", str(year), out, flags=re.I)


# ---------------------------------------------------------------- amended rows

def _version(row):
    try:
        return int(float(row.get("report_num")))
    except (TypeError, ValueError):
        return 0


def transaction_key(row):
    return (str(row.get("filer_id") or ""), str(row.get("tran_id") or ""))


def latest_per_transaction(rows):
    """One row per (filer id, transaction id): the one from the highest report version, and among equals the
    latest report date. Rows with no transaction id are all kept."""
    best, loose = {}, []
    for row in rows:
        key = transaction_key(row)
        if not key[1]:
            loose.append(row)
            continue
        rank = (_version(row), str(row.get("rpt_date") or ""))
        if key not in best or rank > best[key][0]:
            best[key] = (rank, row)
    return [r for _, r in best.values()] + loose


def version_report(rows):
    """What the rows say about amended transactions. A group is the rows sharing a filer id and transaction id.
    amended_beside: groups holding more than one report version (an amendment sits beside the original);
    repeated_same_version: groups holding several rows of one version (the same transaction listed in several
    reports, filed on different dates); amended_rows_with_original: rows of version 1 or higher whose group also
    holds version 0; amount_changed: groups whose amount differs between versions; repeated_differing: repeated
    groups whose rows differ in amount or transaction date (a transaction id reused for different transactions)."""
    groups = collections.defaultdict(list)
    for row in rows:
        groups[transaction_key(row)].append(row)
    out = {"rows": len(rows), "groups": len(groups), "groups_with_several_rows": 0, "amended_beside": 0,
           "repeated_same_version": 0, "amended_rows": 0, "amended_rows_with_original": 0,
           "amended_rows_without_original": 0, "amount_changed": 0, "repeated_differing": 0,
           "all_rows_total": 0.0, "latest_total": 0.0}
    for key, grp in groups.items():
        out["all_rows_total"] += sum(_to_float(r.get("tran_amt1")) for r in grp)
        if len(grp) > 1:
            out["groups_with_several_rows"] += 1
            versions = {_version(r) for r in grp}
            if len(versions) > 1:
                out["amended_beside"] += 1
                by_version = {}
                for r in grp:
                    by_version.setdefault(_version(r), set()).add(_to_float(r.get("tran_amt1")))
                if len({tuple(sorted(a)) for a in by_version.values()}) > 1:
                    out["amount_changed"] += 1
            else:
                out["repeated_same_version"] += 1
                if len({(_to_float(r.get("tran_amt1")), str(r.get("tran_date") or "")[:10]) for r in grp}) > 1:
                    out["repeated_differing"] += 1
        for r in grp:
            if _version(r) >= 1:
                out["amended_rows"] += 1
                if any(_version(o) == 0 for o in grp):
                    out["amended_rows_with_original"] += 1
                else:
                    out["amended_rows_without_original"] += 1
    out["latest_total"] = sum(_to_float(r.get("tran_amt1")) for r in latest_per_transaction(rows))
    return out


def giver_totals(rows, since):
    """Total received per giver (upper-cased last name, first name as filed), one row per (filer id, transaction id)
    as latest_per_transaction chooses, for transactions dated on or after `since` (an ISO date string)."""
    out = {}
    for row in latest_per_transaction(rows):
        if str(row.get("tran_date") or "")[:10] < since:
            continue
        key = (str(row.get("tran_naml") or "").strip().upper(), str(row.get("tran_namf") or "").strip().upper())
        out[key] = out.get(key, 0.0) + _to_float(row.get("tran_amt1"))
    return out


def restate_top(top, totals):
    """The ranked giver lines `top` (dicts with last, first, total) with each total replaced by the giver's total in
    `totals` (from giver_totals); a giver not in it gets 0."""
    out = []
    for t in top:
        key = (str(t.get("last") or "").strip().upper(), str(t.get("first") or "").strip().upper())
        out.append({**t, "total": totals.get(key, 0.0)})
    return out


def amended_examples(rows, limit=3):
    """Up to limit groups (filer id, transaction id) that hold more than one report version, most versions first:
    [(key, [(report_num, report date, amount), ...])]."""
    groups = collections.defaultdict(list)
    for row in rows:
        groups[transaction_key(row)].append(row)
    multi = [(k, g) for k, g in groups.items() if len({_version(r) for r in g}) > 1]
    multi.sort(key=lambda kg: (-len({_version(r) for r in kg[1]}), kg[0]))
    return [(k, sorted((_version(r), str(r.get("rpt_date") or "")[:10], _to_float(r.get("tran_amt1"))) for r in g))
            for k, g in multi[:limit]]


# ---------------------------------------------------------------- Legistar rosters

def council_body(bodies):
    """The body that is the city council itself (not a committee of it) from a Legistar Bodies list."""
    best = None
    for b in bodies or []:
        name = (b.get("BodyName") or "").strip()
        low = name.lower()
        if "council" not in low or re.search(r"committee|closed|successor|agency|authority|commission|board", low):
            continue
        if best is None or len(name) < len(best.get("BodyName", "")):
            best = b
    return best


def current_members(records, today=None):
    """Office records (Legistar OfficeRecords) still in force on `today` (a date or ISO string): name, title, end."""
    today = today or datetime.date.today().isoformat()
    today = today.isoformat() if hasattr(today, "isoformat") else str(today)
    out = []
    for r in records or []:
        end = (r.get("OfficeRecordEndDate") or "")[:10]
        if end and end < today:
            continue
        out.append({"name": r.get("OfficeRecordFullName") or "", "title": r.get("OfficeRecordTitle") or "",
                    "start": (r.get("OfficeRecordStartDate") or "")[:10], "end": end})
    return sorted(out, key=lambda m: m["name"])


# ---------------------------------------------------------------- donor groups and the priority rubric
#
# Rubric (from ../donor-priorities-survey): A = the donor's own statement of a priority about a local-government
# issue, at a stable URL; B = the donor's own words seen only through someone else's page, or not about local
# government; C = known only from news or other third-party material; D = nothing found.
# Evidence is what was read in search-result excerpts; a class here is a lead for a journalist to check.

DONOR_GROUPS = [
    {"entity": "Service Employees International Union Local 1021", "patterns": [r"SERVICE EMPLOYEES|SEIU"], "cls": "A",
     "bullets": ["Public-sector and healthcare workers' union; publishes endorsement lists for city council and county measures.",
                 "Endorsed San Jose council candidates and a county transit measure for November 2026."],
     "sources": ["https://www.seiu1021.org/post/election-endorsements-nov-3-2026"]},
    {"entity": "IFPTE Local 21", "patterns": [r"PROFESSIONAL AND TECHNICAL ENGINEERS|IFPTE"], "cls": "A",
     "bullets": ["City-employee union; its endorsement criteria name respect for public service and maintaining or expanding public services and infrastructure.",
                 "Press releases back the city budget that protects services and endorsed Oakland candidates and measures."],
     "sources": ["https://ifpte21.org/endorsement-process/",
                 "https://ifpte21.org/2023/06/22/press-release-oakland-city-workers-applaud-adoption-of-budget-that-protects-public-services"]},
    {"entity": "National Association of Realtors and California Association of Realtors", "patterns": [r"REALTORS"], "cls": "A",
     "bullets": ["Opposes local property-tax increases; a Realtors campaign-program page describes an Oakland local association's opposition to a property-tax increase.",
                 "Led opposition to Oakland's 2026 parcel tax (Measure E), per the San Francisco Chronicle."],
     "sources": ["https://realtorparty.realtor/success-story/bar-issues0826",
                 "https://www.sfchronicle.com/eastbay/article/oakland-cut-services-parcel-tax-22261107.php"]},
    {"entity": "Oakland firefighters (IAFF Local 55)", "patterns": [r"FIREFIGHTER"], "cls": "B", "cities": ["Oakland"],
     "bullets": ["Funds and backs public-safety taxes (Measure E, 2026); a Local 55 board member is quoted 'Yes on Measure E' to keep fire stations open.",
                 "Supported a council candidate through a sponsored committee in 2024."],
     "sources": ["https://ifpte21.org/2026/04/13/press-release-oakland-mayor-labor-unions-and-community-members-unite-to-launch-citywide-campaign-to-safeguard-services-and-keep-fire-stations-open/",
                 "https://www.kqed.org/news/12086350/oaklands-measure-e-tax-in-trouble-threatening-a-push-to-boost-ailing-city-services"]},
    {"entity": "Northern California Carpenters Regional Council", "patterns": [r"CARPENTERS"], "cls": "B",
     "bullets": ["Construction-trades union that backs housing production; its executive secretary is quoted saying the union will produce housing at all income levels."],
     "sources": ["https://calmatters.org/housing/2023/04/california-housing-law-union-dispute-2/"]},
    {"entity": "Alameda Labor Council, AFL-CIO", "patterns": [r"ALAMEDA LABOR"], "cls": "B",
     "bullets": ["Federation of unions; a voter-guide listing describes it as working to improve working families' lives and shows its 2026 county measure endorsements."],
     "sources": ["https://bluevoterguide.org/endorser-org/Alameda_Labor_Council_AFL-CIO/CA/1349",
                 "https://www.californiachoices.org/alameda-ballot-endorsements-november-2026"]},
    {"entity": "Philip Dreyfuss (and his committee Foundational Oakland Unites)", "patterns": [r"DREYFUSS|FOUNDATIONAL"], "cls": "C",
     "bullets": ["Hedge-fund partner who paid for the 2024 recall campaigns against Oakland's mayor and the county district attorney.",
                 "Gave about half of Revitalize East Bay's money in 2024; Oaklandside reports the committee later turned to downtown and council races."],
     "sources": ["https://oaklandside.org/2024/11/01/mayor-sheng-thao-recall-oakland-election-2024-dreyfuss-hedge-fund/",
                 "https://www.kron4.com/news/bay-area/who-is-funding-the-oakland-mayor-recall-campaign/"]},
    {"entity": "Revitalize East Bay Committee", "patterns": [r"REVITALIZE"], "cls": "C",
     "bullets": ["Committee started by a downtown Oakland real-estate investor; its filing names it the Oakland chapter of the Abundance Network.",
                 "Funded mostly by a few wealthy individuals and companies; supported an Uptown project and mayoral and council candidates, per Oaklandside."],
     "sources": ["https://oaklandside.org/2025/04/14/oakland-real-estate-investors-pour-money-into-uptown-project/",
                 "https://oaklandside.org/wp-content/uploads/2026/02/Revitalize-East-Bay-Committee-the-Oakland-Chapter-of-the-Abundance-Network_fppc460_201_02-02-2026-2.pdf"]},
    {"entity": "Conservation Society of California (Oakland Zoo)", "patterns": [r"CONSERVATION SOCIETY"], "cls": "C",
     "bullets": ["Nonprofit that runs the Oakland Zoo; put the 2022 zoo parcel tax (Measure Y) on the ballot and funded its campaign."],
     "sources": ["https://oaklandside.org/2022/10/21/election-2022-oakland-measure-y-zoo-parcel-tax/"]},
    {"entity": "Jonathan Brooks", "patterns": [r"JONATHAN BROOKS"], "cls": "C",
     "bullets": ["Southern California financier tied to the proposed Oakland coal terminal; gave $550,000 to an independent committee backing a 2022 mayoral candidate."],
     "sources": ["https://oaklandside.org/2022/10/26/oakland-election-big-spending-pacs-unions-coal-mayor-council-2022/",
                 "https://therealdeal.com/san-francisco/2022/10/31/oakland-mayoral-candidate-raises-550k-in-coal-cash/"]},
    {"entity": "Oakland Education Association", "patterns": [r"OAKLAND EDUCATION"], "cls": "C", "cities": ["Oakland"],
     "bullets": ["Teachers' union political committee; endorses slates for the school board and backed candidates who favour protecting classroom investment and teacher pay."],
     "sources": ["https://oaklandside.org/2026/10/27/oakland-school-board-election-2026-endorsements-campaign-spending/",
                 "https://oaklandside.org/2026/11/03/ousd-oakland-school-board-election-results-live-updates/"]},
    {"entity": "Kaiser Permanente", "patterns": [r"KAISER"], "cls": "C",
     "bullets": ["Health system headquartered in Oakland; gave $100,000 to a 2024 Oakland committee, per Oaklandside; no stated Oakland priority read."],
     "sources": ["https://oaklandside.org/2024/08/06/political-committees-are-raising-big-money-to-influence-oakland-voters/"]},
    {"entity": "Blue Shield of California", "patterns": [r"BLUE SHIELD"], "cls": "C",
     "bullets": ["Health insurer; gave $100,000 to a 2024 Oakland committee, per Oaklandside; no stated Oakland priority read."],
     "sources": ["https://oaklandside.org/2024/08/06/political-committees-are-raising-big-money-to-influence-oakland-voters/"]},
    {"entity": "PG&E", "patterns": [r"PG&E|\bPGE\b"], "cls": "C",
     "bullets": ["Utility; gave $50,000 to a 2024 Oakland committee, per Oaklandside. Oakland's council has urged it to underground lines in Montclair; no donor statement about the contribution read."],
     "sources": ["https://oaklandside.org/2024/08/06/political-committees-are-raising-big-money-to-influence-oakland-voters/",
                 "https://www.ktvu.com/news/oakland-city-council-wants-pge-bury-power-lines-in-montclair"]},
    {"entity": "East Bay Community Foundation", "patterns": [r"EAST BAY COMMUNITY"], "cls": "C",
     "bullets": ["Philanthropy for Alameda and Contra Costa counties; funded all $37,000 of a 2026 committee supporting Oakland's Measure EE (charter measure), per Oaklandside."],
     "sources": ["https://oaklandside.org/2026/10/29/incumbents-dominate-fundraising-in-oakland-elections-this-year/"]},
    {"entity": "Arthur Rock", "patterns": [r"ARTHUR ROCK"], "cls": "C",
     "bullets": ["Retired venture capitalist; funds charter-school and school-board causes (Oakland's Power2Families in 2020; the San Francisco school-board recall in 2022), per Mission Local."],
     "sources": ["https://missionlocal.org/2022/01/who-is-funding-the-school-board-recall/",
                 "https://missionlocal.org/2022/02/arthur-rock-billionaire-donor-to-sf-school-board-recall-has-put-money-into-charter-schools-and-school-board-elections-for-decades/"]},
    {"entity": "Farhad Ebrahimi", "patterns": [r"EBRAHIMI"], "cls": "C",
     "bullets": ["Individual donor; the state-filings aggregator Transparency USA lists him giving $910,000 in the 2024 cycle, mostly to progressive and environmental-justice committees."],
     "sources": ["https://www.transparencyusa.org/ca/contributor/farhad-ebrahimi?cycle=2024-election-cycle&filer=bobby-luna-for-judge-2024-1464439-ctl"]},
    {"entity": "California Teachers Association", "patterns": [r"TEACHERS ASSOCIATION"], "cls": "D", "cities": ["Oakland"],
     "bullets": ["Teachers' union committee; nothing about Oakland read."], "sources": []},
    # Givers of the other jurisdictions' ranked lists (results.md section 7d). Evidence is search-result excerpts and
    # the pages named; each is a lead for a journalist to check.
    {"entity": "California Apartment Association", "patterns": [r"CALIFORNIA APARTMENT ASSOCIATION"], "cls": "A",
     "bullets": ["Landlord trade association; its own news pages say it led the campaign against Redwood City's 2026 rent-control measure and opposes rent control in other cities."],
     "sources": ["https://caanet.org/redwood-city-voters-appear-to-reject-rent-control-after-caa-led-campaign/",
                 "https://caanet.org/voters-to-decide-on-rent-control-in-three-california-cities/"]},
    {"entity": "Faith in Action Bay Area", "patterns": [r"FAITH IN ACTION"], "cls": "A",
     "bullets": ["Community-organizing nonprofit; its mission page names winning more affordable housing and making it truly affordable. Backed the Redwood City rent-control initiative (Redwood City Pulse)."],
     "sources": ["https://www.faithinactionba.org/mission",
                 "https://www.rwcpulse.com/housing/2025/10/30/rent-control-ballot-measure-filed-in-redwood-city-again/"]},
    {"entity": "South Bay AFL-CIO Labor Council", "patterns": [r"SOUTH BAY AFL"], "cls": "A",
     "bullets": ["Federation of more than 100 unions in Santa Clara and San Benito counties; its own page lists November 2026 endorsements, including Mountain View Measures E and F, Palo Alto Measure J and the regional transportation measure."],
     "sources": ["https://www.southbaylabor.org/2026_endorsements"]},
    {"entity": "North Bay Labor Council", "patterns": [r"NORTH BAY LABOR"], "cls": "A",
     "bullets": ["Federation of unions in the North Bay; its own pages list 2026 endorsements (Santa Rosa Measure L, a sales tax) and a policy-priorities document that calls healthcare a top public policy priority."],
     "sources": ["https://www.nbclc.org/2026endorsements"]},
    {"entity": "San Mateo County Central Labor Council", "patterns": [r"SAN MATEO COUNTY CENTRAL LABOR|SAN MATEO COUNTY CENTRAL"], "cls": "B",
     "bullets": ["Federation of San Mateo County unions; a voter-guide listing carries its own description and its endorsements of county supervisor candidates."],
     "sources": ["https://bluevoterguide.org/endorser-org/San_Mateo_County_(CA)_Central_Labor_Council/CA/8968"]},
    {"entity": "Forty Niners Football Company and DeBartolo Corporation", "patterns": [r"FORTY NINERS|49ERS|DEBARTOLO"], "cls": "C",
     "bullets": ["The football team and its affiliated entities fund independent-expenditure committees in Santa Clara mayor and council races (more than $2.6 million in 2026 per Metro Silicon Valley, about $1.5 million through October 2022 per SFGATE); no statement of priority from the team read."],
     "sources": ["https://www.sfchronicle.com/sports/49ers/article/49ers-owner-jed-york-s-arrest-looms-santa-clara-22432056.php",
                 "https://www.svvoice.com/follow-the-money-2026-49ers-independent-expenditures-lead-spending-in-city-election/",
                 "https://www.sfgate.com/49ers/article/49ers-pour-money-into-santa-clara-elections-19826527.php"]},
    {"entity": "American Heart Association", "patterns": [r"AMERICAN HEART ASSOCIATION"], "cls": "A",
     "bullets": ["Health nonprofit; its own newsroom describes Berkeley's 2026 Measure AA as strengthening and stabilizing funding for school health programs, and KALW names it the measure's major sponsor."],
     "sources": ["https://newsroom.heart.org/local-news/berkeley-voters-to-consider-measure-strengthening-community-health-investments",
                 "https://www.kalw.org/bay-area-news/2026-10-19/berkeley-ballot-measure-aa-doubling-the-soda-tax"]},
    {"entity": "Save Mount Diablo", "patterns": [r"SAVE MOUNT DIABLO"], "cls": "A",
     "bullets": ["Land-conservation nonprofit; its own pages describe its campaign for Dublin's open space and its lawsuit against Dublin's Measure II."],
     "sources": ["https://savemountdiablo.org/what-we-do/defending-the-land/land-use-campaigns/save-dublin-open-space/"]},
    {"entity": "Livbor-Manning (Harry Crosby)", "patterns": [r"LIVBOR"], "cls": "C",
     "bullets": ["Landowner whose 180 acres east of Dublin Measure II would have opened to limited commercial development to help fund the Dublin Boulevard extension, per Pleasanton Weekly."],
     "sources": ["https://www.pleasantonweekly.com/land-use/2024/09/16/dublin-boulevard-extension-open-space-at-center-of-measure-ii/"]},
    {"entity": "Western United Dairies", "patterns": [r"WESTERN UNITED DAIRIES|SONOMA UNITED"], "cls": "A",
     "bullets": ["Dairy trade association; its own newsletter announces its campaign to defeat Sonoma County's Measure J (limits on large animal-feeding operations)."],
     "sources": ["https://westernuniteddairies.com/wp-content/uploads/2024/07/WUD-News-7.17.24-Digital_v2.pdf",
                 "https://pressdemocrat.com/article/news/sonoma-county-measure-j-factory-farming-campaign-contributions"]},
    {"entity": "Federated Indians of Graton Rancheria", "patterns": [r"GRATON"], "cls": "B",
     "bullets": ["Tribe; its own donation guidelines give priority to Marin and Sonoma organisations; it gave to Sonoma and Marin county measure committees (Press Democrat)."],
     "sources": ["https://gratonrancheria.com/community/donations/",
                 "https://www.pressdemocrat.com/2026/10/31/srjc-bond-measureab-campaign-donations/"]},
    {"entity": "Our Kids Our Future PAC", "patterns": [r"OUR KIDS OUR FUTURE"], "cls": "A",
     "bullets": ["Committee behind Marin's Measure P child-care parcel tax; its own site states the initiative's aim of funding affordable child care and early childhood education."],
     "sources": ["https://ourkidsmarin.org/about-us/",
                 "https://www.kalw.org/bay-area-news/2026-10-13/marin-county-measure-p-special-parcel-tax-for-childcare-initiatives"]},
    {"entity": "Sophia Collier", "patterns": [r"SOPHIA COLLIER"], "cls": "B",
     "bullets": ["Individual; president of Save Our Sausalito and signer of the official ballot argument against Sausalito's Measure X (waterfront zoning), published on the Marin County elections page."],
     "sources": ["https://www.marincounty.gov/departments/elections/november-3-2026-general-election/information-about-measures-110326/list-measures-110326/measure-city-sausalito-110326",
                 "https://www.sfchronicle.com/opinion/article/measure-x-sausalito-california-22411713.php"]},
    {"entity": "Concord Police Association", "patterns": [r"CONCORD POLICE"], "cls": "D",
     "bullets": ["Police union committee; only city employment agreements were found."], "sources": []},
    {"entity": "Hayward Police Officers Association", "patterns": [r"HAYWARD POLICE"], "cls": "D",
     "bullets": ["Police union; only city employment agreements were found."], "sources": []},
    {"entity": "Contra Costa Deputy Sheriffs Association", "patterns": [r"DEPUTY SHERIFFS"], "cls": "D",
     "bullets": ["Sheriff's deputies' union; nothing found about its county-measure priorities."], "sources": []},
    {"entity": "Wareham Property Group", "patterns": [r"WAREHAM"], "cls": "D",
     "bullets": ["Berkeley property company; nothing found."], "sources": []},
]


def donor_display(last, first):
    return ("%s %s" % (first or "", last or "")).strip()


def classify_donor(display_name, city=None):
    """The DONOR_GROUPS entry whose pattern matches a giver's name as filed, or None. A group that names `cities`
    applies only to those jurisdictions when a city is given."""
    name = (display_name or "").upper()
    for g in DONOR_GROUPS:
        if city and g.get("cities") and city not in g["cities"]:
            continue
        if any(re.search(p, name) for p in g["patterns"]):
            return g
    return None


def tally_donors(top):
    """Group a ranked giver list (dicts with last, first, total) into entities and classes.

    Returns (entities, classes): entities maps entity -> {cls, lines, total}; classes maps class ->
    {entities, total}. Givers matching no group are reported under class 'unclassified'."""
    entities, classes = {}, {}
    for t in top:
        g = classify_donor(donor_display(t.get("last"), t.get("first")))
        key, cls = (g["entity"], g["cls"]) if g else (donor_display(t.get("last"), t.get("first")), "unclassified")
        e = entities.setdefault(key, {"cls": cls, "lines": 0, "total": 0.0})
        e["lines"] += 1
        e["total"] += _to_float(t.get("total"))
    for name, e in entities.items():
        c = classes.setdefault(e["cls"], {"entities": 0, "total": 0.0})
        c["entities"] += 1
        c["total"] += e["total"]
    return entities, classes


# ---------------------------------------------------------------- ranked donor lists for the other jurisdictions
#
# A transaction search returns every itemized row of an agency, so the party on a row can be a donor or a payee,
# a government body or a report label ("Previous Balance"). A ranked donor list therefore goes through two
# filters: the rules below, which remove names that are plainly not donors, and a light model pass
# (donor_filter.py) over what is left. Both are readings of a name, not facts about the filing.

GIVER_POOL_SIZE = 30

# (pattern on the normalised upper-case name as filed, kind, reason)
NON_DONOR_RULES = [
    (r"\bPREVIOUS BALANCE\b|\bBEGINNING (CASH|BALANCE)\b|\bCASH ON HAND\b|\bUNITEMIZED\b|\bSUBTOTAL\b|^NON CA CANDIDATES|^NON CALIFORNIA|^FEDERAL AND OUT OF STATE|\bOUT OF STATE EXPENDITURES\b|\bINTEREST (EARNED|INCOME)\b|\bBANK (INTEREST|CHARGES)\b",
     "label", "a report label or aggregate, not a party"),
    (r"\bUNITED STATES TREASURY\b|\bUS TREASURY\b|\bINTERNAL REVENUE\b|\bFRANCHISE TAX BOARD\b|\bUS POSTAL\b|\bUNITED STATES POSTAL\b|\bUSPS\b|\bPOSTMASTER\b|^CITY OF\b|^COUNTY OF\b|^TOWN OF\b|\bSECRETARY OF STATE\b|\bFAIR POLITICAL PRACTICES\b",
     "government", "a government body"),
    (r"\bACTBLUE\b|\bWINRED\b|\bPAYPAL\b|\bSTRIPE\b|\bBANK OF\b|\bCREDIT UNION\b",
     "vendor", "a bank or payment processor"),
    (r"\bPRINT(ING|ERS|PAPA|PRO)?\b|\bLITHO\b|\bGRAPHICS\b|\bMAILING\b|\bADMAIL\b",
     "vendor", "a printer or mailer paid for goods"),
]


def non_donor_reason(name):
    """(kind, reason) when the rules say a name as filed is plainly not a donor, else None."""
    n = norm_name(name)
    if not n:
        return ("label", "no name")
    for pattern, kind, reason in NON_DONOR_RULES:
        if re.search(pattern, n):
            return (kind, reason)
    return None


def giver_pool(rows, limit=GIVER_POOL_SIZE):
    """The largest names on a list of transaction rows, with what a reader needs to tell a donor from a payee.

    Names that differ only in case, punctuation or spacing are one giver. Returns dicts with name (the most common
    spelling), rows, total, first, last, types (transaction types and their counts), to (the committee the most
    money went to), description, employer and occupation (the commonest non-empty values), largest first."""
    groups = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        key = norm_name(r.get("name")) or "(no name)"
        g = groups.setdefault(key, {"spell": collections.Counter(), "rows": 0, "total": 0.0, "first": "", "last": "",
                                    "types": collections.Counter(), "to": collections.Counter(),
                                    "description": collections.Counter(), "employer": collections.Counter(),
                                    "occupation": collections.Counter()})
        amount = _to_float(r.get("amount"))
        g["spell"][str(r.get("name") or "").strip()] += 1
        g["rows"] += 1
        g["total"] += amount
        date = str(r.get("date") or "")[:10]
        if date:
            g["first"] = min(g["first"], date) if g["first"] else date
            g["last"] = max(g["last"], date)
        if r.get("transactionType") is not None:
            g["types"][str(r.get("transactionType"))] += 1
        if r.get("filerName"):
            g["to"][str(r["filerName"]).strip()] += amount
        for k in ("description", "employer", "occupation"):
            if str(r.get(k) or "").strip():
                g[k][str(r[k]).strip()] += 1
    out = []
    for g in groups.values():
        out.append({"name": g["spell"].most_common(1)[0][0] or "(no name)", "rows": g["rows"], "total": g["total"],
                    "first": g["first"], "last": g["last"], "types": dict(g["types"]),
                    "to": g["to"].most_common(1)[0][0] if g["to"] else "",
                    "description": g["description"].most_common(1)[0][0] if g["description"] else "",
                    "employer": g["employer"].most_common(1)[0][0] if g["employer"] else "",
                    "occupation": g["occupation"].most_common(1)[0][0] if g["occupation"] else ""})
    out.sort(key=lambda e: -e["total"])
    return out[:limit]


def rank_donors(pool, kinds, donor_kinds):
    """Filter a giver pool. `kinds` maps a giver's name to (kind, why) from the model; a name the rules remove never
    reaches the model. Returns (kept, dropped): kept are the givers whose kind is in `donor_kinds`, largest first, each
    with kind and why; dropped lists every pool entry removed, each with kind, why and `by` ('rule' or 'model')."""
    kept, dropped = [], []
    for e in pool:
        rule = non_donor_reason(e["name"])
        if rule:
            dropped.append(dict(e, kind=rule[0], why=rule[1], by="rule"))
            continue
        kind, why = kinds.get(e["name"], (None, "no model answer"))
        if kind in donor_kinds:
            kept.append(dict(e, kind=kind, why=why))
        else:
            dropped.append(dict(e, kind=kind or "unread", why=why, by="model"))
    return kept, dropped


def merge_donors(kept, city=None, top=10):
    """Kept givers merged into donors and ranked: a giver that matches a DONOR_GROUPS entry joins it, any other giver
    stands alone under its normalised name. Returns up to `top` dicts with donor, names (as filed), kind (the largest
    giver's), rows, total, cls ('A' to 'D' from the group, or 'not looked up' when no group matches) and sources."""
    donors = {}
    for e in kept:
        g = classify_donor(e["name"], city)
        key = g["entity"] if g else norm_name(e["name"])
        d = donors.setdefault(key, {"donor": g["entity"] if g else e["name"], "names": [], "kind": e["kind"], "rows": 0,
                                    "total": 0.0, "cls": g["cls"] if g else "not looked up",
                                    "sources": g["sources"] if g else [], "to": e.get("to", "")})
        d["names"].append(e["name"])
        d["rows"] += e["rows"]
        d["total"] += e["total"]
    return sorted(donors.values(), key=lambda d: -d["total"])[:top]


def roster_diff(officials, members):
    """(in roster but not in Legistar, in Legistar but not in roster), matching on the roster's surname words."""
    member_names = [norm_name(m["name"]) for m in members]
    missing = [o["name"] for o in officials
               if not any(" %s " % norm_name(o["last"]) in " %s " % n for n in member_names)]
    extra = [m["name"] for m in members
             if not any(" %s " % norm_name(o["last"]) in " %s " % norm_name(m["name"]) for o in officials)]
    return missing, extra
