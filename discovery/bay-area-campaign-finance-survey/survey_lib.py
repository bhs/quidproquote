"""Pure helpers for the Bay Area campaign finance survey (no network access).

Deterministic and unit-tested; survey.py does the fetching.
"""

import collections
import re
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
