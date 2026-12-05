"""Newsdata.io client and the checks that decide whether an article gives an official's exact words.

Nothing here decides what to build: it fetches articles through the Newsdata.io account, reads each one's
text, and records for every candidate quote which of the five tests it passed and, if it failed, why.
"""
import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

DEFAULT_BASE = "https://newsdata.io/api/2/news"
LEGACY_BASE = "https://newsdata.io/api/1/latest"
PAID_NOTICE = "ONLY AVAILABLE IN PAID PLANS"
USER_AGENT = "bay-area-quotes-trial/1.0 (research; contact via repository owner)"
QUERY_LIMIT = 100  # characters allowed in q on the free and basic plans

TITLES = ["Vice Mayor", "Mayor", "Supervisor", "Councilmember", "Council Member", "Councilwoman",
          "Councilman", "Councilor", "Board President", "Council President", "Board Chair"]
SPEECH_VERBS = ["said", "says", "told", "added", "wrote", "stated", "noted", "explained", "argued",
                "continued", "emphasized", "warned", "asked", "declared", "insisted", "tweeted", "posted"]
MIN_QUOTE_WORDS = 5


class NewsdataError(RuntimeError):
    """The service refused a request or answered with something that is not an article list."""


# ---------------------------------------------------------------------------------------------- client

def fetch_json(url, params, timeout=30):
    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", "replace")[:400]
        raise NewsdataError("HTTP %s from %s: %s" % (err.code, url, body)) from err


def search(api_key, query, base=DEFAULT_BASE, size=10, page=None, extra=None, fetch=fetch_json):
    """One request (one credit). Returns the decoded response; raises NewsdataError unless status is success."""
    params = {"apikey": api_key, "q": query, "language": "en", "size": size}
    params.update(extra or {})
    if page:
        params["page"] = page
    data = fetch(base, params)
    if not isinstance(data, dict) or data.get("status") != "success":
        raise NewsdataError("unexpected response: %s" % json.dumps(data)[:400])
    return data


def normalise_article(raw):
    """Map version 2 and version 1 field names onto one shape."""
    source = raw.get("source") if isinstance(raw.get("source"), dict) else {}
    content = raw.get("content")
    return {
        "id": raw.get("id") or raw.get("article_id") or "",
        "title": raw.get("title") or "",
        "url": raw.get("url") or raw.get("link") or "",
        "outlet": source.get("name") or raw.get("source_name") or raw.get("source_id") or "",
        "outlet_url": source.get("url") or raw.get("source_url") or "",
        "published_at": raw.get("published_at") or raw.get("pubDate") or "",
        "summary": raw.get("meta_description") or raw.get("description") or "",
        "content": content if isinstance(content, str) else "",
        "creator": raw.get("creator") or [],
    }


def full_text_state(article):
    """What the service itself returned for the article body: full, paid_notice, or none."""
    content = (article.get("content") or "").strip()
    if not content:
        return "none"
    if PAID_NOTICE in content.upper():
        return "paid_notice"
    summary = (article.get("summary") or "").strip()
    if summary and len(content) <= len(summary) + 40:
        return "summary_only"
    return "full"


def build_queries(officials, limit=QUERY_LIMIT):
    """Group officials of one jurisdiction into OR queries of full quoted names, each within the plan limit."""
    queries = []
    by_place = {}
    for person in officials:
        by_place.setdefault(person["jurisdiction"], []).append(person)
    for place, people in by_place.items():
        names = []
        for person in people:
            term = '"%s"' % person["name"]
            candidate = " OR ".join(names + [term])
            if len(candidate) > limit and names:
                queries.append({"jurisdiction": place, "q": " OR ".join(names)})
                names = []
            names.append(term)
        if names:
            queries.append({"jurisdiction": place, "q": " OR ".join(names)})
    return queries


def build_official_queries(officials):
    """One query per official (the full quoted name), to reach articles the grouped queries' first pages miss."""
    return [{"jurisdiction": person["jurisdiction"], "q": '"%s"' % person["name"]} for person in officials]


# ----------------------------------------------------------------------------------------- article text

