"""Fills an empty database with the surveyed sources, for a demo and for trying the site:

    python -m pairing_site.seed            # refuses a database that already holds pairings
    python -m pairing_site.seed --reset    # empties the data tables first

It loads the roster, donor families and donors' own statements (reference.ensure), the campaign finance rows
and the eleven caption transcripts of the survey, the five pairings the earlier hop showed (published, with the
quote re-read word for word from the transcript and the money by committee and filing), and, from the earlier
hop's hand readings of the same transcripts, passages waiting in the review queue and pairs dropped with their
reasons. Everything is read from files under discovery/; nothing is fetched and no model is called. Never run at
startup.
"""

import collections
import datetime
import json
import os
import sys

from . import coverage, db, pipeline, priorities, reference, sources, views

import build_map as bm  # noqa: E402
import ff_lib as ff  # noqa: E402
import fmap_lib as fl  # noqa: E402
import pairing_cards as pc  # noqa: E402

SEED_ACTOR = "seed"
DATA_TABLES = ("coverage_corrections", "audit_log", "progress", "dropped_pairs", "feedback", "page_views", "origin_counts", "daily_visitors",
               "daily_counts", "daily_salt", "pairings", "donor_priorities",
               "meetings", "source_data")


def _ffp(name):
    with open(os.path.join(sources.FFP_DATA, name), encoding="utf-8") as f:
        return json.load(f)


def _trim(tr, p, trim):
    """The reviewer's quote boundaries applied to a passage: a copy of it cut at the words named (looked for in
    the transcript, never altered)."""
    if not trim:
        return p
    doc = tr.doc
    lo = max(p["start"] - 3000, 0)
    window = doc.text[lo:p["start"] + 2500]
    b = window.find(trim["begin_at"]) if trim.get("begin_at") else p["start"] - lo
    if b < 0:
        raise ValueError("begin_at %r not found" % trim.get("begin_at"))
    e = len(window)
    if trim.get("end_at"):
        i = window.find(trim["end_at"], b)
        if i < 0:
            raise ValueError("end_at %r not found" % trim.get("end_at"))
        e = i + len(trim["end_at"])
    text = window[b:e].strip()
    pos = lo + b
    return dict(p, text=text, first_stamp=doc.stamp(pos), last_stamp=doc.stamp(pos + len(text) - 1))


