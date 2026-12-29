"""What the worker has done and will do next, as one JSON-ready summary read from the database. The worker
serves it at /, and the site serves it at /status."""

import datetime

from . import config, db, wording


def _iso(value):
    return value.isoformat(timespec="seconds") if value else None


def service_name(words=None):
    return "%s worker" % (words or wording.current()).unit


def summary(conn, now=None, words=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    words = words or wording.current()
    state = conn.execute("SELECT * FROM worker_state WHERE id = 1").fetchone() or {}
    run_id = state.get("last_run_id")
    steps = []
    if run_id:
        steps = conn.execute("SELECT step, status, detail, counts, started_at, finished_at FROM progress "
                             "WHERE run_id = ? ORDER BY id", (run_id,)).fetchall()
    running = [s for s in steps if s["status"] == "running"]
    failed = [s for s in steps if s["status"] == "error"]
    last_run = None
    if steps:
        last_run = {
            "run_id": run_id, "started_at": _iso(min(s["started_at"] for s in steps)),
            "finished_at": None if running else _iso(max(s["finished_at"] or s["started_at"] for s in steps)),
            "status": "running" if running else ("finished with errors" if failed else "finished"),
            "steps": [{"step": s["step"], "status": s["status"], "detail": s["detail"], "counts": s["counts"]}
                      for s in steps]}
    counts = {}
    for row in conn.execute("SELECT status, count(*) AS n FROM pairings GROUP BY status"):
        counts["pairings_" + row["status"]] = row["n"]
    for key, sql in (("meetings_stored", "SELECT count(*) AS n FROM meetings"),
                     ("news_articles_stored", "SELECT count(*) AS n FROM news_articles"),
                     ("dropped_pairs_kept_with_reasons", "SELECT count(*) AS n FROM dropped_pairs"),
                     ("donor_statements", "SELECT count(*) AS n FROM donor_priorities"),
                     ("approvals_logged", "SELECT count(*) AS n FROM audit_log")):
        counts[key] = conn.execute(sql).fetchone()["n"]
    nxt = state.get("next_run_at")
    kept = ("holds the rest for a person's review" if config.publish_pairs() == "hold" else
            "publishes the rest at once labelled as not reviewed by a person, holding low-confidence ones for review")
    return {
        "service": service_name(words),
        "now": _iso(now),
        "does": ("Once a day, slowly: fetches new Board and committee transcripts from the city's video host, the "
                 "officials' campaign filings from DataSF and news articles that name an official from Newsdata.io, "
                 "shortlists passages of the transcripts and officials' quotations in the news that touch a donor's stated priority, asks the AI filter to "
                 "drop %s that share only topic words without taking the donor's side, or take opposing positions (kept with reasons), and %s." % (
                     words.units, kept)),
        "last_run": last_run,
        "next_run_at": _iso(nxt),
        "next_run_in_seconds": max(0, int((nxt - now).total_seconds())) if nxt else None,
        "next": ("a run of the steps meetings, money, news, shortlist, filter" if nxt else "waiting for the worker to schedule its first run"),
        "last_error": state.get("last_error") or None,
        "counts": counts,
    }


def current():
    with db.session() as conn:
        return summary(conn, words=wording.current())