class _TextParser(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "aside"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.meta, self.times, self._skip = [], {}, [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SKIP:
            self._skip += 1
        elif tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key and a.get("content"):
                self.meta.setdefault(key, a["content"])
        elif tag == "time" and a.get("datetime"):
            self.times.append(a["datetime"])
        elif tag in ("p", "br", "div", "li", "h1", "h2", "h3", "blockquote"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def parse_page(markup):
    """Visible text plus the publication date the page itself declares (meta tag or <time>), or ''."""
    parser = _TextParser()
    parser.feed(markup)
    text = re.sub(r"[ \t\r\f\v]+", " ", "".join(parser.parts))
    text = re.sub(r"\s*\n\s*", "\n", text).strip()
    date = ""
    for key in ("article:published_time", "og:article:published_time", "datepublished", "date",
                "pubdate", "parsely-pub-date", "dc.date"):
        if parser.meta.get(key):
            date = parser.meta[key]
            break
    if not date and parser.times:
        date = parser.times[0]
    return {"text": text, "date": date}


def fetch_page(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(4_000_000)
        charset = resp.headers.get_content_charset() or "utf-8"
    return parse_page(raw.decode(charset, "replace"))


_FOLD = str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-",
                       "\u00a0": " "})


def tidy(text):
    """Unescape HTML and collapse whitespace; every character the article printed is kept."""
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def fold(text):
    """Map curly quotes, dashes and no-break spaces to plain ones, one character for one, so offsets carry over."""
    return text.translate(_FOLD)


def squash(text):
    """Normalise quote marks, dashes and whitespace so a quote can be compared with the article text."""
    return fold(tidy(text))


def verify_against_full_text(quote, body, source, summary=""):
    """Second, separate check of a kept quote: it must stand in quotation marks in the article's full text.

    `source` names where the text came from (newsdata_content or publisher_page). Text no longer than the
    service's own summary is not a full text and cannot verify anything.
    """
    text = squash(body)
    needle = squash(quote)
    summary_len = len((summary or "").strip())
    result = {"verified": False, "source": source, "text_chars": len(text), "offset": -1}
    if not text or len(text) <= summary_len + 40:
        result["problem"] = "text is no longer than the summary"
        return result
    at = text.find('"' + needle + '"')
    if at < 0:
        result["problem"] = "exact words not found between quotation marks in the full text"
        return result
    result.update(verified=True, offset=at + 1)
    return result


def confirm_on_page(judged, page):
    """For an article judged on the service's own text, note on each kept quote whether the publisher's page also
    prints the words in quotation marks, and take the date the page declares. Never changes whether a quote is kept."""
    if not page:
        return
    if page.get("date") and not judged["date_page"]:
        judged["date_page"] = page["date"]
    text = squash(page.get("text") or "")
    for rec in judged["quotes"]:
        if rec.get("kept") and rec.get("verification"):
            rec["verification"]["also_on_publisher_page"] = bool(text) and ('"' + squash(rec["quote"]) + '"') in text


# ------------------------------------------------------------------------------------------ the checks

_TITLE_ALT = "|".join(sorted((re.escape(t) for t in TITLES), key=len, reverse=True))
_VERB_RE = re.compile(r"\b(?:%s)\b" % "|".join(SPEECH_VERBS), re.I)
_QUOTE_RE = re.compile(r'"([^"]{15,900})"')
_GENERIC_RE = re.compile(r"\b(?i:%s)\s+((?:[A-Z][\w.'-]+\s?){1,3})" % _TITLE_ALT)


def quote_spans(line):
    """Quoted passages on one line of squashed text, as (start, end, words)."""
    out = []
    for m in _QUOTE_RE.finditer(line):
        words = m.group(1).split()
        out.append((m.start(), m.end(), m.group(1).strip(), len(words)))
    return out


def role_patterns(person):
    """Regexes that show the article giving this person's title: 'Mayor Lurie', 'Lurie, the mayor'."""
    first_last = re.escape(person["name"])
    last = re.escape(person["name"].split()[-1])
    return [
        re.compile(r"\b((?i:%s)\s+(?:[A-Z][\w.'-]+\s+){0,2}(?:%s|%s))\b" % (_TITLE_ALT, first_last, last)),
        re.compile(r"\b(%s,?\s+(?:the\s+|a\s+|an\s+)?(?:[\w'-]+\s+){0,4}(?i:%s))\b" % (first_last, _TITLE_ALT)),
    ]


def mentions(segment, roster):
    """Roster officials whose full name, or title plus surname, appears in the segment."""
    found = []
    for person in roster:
        last = person["name"].split()[-1]
        hit = person["name"] in segment
        if not hit:
            hit = any(p.search(segment) for p in role_patterns(person)[:1]) and re.search(r"\b%s\b" % re.escape(last), segment)
        if hit:
            found.append(person)
    return found


def role_phrase(person, text):
    for pattern in role_patterns(person):
        m = pattern.search(text)
        if m:
            return m.group(1)
    return ""


def evaluate_article(article, page, roster):
    """Judge every attributed quotation in one article. `page` is the fetched publisher page or None."""
    state = full_text_state(article)
    body, checked = "", "none"
    if state == "full":
        body, checked = article["content"], "newsdata_content"
    elif page and page.get("text"):
        body, checked = page["text"], "publisher_page"
    date_page = (page or {}).get("date", "")
    result = {
        "id": article["id"], "title": article["title"], "url": article["url"], "outlet": article["outlet"],
        "date_service": article["published_at"], "date_page": date_page,
        "service_text": state, "checked_against": checked, "quotes": [], "article_reasons": [],
    }
    raw_lines = [tidy(x) for x in (body or article["summary"]).split("\n") if x.strip()]
    lines = [fold(x) for x in raw_lines]  # same length as raw_lines, so spans index both
    whole = " ".join(lines)
    attributed = 0
    for line, raw_line in zip(lines, raw_lines):
        for start, end, quote, words in quote_spans(line):
            before, after = line[max(0, start - 250):start], line[end:end + 250]
            segment = before + " " + after
            people = mentions(segment, roster)
            generic = [] if people else _GENERIC_RE.findall(segment)
            if not people and not generic:
                continue
            attributed += 1
            printed = raw_line[start + 1:end - 1].strip()  # the words with the article's own punctuation
            rec = {"quote": printed, "context": raw_line[max(0, start - 160):end + 160], "reasons": []}
            if people:
                p = people[0]
                phrase = role_phrase(p, whole)
                rec.update(speaker=p["name"], title=p["title"], jurisdiction=p["jurisdiction"],
                           county=p["county"], role_phrase=phrase, on_roster=True)
                if len(people) > 1:
                    rec["reasons"].append("ambiguous_speaker")
                if not phrase:
                    rec["reasons"].append("title_not_given_by_article")
                elif re.search(r"\bformer\s+(?:\w+\s+){0,2}%s" % re.escape(phrase.split()[0]), whole, re.I):
                    rec["reasons"].append("former_official")
                if p["jurisdiction"].lower() not in whole.lower():
                    rec["reasons"].append("jurisdiction_not_in_article")
            else:
                rec.update(speaker=generic[0].strip(), title="", jurisdiction="", county="", role_phrase="",
                           on_roster=False)
                rec["reasons"].append("speaker_not_on_roster")
            if words < MIN_QUOTE_WORDS:
                rec["reasons"].append("short_fragment")
            if not _VERB_RE.search(segment):
                rec["reasons"].append("no_speech_verb")
            if checked == "none":
                rec["reasons"].append("no_article_text_only_summary")
            elif quote not in squash(body):
                rec["reasons"].append("not_found_in_article_text")
            else:
                rec["verification"] = verify_against_full_text(printed, body, checked, article["summary"])
                if not rec["verification"]["verified"]:
                    rec["reasons"].append("full_text_recheck_failed: " + rec["verification"]["problem"])
            if not (date_page or article["published_at"]):
                rec["reasons"].append("no_date")
            rec["kept"] = not rec["reasons"]
            result["quotes"].append(rec)
    if not attributed:
        result["article_reasons"].append("no_quotation_attributed_to_a_listed_title_or_official")
    if checked == "none":
        result["article_reasons"].append("no_article_text: service gave %s and the page could not be read" % state)
    return result