def build():
    """Everything the seed writes, as plain data (no database)."""
    data = bm.load_all()
    snap, fams = data["snap"], data["fams"]
    snap["dataset"] = fl.DATASET_PAGE
    fam_by = {f["key"]: f for f in fams}
    today = datetime.date.today()

    meetings, transcripts = {}, {}
    for mid, m in data["meetings"].items():
        rows = fl.load_rows(sources.OFM_DATA, mid)
        meetings[mid] = {"id": mid, "body": m["body"], "meeting_date": datetime.date.fromisoformat(m["date"]),
                         "url": m["url"], "recording_url": pipeline.recording_url(mid, m["body"]),
                         "retrieved": datetime.date.fromisoformat(m["retrieved"]), "row_count": len(rows),
                         "captions": pipeline.captions_text(rows)}
        transcripts[mid] = pipeline.Transcript(meetings[mid])

    indep = bm.independent_for(data)
    pairs = bm.build_pairings(data, indep)
    for p in pairs:  # money with identical rows dropped and repeats listed, not counted
        p["money"] = pipeline.money_for_pair(snap, fams, p["pk"]["official"], p["pk"]["family"])
    cards = pc.build_cards(pairs, snap, fams)
    published = []
    shown = set()
    for p, card in zip(pairs, cards):
        mid = p["pk"]["meeting_id"]
        pipeline.extend_card(card, p, p["pk"]["speaker"]["text_support"], [[s, t] for s, t in p["cues"]],
                             meetings[mid]["recording_url"])
        shown.add((p["pk"]["official"], p["pk"]["family"], mid))
        published.append({"slug": p["pk"]["slug"], "candidate_key": None, "status": "approved", "source": "seed",
                          "official": p["pk"]["official"], "donor_key": p["pk"]["family"], "donor_name": p["family"]["name"],
                          "meeting_id": mid, "meeting_date": meetings[mid]["meeting_date"],
                          "first_stamp": p["quote"]["first_stamp"], "quote_text": p["quote"]["text"], "card": card,
                          "ai": None, "recording_url": meetings[mid]["recording_url"], "published_at": today,
                          "decision_note": "Shown by hand in the earlier hop; the wording was "
                                           "re-read from the transcript word for word, not checked against the recording."})

    subjects = {s["id"]: s for s in _ffp("subjects.json")["subjects"]}
    reported = {e["id"]: e for e in data["reported"]}
    reviews = _ffp("reviews.json")["reviews"]
    pending, dropped, skipped = [], [], collections.Counter()
    for r in reviews:
        mid_s, stamp, official, subject_id = r["id"].split("|")
        mid, subj = int(mid_s), subjects[subject_id]
        family = fam_by[subj["family"]]
        tr = transcripts.get(mid)
        found = None
        if tr:
            for reg in tr.regions:
                if reg["official"] != official:
                    continue
                for p in ff.candidate_passages(tr.doc, reg, subj):
                    if p["first_stamp"] == stamp:
                        found = (reg, p)
        if not found:
            skipped["passage not found again"] += 1
            continue
        reg, p = found
        doubt, why = ff.credit_tier(tr.doc, reg, p["start"])
        m = meetings[mid]
        ids = r.get("donor_statements") or subj["statements"][:2]
        if r["decision"] == "accept":
            if (official, family["key"], mid) in shown:
                skipped["already one of the five"] += 1
                continue
            if not all(i in data["prio"] for i in ids):
                skipped["donor words are reported by others, not its own"] += 1
                continue
            money = ff.pair_money(snap, official, family["key"])
            if not money["tied"]:
                skipped["no money through a committee tied to the official"] += 1
                continue
            p2 = _trim(tr, p, r.get("trim"))
            sts = [dict(data["prio"][i], url=data["prio"][i]["url"]) for i in ids]
            c = {"key": r["id"], "official": official, "family": family["key"], "meeting": m, "transcript": tr,
                 "passage": p2, "region": reg, "doubt": doubt, "why": why, "statement": sts[0], "statements": sts}
            record = {"stance": "no_position", "reason": r.get("in_common", "")}
            card, slug = pipeline.build_card(c, record, snap, fams, family, reading=(
                "Same subject, in a person's reading: " + r.get("in_common", ""), r.get("differs", "") + " (A person's reading.)"))
            pending.append({"slug": slug, "candidate_key": r["id"], "status": "pending", "source": "seed",
                            "official": official, "donor_key": family["key"], "donor_name": family["name"],
                            "meeting_id": mid, "meeting_date": m["meeting_date"], "first_stamp": p2["first_stamp"],
                            "quote_text": p2["text"], "card": card,
                            "ai": {"source": "the earlier hop's reading of this passage (data/reviews.json)",
                                   "decision": r["decision"], "reason": r.get("in_common", "")},
                            "recording_url": m["recording_url"], "published_at": None, "decision_note": ""})
        else:
            sid = ids[0]
            st = data["prio"].get(sid) or reported.get(sid)
            if not st:
                skipped["statement missing"] += 1
                continue
            loose = r["decision"] == "loose"
            dropped.append({"candidate_key": r["id"], "official": official, "donor_key": family["key"],
                            "donor_name": family["name"], "meeting_id": mid, "meeting_body": m["body"],
                            "meeting_date": m["meeting_date"], "first_stamp": p["first_stamp"],
                            "last_stamp": p["last_stamp"], "quote_text": p["text"],
                            "priority_text": st.get("text") or st.get("quote"), "priority_url": st["url"],
                            "reason_kind": "topic-only" if loose else "not-comparable",
                            "reason": ("Shares only the broad subject, no shared measure or position: " if loose
                                       else "Words in common by chance, or not the official's words: ") + r.get("note", ""),
                            "stage": "hand reading in the earlier hop", "model": ""})
    return {"data": data, "snap": snap, "meetings": list(meetings.values()), "published": published,
            "pending": pending, "dropped": dropped, "skipped": dict(skipped)}


def store_snapshot(conn, snap):
    for fam, rows in snap["family_rows"].items():
        reference.put_source(conn, "family_rows:" + fam, rows, datetime.date.fromisoformat(snap["retrieved"]))
    reference.put_source(conn, "independent", snap["independent"], datetime.date.fromisoformat(snap["retrieved"]))
    reference.put_source(conn, "filers_lookup", snap["filers_lookup"], datetime.date.fromisoformat(snap["retrieved"]))
    reference.put_source(conn, "meta", {"retrieved": snap["retrieved"], "data_loaded_at": snap["data_loaded_at"]},
                         datetime.date.fromisoformat(snap["retrieved"]))


