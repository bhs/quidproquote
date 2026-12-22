"""Reporter feedback: what a visitor sends from a card page or the front page, the maintainer's queue of it, and the
weekly report.

The numbers of views the weekly report shows are counted in views.py, the origins and daily visitors in origins.py,
and the summary that opens the report is worked out in report_summary.py. Nothing here sends an email or stores who
the sender was.
"""

import collections
import datetime
import threading
import time

from . import auth, db, origins, wording
from .views import week_start

KINDS = (("correction", "A correction"), ("request", "A request"), ("other", "Something else"))
AREAS = (("speaker_credit", "Speaker credit"), ("quote_text", "Quote text"), ("meeting_or_date", "Meeting or date"),
         ("money", "Money"), ("donor_page", "Donor page"), ("other", "Other"))
KIND_KEYS = tuple(k for k, _ in KINDS)
AREA_KEYS = tuple(k for k, _ in AREAS)
MESSAGE_MAX = 2000
ACTIONS = {"acted": "feedback-acted", "dismissed": "feedback-dismissed"}
GENERAL = "Front page (general)"

Field = collections.namedtuple("Field", "name label maxlen note")
# The form's optional fields.
OPTIONAL_FIELDS = (
    Field("outlet", "Your news outlet (optional)", 120, ""),
    Field("reply_method", "How should we reach you? (optional)", 200,
          "Only the site's maintainer sees this, and only to reply to you. It is never published."),
)


# --------------------------------------------------------------------------- checking and saving

def check(form):
    """The values to store from a submitted form, or (None, a sentence saying what to fix)."""
    kind = (form.get("kind") or "").strip()
    if kind not in KIND_KEYS:
        return None, "Choose what kind of feedback this is."
    message = (form.get("message") or "").strip()
    if not message:
        return None, "Write a message: say what is wrong, or what you would like to see."
    if len(message) > MESSAGE_MAX:
        return None, "The message is %d characters; the limit is %d." % (len(message), MESSAGE_MAX)
    area = None
    if kind == "correction":
        area = (form.get("area") or "").strip() or "other"
        if area not in AREA_KEYS:
            return None, "Choose what the correction is about."
    values = {"kind": kind, "area": area, "message": message}
    for f in OPTIONAL_FIELDS:
        value = " ".join((form.get(f.name) or "").split())
        if len(value) > f.maxlen:
            return None, "%s: at most %d characters." % (f.label, f.maxlen)
        values[f.name] = value
    return values, ""


def save(conn, pairing_id, values):
    cur = conn.execute("INSERT INTO feedback (pairing_id, kind, area, message, outlet, reply_method) "
                       "VALUES (?, ?, ?, ?, ?, ?)",
                       (pairing_id, values["kind"], values["area"], values["message"], values["outlet"],
                        values["reply_method"]))
    return cur.lastrowid


class RateLimit:
    """At most `limit` hits per key in any `window_s` seconds, counted in this process only."""

    def __init__(self, limit, window_s):
        self.limit, self.window_s = limit, window_s
        self.hits = {}
        self.lock = threading.Lock()

    def allow(self, key, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            recent = [t for t in self.hits.get(key, []) if now - t < self.window_s]
            ok = len(recent) < self.limit
            if ok:
                recent.append(now)
            self.hits[key] = recent
            if len(self.hits) > 1000:  # forget the keys that have gone quiet
                self.hits = {k: v for k, v in self.hits.items() if v and now - v[-1] < self.window_s}
            return ok

    def reset(self):
        with self.lock:
            self.hits = {}


PER_SENDER = RateLimit(5, 600)
OVERALL = RateLimit(200, 3600)


def allowed(sender):
    return PER_SENDER.allow(sender) and OVERALL.allow("all")


# --------------------------------------------------------------------------- the maintainer's queue

def new_entries(conn):
    return conn.execute("SELECT f.*, p.slug, p.card FROM feedback f LEFT JOIN pairings p ON p.id = f.pairing_id "
                        "WHERE f.status = 'new' ORDER BY f.created_at DESC, f.id DESC").fetchall()


def decided_entries(conn, limit=10):
    return conn.execute("SELECT f.*, p.slug, p.card FROM feedback f LEFT JOIN pairings p ON p.id = f.pairing_id "
                        "WHERE f.status <> 'new' ORDER BY f.decided_at DESC, f.id DESC LIMIT ?", (limit,)).fetchall()


def decide(conn, feedback_id, status):
    """Marks a new entry acted on or dismissed and writes the audit row, in the caller's write transaction.
    Returns (row, error): row is None when there is no such entry, error a sentence when nothing was changed."""
    row = conn.execute("SELECT * FROM feedback WHERE id = ?", (feedback_id,)).fetchone()
    if not row:
        return None, "No such feedback."
    if row["status"] != "new":
        return row, "This feedback was already marked %s." % row["status"]
    conn.execute("UPDATE feedback SET status = ?, decided_at = ? WHERE id = ?", (status, db.now(), feedback_id))
    db.audit(conn, auth.ACTOR, ACTIONS[status], row["pairing_id"], "feedback #%d (%s)" % (feedback_id, row["kind"]))
    return row, ""


# --------------------------------------------------------------------------- the weekly report

def iso_label(monday):
    year, week, _ = monday.isocalendar()
    return "%d-W%02d" % (year, week)


def weekly_report(conn):
    """For each ISO week (Monday to Sunday, UTC) with feedback or counted views, newest first: the entries by kind
    in total and per card (front-page feedback has no card) and the views per card where counted. The seed's demo
    feedback and the views of the cards it wrote are left out of every count."""
    titles = {r["id"]: (r["slug"], r["card"].get("title") or r["slug"])
              for r in conn.execute("SELECT id, slug, card FROM pairings")}
    seeded = {r["id"] for r in conn.execute("SELECT id FROM pairings WHERE source = ?", (origins.SEEDED,))}
    weeks = {}

    def cell(monday, pairing_id):
        week = weeks.setdefault(monday, {"cards": {}})
        return week["cards"].setdefault(pairing_id, {"counts": collections.Counter(), "views": None})

    for r in conn.execute("SELECT pairing_id, kind, created_at FROM feedback WHERE demo = 0"):
        cell(week_start(r["created_at"].date()), r["pairing_id"])["counts"][r["kind"]] += 1
    for r in conn.execute("SELECT pairing_id, week_start, views FROM page_views"):
        if r["pairing_id"] in seeded:
            continue
        cell(r["week_start"], r["pairing_id"])["views"] = r["views"]

    report = []
    for monday in sorted(weeks, reverse=True):
        totals, cards, views = collections.Counter(), [], 0
        for pairing_id, c in weeks[monday]["cards"].items():
            totals.update(c["counts"])
            views += c["views"] or 0
            slug, title = titles.get(pairing_id, (None, GENERAL if pairing_id is None else "%s %s" % (wording.current().Unit, pairing_id)))
            cards.append({"slug": slug, "title": title, "counts": c["counts"], "total": sum(c["counts"].values()),
                          "views": c["views"]})
        cards.sort(key=lambda c: (-c["total"], -(c["views"] or 0), c["title"]))
        report.append({"week_start": monday, "week_end": monday + datetime.timedelta(days=6),
                       "label": iso_label(monday), "totals": totals, "total": sum(totals.values()),
                       "views": views, "cards": cards})
    return report
