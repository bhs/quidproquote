"""Where readers come from and how many different readers there are each day.

For each card and week the site counts the host of the page that linked to it (never the full address), a ?from=
tag a link may carry, and the arrivals that sent neither. For each day it counts the distinct visitors of the card
pages and the front page. Two switches are Traits (see traits.py), each with its dispatch here: whether arrivals that
sent no origin are counted on a line of their own, and whether requests from known crawlers and link previews are
counted on a line of their own or not at all. Both come first in the order of a request: a crawler is told apart before anything
else is counted, and is kept out of the visitor and origin lines.

Privacy: no address, browser or referring page is stored. A visitor exists only as a hash of address, browser and a
random salt of the day; the day's hashes and salt are deleted when the day is over and only the day's count stays.
"""

import hashlib
import re
import secrets
import urllib.parse

from . import db, traits
from .views import week_start

SEEDED = "seed"  # cards the seed wrote are fictional: their visits are not counted per card
ORIGIN, TAG, NONE, CRAWLER = "origin", "tag", "none", "crawler"
KIND_ORDER = {ORIGIN: 0, TAG: 1, NONE: 2, CRAWLER: 3}
VISITORS, CRAWLERS = "visitors", "crawlers"  # what daily_counts counts
NONE_SENT = "none sent"
CRAWLER_LINE = "crawlers and link previews"
TAG_MAX = 32
TAG_PATTERN = re.compile(r"[a-z0-9_-]{1,%d}" % TAG_MAX)
HOST_PATTERN = re.compile(r"[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?")
DAYS_REPORTED = 60

NO_ORIGIN = traits.Trait("arrivals-with-no-origin", "ARRIVALS_WITH_NO_ORIGIN", "own-line", traits.EACH_REQUEST)
CRAWLERS_TRAIT = traits.Trait("crawlers-and-link-previews", "CRAWLERS_AND_LINK_PREVIEWS", "own-line",
                              traits.EACH_REQUEST)

# Names a crawler or link preview gives itself in its User-Agent (matched without regard to case).
KNOWN_CRAWLERS = (
    "googlebot", "google-inspectiontool", "storebot-google", "adsbot-google", "mediapartners-google", "bingbot",
    "bingpreview", "msnbot", "duckduckbot", "baiduspider", "yandexbot", "yandex.com/bots", "slurp", "applebot",
    "sogou", "exabot", "ia_archiver", "archive.org_bot", "ahrefsbot", "semrushbot", "mj12bot", "dotbot", "petalbot",
    "bytespider", "gptbot", "chatgpt-user", "oai-searchbot", "claudebot", "claude-web", "perplexitybot", "ccbot",
    "amazonbot", "facebookexternalhit", "facebot", "meta-externalagent", "twitterbot", "linkedinbot", "slackbot",
    "slack-imgproxy", "discordbot", "telegrambot", "whatsapp", "skypeuripreview", "pinterestbot", "redditbot",
    "embedly", "quora link preview", "vkshare", "mastodon", "bitlybot", "tumblr", "flipboard", "outbrain",
    "uptimerobot", "pingdom", "statuscake", "crawler", "spider")


# --------------------------------------------------------------------------- the switches

def no_origin_line(request):
    """The dispatch: the label of the line that counts arrivals with no referrer and no tag, or None to count none."""
    return traits.dispatch(NO_ORIGIN, request, {"own-line": none_sent_line, "dropped": none_dropped})


def none_sent_line():
    return NONE_SENT


def none_dropped():
    """No line: arrivals with no referrer and no tag are not recorded, so only named sites and tags appear."""
    return None


def crawler_line(request):
    """The dispatch: the label of the line that counts crawlers and link previews, or None to count none."""
    return traits.dispatch(CRAWLERS_TRAIT, request, {"own-line": crawlers_own_line, "dropped": crawlers_dropped})


def crawlers_own_line():
    return CRAWLER_LINE


def crawlers_dropped():
    """No line: requests from known crawlers and link previews are not recorded in any of the new counts."""
    return None


# --------------------------------------------------------------------------- reading a request

def is_crawler(agent):
    """True when the browser name the request gives itself is a known crawler or link preview."""
    agent = (agent or "").lower()
    return any(name in agent for name in KNOWN_CRAWLERS)


HEALTH_PROBES = ("healthcheck", "kube-probe", "elb-healthchecker", "googlehc", "python-urllib")


def is_health_probe(agent):
    """True for the platform's own liveness checks of the front page, which are not readers and not crawlers."""
    agent = (agent or "").lower()
    return any(agent.startswith(name) or name in agent for name in HEALTH_PROBES)


def site_host(host):
    """A host as the report names it: lowercase, without a leading www., or '' when it is not a host name."""
    host = (host or "").strip().lower().rstrip(".")
    host = host[4:] if host.startswith("www.") else host
    return host if HOST_PATTERN.fullmatch(host) else ""


def referrer_host(referer):
    """The host of a Referer header and nothing else of it (no scheme, port, path or query), or '' when there is
    none or it cannot be read."""
    if not referer or len(referer) > 2000:
        return ""
    try:
        return site_host(urllib.parse.urlsplit(referer.strip()).hostname)
    except ValueError:
        return ""


def clean_tag(raw):
    """A ?from= tag kept as it is when, in lower case, it is 1 to 32 of a-z, 0-9, '_' and '-'; otherwise ''."""
    tag = (raw or "").strip().lower()
    return tag if TAG_PATTERN.fullmatch(tag) else ""


def arrival_lines(referer, tag, own_host):
    """The lines one arrival is counted under, as (kind, name): the referring host, the tag, or ('none', '') when it
    sent neither. A referrer that is this site's own host is a click inside the site, not an arrival: it is not an
    origin, and with no tag it counts nowhere."""
    host, tag, own = referrer_host(referer), clean_tag(tag), site_host(own_host)
    if not host and not tag:
        return [(NONE, "")]
    lines = [(ORIGIN, host)] if host and host != own else []
    if tag:
        lines.append((TAG, tag))
    return lines