DEMO_REPORT = {  # a made-up news report entry, so the priority list shows the badge and an edit's history at once
    "key": "demo-report-sf-chamber", "family": "sf-chamber", "url": "https://example.org/news/demo-report",
    "section": "", "page_date": "2026-10-02", "kind": priorities.NEWS, "outlet": "Example Daily",
    "whose_words": "reporter",
    "text": "Demo entry, not a real report: the outlet describes the chamber as backing a measure to fund transit service.",
}
DEMO_REPORT_BEFORE = "Demo entry, not a real report: the outlet describes the chamber as backing a transit measure."


def add_demo_report(conn):
    """One news-report priority, edited once, so the demo shows the badge, the edit link and the kept earlier wording."""
    fam = next(f for f in conn.execute("SELECT payload FROM source_data WHERE name = 'families'").fetchone()["payload"]["families"]
               if f["key"] == DEMO_REPORT["family"])
    row = dict(DEMO_REPORT, donor=fam["name"], retrieved=datetime.date.today())
    conn.execute(
        "INSERT INTO donor_priorities (key, family, donor, url, section, text, page_date, retrieved, kind, outlet, "
        "whose_words, added_by) VALUES (:key, :family, :donor, :url, :section, :text, :page_date, :retrieved, :kind, "
        ":outlet, :whose_words, 'seed')", row)
    before = dict(row, text=DEMO_REPORT_BEFORE, added_by="seed", added_at=str(db.now()))
    db.audit(conn, SEED_ACTOR, "priority edited", None, json.dumps({"key": row["key"], "before": before}, default=str))


DEMO_CORRECTION = {  # a made-up correction, so the coverage table shows the badge, the source link and the survey's value kept beneath
    "jurisdiction": "atherton", "column_name": "filing", "status": "partly_known",
    "value": "Demo entry, not a finding: the clerk's page lists filed statements as PDFs.",
    "source_url": "https://example.org/demo/atherton-filings", "note": "Written by the seed to show a correction.",
}


def add_demo_correction(conn):
    """One corrected coverage cell, with its audit row, over a cell the surveys left as 'not seen'."""
    row, cell = coverage.find_cell(coverage.load_survey(), DEMO_CORRECTION["jurisdiction"], DEMO_CORRECTION["column_name"])
    values = {k: DEMO_CORRECTION[k] for k in ("status", "value", "source_url", "note")}
    coverage.save_correction(conn, row, DEMO_CORRECTION["column_name"], cell, values, actor=SEED_ACTOR)


DEMO_FEEDBACK = (  # (card index or None for the front page, kind, area, message, outlet, reply method, status, weeks ago)
    (0, "correction", "speaker_credit", "The caption names Supervisor Walton just before this passage, but the voice on "
     "the recording sounds like the chair. Please check who is speaking.", "Mission Local", "reporter@example.org", "new", 0),
    (1, "correction", "money", "The Schedule A line for the second committee looks like a 24-hour report of the first "
     "one; please check it is not counted twice.", "", "", "new", 0),
    (None, "request", None, "Could the cards be filtered by committee as well as by official and donor?",
     "SF Standard", "Signal: @reporter.demo", "new", 0),
    (2, "correction", "quote_text", "The quote stops mid-sentence; the next clause changes its meaning.",
     "Bay Area Weekly", "reporter2@example.net", "acted", 1),
    (0, "correction", "donor_page", "The donor page link now redirects to the organisation's home page.", "", "",
     "acted", 1),
    (3, "other", None, "Thank you for showing the filing ids; they made checking quick.", "", "", "dismissed", 1),
    (None, "request", None, "Please add a way to be told when a new card is published.", "", "reporter3@example.org",
     "dismissed", 2),
    (1, "correction", "meeting_or_date", "The meeting date on the card is the committee's rescheduled date.",
     "Hoodline", "", "acted", 2),
)


