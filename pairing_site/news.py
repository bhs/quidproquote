"""News articles that name San Francisco's officials, found through Newsdata.io (its News endpoint, version 2).

What is kept of an article: title, outlet, publication date, link, which officials it names, and at most one short
quotation of an official (quotation() says how strictly its speaker is read). The full text the service returns is
read in memory and never stored.

An article counts only when the text the service returned names an official in full (or says "Mayor <surname>") and
says "San Francisco": several officials share their name with other people.

Each request costs one Newsdata.io credit. The key travels in a header, never in an address, and is cut out of any
error text.
"""

import datetime
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from . import config, db, sources  # noqa: F401  (sources puts the discovery libraries on the path)

import newsdata_lib as nd  # noqa: E402

ENDPOINT = "https://newsdata.io/api/2/news"
AGENT = "pairing-site-fetcher/1.0"
QUERY_MAX = 100  # characters: the documented default for q; some plans allow more
PLACE = "San Francisco"
QUOTE_MAX_WORDS = 45


class NewsError(RuntimeError):
    """Newsdata.io refused a request or answered with something that is not an article list."""


# --------------------------------------------------------------------------- asking

def queries(officials, limit=QUERY_MAX):
    """Search texts that together name every official once, each within the plan's length: ("A" OR "B") AND "San
    Francisco". The Mayor is asked for alone, since news of the Mayor would crowd the supervisors out of a page."""
    def text(names):
        return '(%s) AND "%s"' % (" OR ".join('"%s"' % n for n in names), PLACE)

    out, group = [], []
    for person in sorted(officials, key=lambda p: p["title"] != "Mayor"):
        if person["title"] == "Mayor":
            out.append(text([person["name"]]))
            continue
        if group and len(text(group + [person["name"]])) > limit:
            out.append(text(group))
            group = []
        group.append(person["name"])
    if group:
        out.append(text(group))
    return out


def error_text(status, body, key):
    """What the service said, without the key."""
    try:
        results = json.loads(body).get("results")
        said = "%s: %s" % (results.get("code"), results.get("message")) if isinstance(results, dict) else ""
    except (ValueError, AttributeError):
        said = ""
    return ("Newsdata.io answered HTTP %s %s" % (status, said)).strip().replace(key, "[key]")[:300]