# --------------------------------------------------------------------------- counting

def roll_over(conn, day):
    """Deletes the salt and the visitor hashes of every day before `day`: only the counts stay."""
    conn.execute("DELETE FROM daily_visitors WHERE day < ?", (day,))
    conn.execute("DELETE FROM daily_salt WHERE day < ?", (day,))


def day_salt(conn, day):
    conn.execute("INSERT OR IGNORE INTO daily_salt (day, salt) VALUES (?, ?)", (day, secrets.token_hex(16)))
    return conn.execute("SELECT salt FROM daily_salt WHERE day = ?", (day,)).fetchone()["salt"]


def visitor_hash(salt, address, agent):
    return hashlib.sha256("\0".join((salt, address or "", agent or "")).encode("utf-8", "replace")).hexdigest()


def bump_daily(conn, day, kind):
    conn.execute("INSERT INTO daily_counts (day, kind, visitors) VALUES (?, ?, 1) "
                 "ON CONFLICT (day, kind) DO UPDATE SET visitors = visitors + 1", (day, kind))


def bump_origin(conn, pairing_id, monday, kind, name):
    conn.execute("INSERT INTO origin_counts (pairing_id, week_start, kind, name, views) VALUES (?, ?, ?, ?, 1) "
                 "ON CONFLICT (pairing_id, week_start, kind, name) DO UPDATE SET views = views + 1",
                 (pairing_id, monday, kind, name))


def record_visit(address, agent, lines, pairing_id=None, none_label=NONE_SENT, crawler_label=CRAWLER_LINE, today=None):
    """Counts one reader's visit of a card page (pairing_id given, with the lines of arrival_lines) or of the front
    page. A crawler goes on the crawlers' line only. Anyone else is counted once a day as a distinct visitor and,
    for a card, once on each of the arrival's lines. A label of None leaves that line uncounted."""
    day = today or db.today()
    with db.session(write=True) as conn:
        roll_over(conn, day)
        if is_crawler(agent):
            if crawler_label:
                bump_daily(conn, day, CRAWLERS)
                if pairing_id is not None:
                    bump_origin(conn, pairing_id, week_start(day), CRAWLER, crawler_label)
            return
        digest = visitor_hash(day_salt(conn, day), address, agent)
        if conn.execute("INSERT OR IGNORE INTO daily_visitors (day, hash) VALUES (?, ?)", (day, digest)).rowcount:
            bump_daily(conn, day, VISITORS)
        for kind, name in (lines if pairing_id is not None else ()):
            if kind == NONE:
                name = none_label
            if name:
                bump_origin(conn, pairing_id, week_start(day), kind, name)


def count_visit(request, address, pairing=None):
    """Counts the visit a request makes; `pairing` is the card's row (id and source), or None for the front page.
    The caller leaves out the maintainer's own visits. Cards the seed wrote are counted in the day's numbers only."""
    agent = request.headers.get("user-agent", "")
    card = pairing["id"] if pairing is not None and pairing["source"] != SEEDED else None
    lines = arrival_lines(request.headers.get("referer"), request.query_params.get("from"),
                          request.url.hostname) if card is not None else []
    record_visit(address, agent, lines, card, none_label=no_origin_line(request), crawler_label=crawler_line(request))


def purge_finished_days():
    """Deletes the salts and hashes of days that are over, for a site that has had no visit since."""
    with db.session(write=True) as conn:
        roll_over(conn, db.today())


# --------------------------------------------------------------------------- the report's numbers

def weekly_origins(conn):
    """For each ISO week with counted arrivals, newest first: the cards with their lines (named origins, then tags,
    then 'none sent', then crawlers and link previews) and the arrivals on each. Cards the seed wrote are left out."""
    weeks = {}
    for r in conn.execute("SELECT o.pairing_id, o.week_start, o.kind, o.name, o.views, p.slug, p.card "
                          "FROM origin_counts o JOIN pairings p ON p.id = o.pairing_id WHERE p.source <> ?",
                          (SEEDED,)):
        card = weeks.setdefault(r["week_start"], {}).setdefault(
            r["pairing_id"], {"slug": r["slug"], "title": r["card"].get("title") or r["slug"], "lines": []})
        card["lines"].append({"kind": r["kind"], "name": r["name"], "views": r["views"]})
    report = []
    for monday in sorted(weeks, reverse=True):
        cards = []
        for card in weeks[monday].values():
            card["lines"].sort(key=lambda l: (KIND_ORDER[l["kind"]], -l["views"], l["name"]))
            card["total"] = sum(l["views"] for l in card["lines"] if l["kind"] != CRAWLER)
            cards.append(card)
        cards.sort(key=lambda c: (-c["total"], c["title"]))
        report.append({"week_start": monday, "label": week_label(monday), "cards": cards})
    return report


def week_label(monday):
    year, week, _ = monday.isocalendar()
    return "%d-W%02d" % (year, week)


def daily_visitors(conn, limit=DAYS_REPORTED):
    """The last `limit` days with a count, newest first: distinct visitors and requests from crawlers and previews."""
    days = {}
    for r in conn.execute("SELECT day, kind, visitors FROM daily_counts ORDER BY day DESC LIMIT ?", (limit * 2,)):
        days.setdefault(r["day"], {VISITORS: 0, CRAWLERS: 0})[r["kind"]] = r["visitors"]
    return [{"day": day, "visitors": days[day][VISITORS], "crawlers": days[day][CRAWLERS]}
            for day in sorted(days, reverse=True)[:limit]]