def add_demo_feedback(conn, pairing_ids):
    """Reader feedback over three weeks (some still new, some acted on or dismissed with their log rows) and each
    card's weekly view tally, so the queue has something to show. Every entry is marked demo, and the cards are the
    seed's own, so the weekly report leaves all of it out of its counts; no origin or daily count is made up."""
    now = db.now()
    for idx, kind, area, message, outlet, reply, status, weeks_ago in DEMO_FEEDBACK:
        pid = pairing_ids[idx % len(pairing_ids)] if idx is not None else None
        at = now - datetime.timedelta(weeks=weeks_ago, hours=3 + len(message) % 7)
        cur = conn.execute(
            "INSERT INTO feedback (pairing_id, kind, area, message, outlet, reply_method, status, created_at, decided_at, "
            "demo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
            (pid, kind, area, message, outlet, reply, status, at, at + datetime.timedelta(hours=2) if status != "new" else None))
        if status != "new":
            db.audit(conn, SEED_ACTOR, "feedback-" + status, pid, "feedback #%d (%s)" % (cur.lastrowid, kind))
    monday = views.week_start(db.today())
    for i, pid in enumerate(pairing_ids):
        for weeks_ago in range(3):
            conn.execute("INSERT INTO page_views (pairing_id, week_start, views) VALUES (?, ?, ?)",
                         (pid, monday - datetime.timedelta(weeks=weeks_ago), 4 + (i * 7 + weeks_ago * 5) % 23))


def insert_pairing(conn, row):
    cur = conn.execute(
        "INSERT INTO pairings (slug, candidate_key, status, source, official, donor_key, donor_name, meeting_id, "
        "meeting_date, first_stamp, quote_text, card, ai, recording_url, published_at, decided_at, decision_note) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (row["slug"], row["candidate_key"], row["status"], row["source"], row["official"], row["donor_key"],
         row["donor_name"], row["meeting_id"], row["meeting_date"], row["first_stamp"], row["quote_text"],
         db.json_value(row["card"]), db.json_value(row["ai"]) if row["ai"] is not None else None,
         row["recording_url"], row["published_at"],
         db.now() if row["status"] != "pending" else None, row["decision_note"]))
    return cur.lastrowid


def run(reset=False):
    db.migrate()
    built = build()
    with db.session(write=True) as conn:
        if conn.execute("SELECT count(*) AS n FROM pairings").fetchone()["n"]:
            if not reset:
                print("The database already holds pairings; run with --reset to empty it first.", file=sys.stderr)
                return 1
        if reset:  # ids start again from 1: nothing is AUTOINCREMENT, so an emptied table reuses its keys
            for table in DATA_TABLES:
                conn.execute("DELETE FROM " + table)
        loaded = reference.ensure(conn)
        add_demo_report(conn)
        add_demo_correction(conn)
        store_snapshot(conn, built["snap"])
        for m in built["meetings"]:
            conn.execute(
                "INSERT INTO meetings (id, body, meeting_date, url, recording_url, retrieved, row_count, captions) "
                "VALUES (:id, :body, :meeting_date, :url, :recording_url, :retrieved, :row_count, "
                ":captions)", m)
        published_ids = []
        for row in built["published"]:
            pid = insert_pairing(conn, row)
            published_ids.append(pid)
            db.audit(conn, SEED_ACTOR, "published from the earlier hop's hand-shown set", pid,
                     "Quote re-read word for word from the transcript; not checked against the recording.")
        add_demo_feedback(conn, published_ids)
        for row in built["pending"]:
            insert_pairing(conn, row)
        for d in built["dropped"]:
            conn.execute(
                "INSERT INTO dropped_pairs (candidate_key, official, donor_key, donor_name, meeting_id, meeting_body, "
                "meeting_date, first_stamp, last_stamp, quote_text, priority_text, priority_url, reason_kind, reason, "
                "stage, model) VALUES (:candidate_key, :official, :donor_key, :donor_name, :meeting_id, "
                ":meeting_body, :meeting_date, :first_stamp, :last_stamp, :quote_text, "
                ":priority_text, :priority_url, :reason_kind, :reason, :stage, :model) "
                "ON CONFLICT DO NOTHING", d)
    print("Seeded: %d meetings with transcripts, %d published pairings, %d pairs waiting in the review queue, "
          "%d pairs dropped with reasons, 1 news-report priority edited once, 1 coverage cell corrected, %d demo feedback entries (marked demo, left out of the report's counts) and weekly card "
          "view tallies; loaded %s. Left out: %s." % (
              len(built["meetings"]), len(built["published"]), len(built["pending"]), len(built["dropped"]),
              len(DEMO_FEEDBACK), ", ".join(loaded) or "nothing new", built["skipped"] or "nothing"))
    return 0


if __name__ == "__main__":
    sys.exit(run(reset="--reset" in sys.argv[1:]))