def request(key, query, page=None, timeout=40):
    """One request, one credit. Returns (answer, credits left or None)."""
    params = {"q": query, "language": "en", "country": "us", "remove_duplicate": "1"}
    if page:
        params["page"] = page
    req = urllib.request.Request(ENDPOINT + "?" + urllib.parse.urlencode(params), headers={
        "X-ACCESS-KEY": key, "User-Agent": AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            left = resp.headers.get("X-API-Limit-Remaining") or ""
            answer = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise NewsError(error_text(exc.code, exc.read().decode("utf-8", "replace"), key)) from None
    except (OSError, ValueError) as exc:
        raise NewsError(("Newsdata.io did not answer: %s: %s" % (type(exc).__name__, exc)).replace(key, "[key]")[:300]) from None
    if not isinstance(answer, dict) or answer.get("status") != "success" or not isinstance(answer.get("results"), list):
        raise NewsError("Newsdata.io's answer was not an article list")
    return answer, int(left) if left.isdigit() else None


# --------------------------------------------------------------------------- reading

def published(raw):
    """The publication time as an aware datetime, or None when the service gave none that can be read."""
    try:
        value = datetime.datetime.fromisoformat((raw or "").strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return value if value.tzinfo else value.replace(tzinfo=datetime.timezone.utc)


def named(officials, text):
    return [p["name"] for p in officials
            if p["name"] in text or (p["title"] == "Mayor" and "Mayor " + p["name"].split()[-1] in text)]


VERBS = "(?:said|says|told|added|wrote|stated|noted|explained|argued|continued|warned)"
TITLES = "(?:(?:Board President|President|Supervisor|Mayor|Supe) )?"
AFTER_NAME = r"(?=[.,;]|$| (?:in|on|at|during|of|after|before|when|as|to|while|about|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b)"


def said_by(person, before, after):
    """Whether the words directly beside a quotation name this person as its speaker: 'said Supervisor Matt Dorsey,'
    or 'Dorsey said' right after it, or a sentence that opens 'Dorsey said' and runs into it. A name merely near the
    quotation, 'a spokesperson for Lurie said' and "said Lurie's aide" do not count."""
    first, last = re.escape(person["name"].rsplit(" ", 1)[0]), re.escape(person["name"].split()[-1])
    name = TITLES + "(?:%s )?%s" % (first, last)
    return bool(re.match(r",? ?(?:%s %s%s|%s %s\b)" % (VERBS, name, AFTER_NAME, name, VERBS), after)
                or re.search(r"(?:^|[.!?\"] )%s %s(?: [^.!?\"]{0,60})?[,:] ?$" % (name, VERBS), before))


def shares_surname(person, text):
    """Whether the text also names someone else with this surname, so that the surname alone says too little."""
    first, last = person["name"].rsplit(" ", 1)[0], person["name"].split()[-1]
    others = set(re.findall(r"\b([A-Z](?:\.|[\w'-]+)) %s\b" % re.escape(last), text)) - {first.split()[-1]}
    return bool(others - {"Mayor", "Supervisor", "President", "Supe", "Supes", "Supervisors", "And", "But", "The", "While", "When", "As"})


def quotation(body, officials):
    """(words, speaker) of the first short quotation in an article that said_by() ties to one official whom the
    article names in full and gives a title; ("", "") when there is none. The words keep the article's punctuation."""
    raw_lines = [nd.tidy(x) for x in body.split("\n") if x.strip()]
    whole = nd.fold(" ".join(raw_lines))
    people = [p for p in officials if p["name"] in whole and nd.role_phrase(p, whole) and not shares_surname(p, whole)]
    for raw in raw_lines:
        line = nd.fold(raw)  # one character for one, so positions hold in both
        for start, end, _, words in nd.quote_spans(line):
            if nd.MIN_QUOTE_WORDS <= words <= QUOTE_MAX_WORDS:
                speakers = [p["name"] for p in people if said_by(p, line[:start], line[end:])]
                if len(speakers) == 1:
                    return raw[start + 1:end - 1].strip(), speakers[0]
    return "", ""


def read_article(raw, officials):
    """The row to store for one article of the service, or None when it is not about these officials or lacks a
    title, outlet, date or web link."""
    a = nd.normalise_article(raw)
    when = published(a["published_at"])
    link = a["url"] if urllib.parse.urlsplit(a["url"]).scheme in ("http", "https") else ""
    if not (a["id"] and a["title"] and a["outlet"] and link and when):
        return None
    full = nd.full_text_state(a) == "full"
    text = nd.squash(" ".join([a["title"], a["summary"], a["content"] if full else ""]))
    officials = [p for p in officials if when.date().isoformat() <= p.get("until", "9999")]
    names = named(officials, text)
    if not names or PLACE not in text:
        return None
    quote, speaker = quotation(a["content"], officials) if full else ("", "")
    return {"id": a["id"], "title": nd.tidy(a["title"])[:300], "outlet": nd.tidy(a["outlet"])[:120], "url": link,
            "published_at": when, "officials": names,
            "quote": quote, "quote_speaker": speaker, "full_text": full}


def officials_of(committees, day):
    """The roster the money and the transcripts use, in the shape the quotation checks read. News follows a member
    from their election, so before `from` too, and until their last day in office."""
    seen = {}
    for c in committees:
        if str(day) > c.get("until", "9999"):
            continue
        title = "Mayor" if c["office"] == "Mayor" else "Supervisor"
        seen.setdefault(c["official"], {"name": c["official"], "title": title, "jurisdiction": PLACE, "county": PLACE,
                                       "until": c.get("until", "9999")})
    return list(seen.values())


# --------------------------------------------------------------------------- one run

def store(conn, row):
    cur = conn.execute(
        "INSERT INTO news_articles (id, title, outlet, url, published_at, officials, quote, quote_speaker, retrieved) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
        (row["id"], row["title"], row["outlet"], row["url"], row["published_at"], db.json_value(row["officials"]),
         row["quote"], row["quote_speaker"], db.today()))
    return cur.rowcount


def refresh(officials, max_requests, pause_s, ask=None):
    """Asks for each group of officials, newest first, and stores what is new. A further page of a group is asked
    for only while pages still bring new articles and requests are left. Returns (counts, problems)."""
    key = config.required("NEWSDATA_API_KEY")
    ask = ask or request
    counts = {"requests": 0, "articles_returned": 0, "about_sf_officials": 0, "added": 0, "with_full_text": 0,
              "with_a_quote": 0}
    problems, todo = [], [(q, None) for q in queries(officials)]
    while todo and counts["requests"] < max_requests:
        query, page = todo.pop(0)
        if counts["requests"]:
            time.sleep(pause_s)
        counts["requests"] += 1
        try:
            answer, left = ask(key, query, page)
        except NewsError as exc:
            problems.append(str(exc))
            if len(problems) == 2:  # a refusal that hits every request: stop asking
                break
            continue
        if left is not None:
            counts["credits_left"] = left
        counts["articles_returned"] += len(answer["results"])
        rows = [r for r in (read_article(raw, officials) for raw in answer["results"]) if r]
        counts["about_sf_officials"] += len(rows)
        with db.session(write=True) as conn:
            new = [r for r in rows if store(conn, r)]
        counts["added"] += len(new)
        counts["with_full_text"] += sum(r["full_text"] for r in new)
        counts["with_a_quote"] += sum(bool(r["quote"]) for r in new)
        if new and answer.get("next_page"):
            todo.append((query, answer["next_page"]))
    return counts, problems


def latest(conn, official="", limit=100):
    """The stored articles, newest first; only those naming one official when given."""
    where, args = "", []
    if official:
        where = "WHERE EXISTS (SELECT 1 FROM json_each(news_articles.officials) WHERE json_each.value = ?) "
        args.append(official)
    return conn.execute("SELECT * FROM news_articles " + where + "ORDER BY published_at DESC, id LIMIT ?",
                        args + [limit]).fetchall()


def named_officials(conn):
    return [r["name"] for r in conn.execute(
        "SELECT DISTINCT json_each.value AS name FROM news_articles, json_each(news_articles.officials) ORDER BY 1")]
