"""The pairing site: FastAPI with Jinja templates and HTMX.

Public:  /               approved pairings as cards, filterable by official or donor (a little JavaScript)
         /pairings/<slug>  one pairing at its own URL (another name for the unit moves the path and redirects this one)
         /status          the worker's summary as JSON
         /feedback        POST: a correction, request or comment, from a card page (tied to that card) or the front page
Sign-in: /login           the ADMIN_TOKEN sets a signed session cookie
Admin:   /review          pairings held for review: approve (needs the recording check ticked) or reject, inline through HTMX;
                          and pairings published automatically: mark verified (same recording check) or unpublish
         /review/dropped  pairings the AI filter dropped, with reasons
         /review/feedback  reader feedback: mark each entry acted on or dismissed; /review/feedback/weekly counts it by week
         /coverage        the 109 jurisdictions against what the surveys found, one cell per column; correct a cell with a source link
                          (/coverage/correct)
         /priority        add a donor's priority (own site or news report): the page is fetched and the pasted words must be on it
         /priority/<key>/edit  correct one: prefilled and checked against the page again; the old row goes to the log

Every automatic approval, approval, verification, rejection, sign-in, priority added or edited and coverage cell corrected is written to the audit log with its time and action.
"""

import contextlib
import datetime
import html
import json
import os
import time
import urllib.parse

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup

from . import auth, config, coverage, db, feedback, logs, origins, pipeline, priorities, sources, spotcheck, status, views, wording  # noqa: F401  (sources: discovery libraries on the path)

import pairing_cards as pc  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


DOUBT_ORDER = {"low": 0, "medium": 1, "high": 2}  # the queue lists the least doubtful speaker credit first


class LoginRequired(Exception):
    def __init__(self, next_path):
        self.next_path = next_path


def is_htmx(request):
    return request.headers.get("hx-request") == "true"


def local_path(path, default="/review"):
    """A redirect target on this site only."""
    return path if path.startswith("/") and not path.startswith("//") and "\\" not in path else default


def marked(text, terms):
    return Markup(pc.marked(text, terms or [], lambda t: html.escape(t, quote=True)))


def quoted(text):
    return pc.quoted(text)


def create_app():
    @contextlib.asynccontextmanager
    async def lifespan(app):
        config.admin_token()  # a site nobody can sign in to is a misconfiguration
        db.migrate()
        origins.purge_finished_days()
        yield

    app = FastAPI(title="Pairings", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(logs.RequestLogMiddleware)
    app.mount("/static", StaticFiles(directory=os.path.join(HERE, "static")), name="static")
    templates = Jinja2Templates(directory=os.path.join(HERE, "templates"))
    templates.env.filters["marked"] = marked
    templates.env.filters["quoted"] = quoted
    templates.env.filters["survey_file"] = coverage.survey_file
    templates.env.globals.update(NEWS_KIND=priorities.NEWS, WHOSE_WORDS=priorities.WHOSE_WORDS, glance=pipeline.glance,
                                 FEEDBACK_KINDS=feedback.KINDS, FEEDBACK_AREAS=feedback.AREAS,
                                 FEEDBACK_MESSAGE_MAX=feedback.MESSAGE_MAX, words=wording.current)

    def admin(request):
        try:
            return auth.session_ok(request.cookies.get(auth.COOKIE))
        except config.ConfigError:
            return False

    def render(request, name, status_code=200, **ctx):
        ctx.update(is_admin=admin(request), now=datetime.datetime.now(datetime.timezone.utc), W=wording.current())
        return templates.TemplateResponse(request, name, ctx, status_code=status_code)

    def require_admin(request):
        if not admin(request):
            raise LoginRequired(request.url.path)

    def same_origin(request):
        origin = request.headers.get("origin")
        if origin and urllib.parse.urlsplit(origin).netloc != request.headers.get("host", ""):
            raise HTTPException(403, "Cross-site request refused")

    @app.exception_handler(LoginRequired)
    def login_required(request, exc):
        if is_htmx(request):
            return HTMLResponse("Sign in again", status_code=401, headers={"HX-Redirect": "/login"})
        return RedirectResponse("/login?next=" + urllib.parse.quote(exc.next_path), status_code=303)

    # ------------------------------------------------------------------ public pages

    def feedback_context(request, form=None, error="", slug=""):
        """What the feedback form and its placement need: the optional fields offered, the values to show again, the
        error to show and the card the message is about (empty for the front page)."""
        placement = feedback.placement(request)
        return {"fb_fields": feedback.optional_fields(request), "fb_placement": placement,
                "fb_form": form or {}, "fb_error": error, "fb_slug": slug,
                "fb_title": feedback.card_title(slug) if placement.own_page else ""}

    def sender_of(request):
        """Who a request comes from: the last hop of X-Forwarded-For (added by the nearest proxy) or the connection's
        own address. The rate limit holds it in memory for its window and the visitor count only hashes it with the
        day's salt; it is never stored."""
        hop = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
        return hop or (request.client.host if request.client else "unknown")

    def count_visit(request, pairing=None):
        """Counts a reader's visit of the front page or a card page; the maintainer's own visits are never counted."""
        if admin(request) or origins.is_health_probe(request.headers.get("user-agent", "")):
            return
        try:
            origins.count_visit(request, sender_of(request), pairing)
        except Exception as exc:  # a visit that could not be counted never costs the reader the page
            logs.emit("error", "visit origin not counted", error=str(exc) or type(exc).__name__)

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request):
        with db.session() as conn:
            rows = conn.execute("SELECT id, slug, official, donor_name, card, published_at, recording_checked, "
                                "recording_checked_at FROM pairings WHERE status = 'approved' "
                                "ORDER BY published_at DESC, id").fetchall()
        response = render(request, "index.html", rows=rows,
                          officials=sorted({r["official"] for r in rows}), donors=sorted({r["donor_name"] for r in rows}),
                          **feedback_context(request))
        count_visit(request)
        return response

    def pairing_page(request: Request, slug: str):
        words = wording.current()
        with db.session() as conn:
            row = conn.execute("SELECT * FROM pairings WHERE slug = ?", (slug,)).fetchone()
        if not row or (row["status"] != "approved" and not admin(request)):
            raise HTTPException(404, "No such %s" % words.unit)
        response = render(request, "pairing.html", row=row, **feedback_context(request, slug=row["slug"]))
        if not admin(request):  # the maintainer's own visits are never counted
            try:
                views.weekly_tally_per_card(row["id"])
            except Exception as exc:  # a view that could not be counted never costs the reader the page
                logs.emit("error", "card view not counted", error=str(exc) or type(exc).__name__)
            count_visit(request, row)
        return response

    app.add_api_route("/%s/{slug}" % wording.current().path, pairing_page, methods=["GET"], response_class=HTMLResponse)

    @app.get("/status")
    def worker_status(request: Request):
        try:
            return JSONResponse(status.current())
        except Exception as exc:
            logs.emit("error", "status failed", error=str(exc))
            return JSONResponse({"error": "the database did not answer: %s" % exc}, status_code=503)

    # ------------------------------------------------------------------ reader feedback (public)

    @app.get("/feedback", response_class=HTMLResponse)
    def feedback_page(request: Request, card: str = ""):
        """The form on a page of its own, with the card's title above it. Where the form sits on the card page
        instead, this goes to that place."""
        slug = card.strip()[:200]
        if not feedback.placement(request).own_page:
            return RedirectResponse((wording.current().url(urllib.parse.quote(slug, safe="")) if slug else "/")
                                    + "#feedback", status_code=303)
        if slug and not feedback.card_title(slug):
            raise HTTPException(404, "No such %s" % wording.current().unit)
        return render(request, "feedback.html", **feedback_context(request, slug=slug))

    @app.post("/feedback", response_class=HTMLResponse)
    def feedback_submit(request: Request, kind: str = Form(""), area: str = Form(""), message: str = Form(""),
                        outlet: str = Form(""), reply_method: str = Form(""), pairing: str = Form(""),
                        website: str = Form("")):
        same_origin(request)
        slug = pairing.strip()[:200]
        thanks = RedirectResponse("/feedback/thanks" + ("?card=" + urllib.parse.quote(slug, safe="") if slug else ""),
                                  status_code=303)
        if website.strip():  # the hidden field only a program fills in: nothing is saved, and it is told nothing
            return thanks
        form = {"kind": kind, "area": area, "message": message, "outlet": outlet, "reply_method": reply_method}

        def refuse(error, status_code):
            return render(request, "feedback.html", status_code=status_code,
                          **feedback_context(request, form, error, slug))

        values, error = feedback.check(form, feedback.optional_fields(request))
        if error:  # a message that would not be saved anyway costs nothing, so it does not count against the limit
            return refuse(error, 422)
        if not feedback.allowed(sender_of(request)):
            return refuse("Too many messages from here just now. Please try again in a few minutes.", 429)
        with db.session(write=True) as conn:
            pairing_id = None
            if slug:
                row = conn.execute("SELECT id FROM pairings WHERE slug = ? AND status = 'approved'", (slug,)).fetchone()
                if not row:
                    return refuse("That %s is not available, so the message was not saved." % wording.current().unit, 422)
                pairing_id = row["id"]
            feedback.save(conn, pairing_id, values)
        return thanks

    @app.get("/feedback/thanks", response_class=HTMLResponse)
    def feedback_thanks(request: Request, card: str = ""):
        return render(request, "feedback_thanks.html", slug=urllib.parse.quote(card[:200], safe=""))

    # ------------------------------------------------------------------ sign-in

    @app.get("/login", response_class=HTMLResponse)
    def login_page(request: Request, next: str = "/review"):
        return render(request, "login.html", next=local_path(next), error="")

    @app.post("/login")
    def login(request: Request, token: str = Form(""), next: str = Form("/review")):
        same_origin(request)
        if not auth.token_ok(token):
            time.sleep(0.5)
            return render(request, "login.html", status_code=401, next=local_path(next),
                          error="That token is not right.")
        with db.session(write=True) as conn:
            db.audit(conn, auth.ACTOR, "signed in")
        response = RedirectResponse(local_path(next), status_code=303)
        secure = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
        response.set_cookie(auth.COOKIE, auth.make_session(), max_age=auth.TTL_S, httponly=True, samesite="lax",
                            secure=secure, path="/")
        return response

    @app.post("/logout")
    def logout(request: Request):
        same_origin(request)
        response = RedirectResponse("/", status_code=303)
        response.delete_cookie(auth.COOKIE, path="/")
        return response

    # ------------------------------------------------------------------ the review queue

    def queue_context(conn):
        pending = conn.execute("SELECT * FROM pairings WHERE status = 'pending' ORDER BY meeting_date DESC, id").fetchall()
        pending.sort(key=lambda r: DOUBT_ORDER.get(r["card"].get("speaker_credit", {}).get("doubt"), len(DOUBT_ORDER)))  # stable
        decided = conn.execute("SELECT id, slug, official, donor_name, status, decided_at, decision_note FROM pairings "
                               "WHERE status <> 'pending' AND source <> 'seed' ORDER BY decided_at DESC LIMIT 10").fetchall()
        log = conn.execute("SELECT a.at, a.actor, a.action, a.detail, a.pairing_id, p.slug FROM audit_log a "
                           "LEFT JOIN pairings p ON p.id = a.pairing_id ORDER BY a.id DESC LIMIT 30").fetchall()
        unverified = conn.execute("SELECT * FROM pairings WHERE status = 'approved' AND recording_checked = 0 "
                                  "ORDER BY published_at DESC, id").fetchall()
        dropped = conn.execute("SELECT count(*) AS n FROM dropped_pairs").fetchone()["n"]
        return {"pending": pending, "unverified": unverified, "decided": decided, "log": log,
                "dropped_count": dropped}

    @app.get("/review", response_class=HTMLResponse)
    def review(request: Request, done: str = "", error: str = ""):
        require_admin(request)
        with db.session() as conn:
            ctx = queue_context(conn)
        return render(request, "review.html", done=done, error=error, **ctx)

    def decide(request, pairing_id, action, checked, note):
        """Records a decision: approve a held pairing, verify a published pairing against the recording, or reject
        (which also unpublishes). Returns (row, error): error is a sentence when nothing was changed. The write lock
        is held from the read of the row to the audit entry, so two decisions on one pairing cannot both apply."""
        unit = wording.current().unit
        with db.session(write=True) as conn:
            row = conn.execute("SELECT * FROM pairings WHERE id = ?", (pairing_id,)).fetchone()
            if not row:
                raise HTTPException(404, "No such %s" % unit)
            if action == "verify":
                if row["status"] != "approved":
                    return row, "Only a published %s can be marked verified; this %s is %s." % (unit, unit, row["status"])
                if row["recording_checked"]:
                    return row, "This %s was already verified against the recording." % unit
            elif action == "reject" and row["status"] == "approved":
                pass  # unpublishes a pairing that was published
            elif row["status"] != "pending":
                return row, "This %s was already %s." % (unit, row["status"])
            if action in ("approve", "verify"):
                if not checked:
                    return row, "Tick the recording check first: play the recording at the transcript time and confirm the words."
                failed = spotcheck.problems(conn, row)
                if failed:
                    reason = "Not approved: the %s's quote does not match the stored transcript (%s)." % (unit, "; ".join(failed))
                    db.audit(conn, auth.ACTOR, "approval blocked by the spot check", pairing_id, "; ".join(failed))
                    return row, reason
                stamp = db.now()
                conn.execute("UPDATE pairings SET status = 'approved', recording_checked = 1, "
                             "recording_checked_at = ?, published_at = coalesce(published_at, ?), decided_at = ?, "
                             "decision_note = ? WHERE id = ?", (stamp, db.today(), stamp, note, pairing_id))
                db.audit(conn, auth.ACTOR, "verified" if action == "verify" else "approved", pairing_id,
                         "recording checked at transcript time %s" % row["first_stamp"] + ("; " + note if note else ""))
            else:
                conn.execute("UPDATE pairings SET status = 'rejected', decided_at = ?, decision_note = ? WHERE id = ?",
                             (db.now(), note, pairing_id))
                db.audit(conn, auth.ACTOR, "rejected" if row["status"] == "pending" else "unpublished", pairing_id, note)
            return conn.execute("SELECT * FROM pairings WHERE id = ?", (pairing_id,)).fetchone(), ""

    def decision_response(request, row, error):
        if is_htmx(request):
            if error:
                template = "_queue_item.html" if row["status"] == "pending" else "_published_item.html"
                return render(request, template, row=row, card=row["card"], error=error)
            return render(request, "_decided.html", row=row)
        if error:
            return RedirectResponse("/review?error=" + urllib.parse.quote(error), status_code=303)
        return RedirectResponse("/review?done=" + urllib.parse.quote("%s: %s" % (row["status"], row["slug"])),
                                status_code=303)

    @app.post("/review/{pairing_id}/approve")
    def approve(request: Request, pairing_id: int, recording_checked: str = Form(""), note: str = Form("")):
        require_admin(request)
        same_origin(request)
        row, error = decide(request, pairing_id, "approve", recording_checked == "on", note.strip()[:500])
        return decision_response(request, row, error)

    @app.post("/review/{pairing_id}/verify")
    def verify(request: Request, pairing_id: int, recording_checked: str = Form(""), note: str = Form("")):
        require_admin(request)
        same_origin(request)
        row, error = decide(request, pairing_id, "verify", recording_checked == "on", note.strip()[:500])
        return decision_response(request, row, error)

    @app.post("/review/{pairing_id}/reject")
    def reject(request: Request, pairing_id: int, note: str = Form("")):
        require_admin(request)
        same_origin(request)
        row, error = decide(request, pairing_id, "reject", False, note.strip()[:500])
        return decision_response(request, row, error)

    @app.get("/review/dropped", response_class=HTMLResponse)
    def dropped(request: Request):
        require_admin(request)
        with db.session() as conn:
            rows = conn.execute("SELECT * FROM dropped_pairs ORDER BY reason_kind, meeting_date DESC, id").fetchall()
        return render(request, "dropped.html", rows=rows)

    # ------------------------------------------------------------------ the feedback queue and weekly report

    @app.get("/review/feedback", response_class=HTMLResponse)
    def feedback_queue(request: Request, done: str = "", error: str = ""):
        require_admin(request)
        with db.session() as conn:
            entries, decided = feedback.new_entries(conn), feedback.decided_entries(conn)
        return render(request, "feedback_queue.html", entries=entries, decided=decided, done=done, error=error,
                      kind_labels=dict(feedback.KINDS), area_labels=dict(feedback.AREAS),
                      show_outlet=feedback.outlet_field(request) is not None,
                      show_reply=feedback.reply_method_field(request) is not None)

    def feedback_decision(request, feedback_id, status):
        require_admin(request)
        same_origin(request)
        with db.session(write=True) as conn:
            row, error = feedback.decide(conn, feedback_id, status)
        if row is None:
            raise HTTPException(404, "No such feedback")
        if error:
            return RedirectResponse("/review/feedback?error=" + urllib.parse.quote(error), status_code=303)
        return RedirectResponse("/review/feedback?done=" + urllib.parse.quote("%s: feedback #%d" % (status, feedback_id)),
                                status_code=303)

    @app.post("/review/feedback/{feedback_id}/acted")
    def feedback_acted(request: Request, feedback_id: int):
        return feedback_decision(request, feedback_id, "acted")

    @app.post("/review/feedback/{feedback_id}/dismissed")
    def feedback_dismissed(request: Request, feedback_id: int):
        return feedback_decision(request, feedback_id, "dismissed")

    @app.get("/review/feedback/weekly", response_class=HTMLResponse)
    def feedback_weekly(request: Request):
        require_admin(request)
        with db.session() as conn:
            weeks = feedback.weekly_report(conn)
            origin_weeks, days = origins.weekly_origins(conn), origins.daily_visitors(conn)
        layout = feedback.report_layout(request)
        extra = layout.context(weeks, origin_weeks, days) if layout.context else {}
        return render(request, "feedback_weekly.html", weeks=weeks, kinds=feedback.KINDS, layout_data=extra,
                      layout=layout, origin_weeks=origin_weeks, days=days,
                      none_label=origins.none_sent_line(), crawler_label=origins.crawlers_own_line())

    # ------------------------------------------------------------------ the jurisdiction coverage table

    @app.get("/coverage", response_class=HTMLResponse)
    def coverage_page(request: Request, done: str = "", error: str = ""):
        require_admin(request)
        cell_style, ordering, fixing = coverage.unknown_cells(request), coverage.row_order(request), coverage.correcting(request)
        with db.session() as conn:
            fixes = coverage.corrections(conn) if fixing.enabled else {}
        survey = coverage.load_survey()
        return render(request, "coverage.html", rows=coverage.table(survey, fixes, ordering), columns=coverage.COLUMNS,
                      cell_style=cell_style, ordering=ordering, fixing=fixing, status_labels=coverage.STATUS_LABELS,
                      status_meaning=coverage.STATUS_MEANING, status_rank=coverage.STATUS_RANK, unmatched=survey["unmatched"],
                      sources=survey["sources"], done=done, error=error)

    def correction_target(request, key, column):
        """The cell to correct (its row, the survey's cell) or a 404; also refuses when corrections are switched off."""
        if not coverage.correcting(request).enabled:
            raise HTTPException(404, "Cells cannot be corrected")
        row, cell = coverage.find_cell(coverage.load_survey(), key, column)
        if not row:
            raise HTTPException(404, "No such cell")
        return row, cell

    def correction_page(request, row, column, cell, form, error="", status_code=200):
        with db.session() as conn:
            current = coverage.corrections(conn).get((row["key"], column))
        return render(request, "coverage_correct.html", status_code=status_code, row=row, column=column,
                      column_label=dict(coverage.COLUMNS)[column], cell=cell, current=current, form=form, error=error,
                      status_labels=coverage.STATUS_LABELS, correctable=coverage.CORRECTABLE)

    @app.get("/coverage/correct", response_class=HTMLResponse)
    def coverage_correct_page(request: Request, row: str = "", column: str = ""):
        require_admin(request)
        found, cell = correction_target(request, row, column)
        with db.session() as conn:
            current = coverage.corrections(conn).get((found["key"], column))
        form = {"status": current["status"], "value": current["value"], "source_url": current["source_url"],
                "note": current["note"]} if current else {"status": coverage.KNOWN}
        return correction_page(request, found, column, cell, form)

    @app.post("/coverage/correct", response_class=HTMLResponse)
    def coverage_correct_save(request: Request, row: str = Form(""), column: str = Form(""), status: str = Form(""),
                              value: str = Form(""), source_url: str = Form(""), note: str = Form("")):
        require_admin(request)
        same_origin(request)
        found, cell = correction_target(request, row, column)
        form = {"status": status, "value": value, "source_url": source_url, "note": note}
        values, error = coverage.check_correction(form)
        if error:
            return correction_page(request, found, column, cell, form, error, 422)
        with db.session(write=True) as conn:
            coverage.save_correction(conn, found, column, cell, values)
        return RedirectResponse("/coverage?done=" + urllib.parse.quote("%s, %s corrected" % (
            found["name"], dict(coverage.COLUMNS)[column])) + "#row-" + found["key"], status_code=303)

    @app.post("/coverage/correct/remove")
    def coverage_correct_remove(request: Request, row: str = Form(""), column: str = Form("")):
        require_admin(request)
        same_origin(request)
        found, cell = correction_target(request, row, column)
        with db.session(write=True) as conn:
            removed = coverage.remove_correction(conn, found, column, cell)
        message = "%s, %s: the survey's value shows again" % (found["name"], dict(coverage.COLUMNS)[column]) if removed \
            else "%s, %s had no correction" % (found["name"], dict(coverage.COLUMNS)[column])
        return RedirectResponse("/coverage?done=" + urllib.parse.quote(message) + "#row-" + found["key"], status_code=303)

    # ------------------------------------------------------------------ the priority form

    def priority_context(conn):
        fams = conn.execute("SELECT payload FROM source_data WHERE name = 'families'").fetchone()
        rows = conn.execute("SELECT * FROM donor_priorities ORDER BY added_at DESC, id DESC LIMIT 12").fetchall()
        edits = {r["k"]: r["n"] for r in conn.execute(
            "SELECT json_extract(detail, '$.key') AS k, count(*) AS n FROM audit_log "
            "WHERE action = 'priority edited' GROUP BY k")}
        return {"families": fams["payload"]["families"] if fams else [], "recent": rows, "edits": edits,
                "whose_words": priorities.WHOSE_WORDS, "editing": None, "earlier": []}

    def form_of(row):
        news = row["kind"] == priorities.NEWS
        return {"family": row["family"], "url": row["url"], "words": row["text"], "section": row["section"],
                "page_date": row["page_date"], "source_type": priorities.NEWS if news else priorities.OWN_SITE,
                "outlet": row["outlet"], "whose_words": row["whose_words"]}

    def earlier_versions(conn, key):
        """The superseded versions of one priority, newest first: each edit wrote the row as it was before."""
        out = []
        for r in conn.execute("SELECT at, detail FROM audit_log WHERE action = 'priority edited' "
                              "AND json_extract(detail, '$.key') = ? ORDER BY id DESC", (key,)):
            out.append(dict(json.loads(r["detail"])["before"], replaced_at=r["at"]))
        return out

    @app.get("/priority", response_class=HTMLResponse)
    def priority_page(request: Request, edited: str = ""):
        require_admin(request)
        with db.session() as conn:
            return render(request, "priority.html", form={"source_type": priorities.OWN_SITE}, error="",
                          saved=None, edited=edited, **priority_context(conn))

    def get_priority(conn, key):
        row = conn.execute("SELECT * FROM donor_priorities WHERE key = ?", (key,)).fetchone()
        if not row:
            raise HTTPException(404, "No such priority")
        return row

    def priority_submit(request, form, key=None):
        """Checks the form and saves it: a new row, or (key given) an update of that row after writing the old row in
        full to the audit log. The page is fetched before the write lock is taken. Returns the page to show."""
        with db.session() as conn:
            ctx = priority_context(conn)
            if key:
                ctx["editing"] = get_priority(conn, key)
                ctx["earlier"] = earlier_versions(conn, key)
        fam = next((f for f in ctx["families"] if f["key"] == form["family"]), None)
        error, saved = "", None
        try:
            if not fam:
                raise priorities.PriorityError("Choose the donor this priority belongs to.")
            src = priorities.check_source(form["source_type"], form["outlet"], form["whose_words"], form["page_date"])
            found = priorities.verify(form["url"], form["words"])
            section = form["section"].strip()[:200]
            if key:
                with db.session(write=True) as conn:
                    old = get_priority(conn, key)
                    kind = old["kind"] if src["kind"] == priorities.OWN_KIND and old["kind"] != priorities.NEWS else src["kind"]
                    db.audit(conn, auth.ACTOR, "priority edited", None,
                             json.dumps({"key": key, "before": old}, default=str, ensure_ascii=False))
                    conn.execute(
                        "UPDATE donor_priorities SET family = ?, donor = ?, url = ?, section = ?, text = ?, page_date = ?, "
                        "retrieved = ?, kind = ?, outlet = ?, whose_words = ? WHERE key = ?",
                        (form["family"], fam["name"], found["url"], section, found["text"], src["page_date"],
                         found["retrieved"], kind, src["outlet"], src["whose_words"], key))
                return RedirectResponse("/priority?edited=" + urllib.parse.quote(key), status_code=303)
            new_key = "form-%s-%s" % (form["family"], time.time_ns())
            with db.session(write=True) as conn:
                conn.execute(
                    "INSERT INTO donor_priorities (key, family, donor, url, section, text, page_date, retrieved, kind, "
                    "outlet, whose_words, added_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (new_key, form["family"], fam["name"], found["url"], section, found["text"], src["page_date"],
                     found["retrieved"], src["kind"], src["outlet"], src["whose_words"], auth.ACTOR))
                db.audit(conn, auth.ACTOR, "priority added", None,
                         "%s%s: %s (words found verbatim on the page; retrieved %s)" % (
                             fam["name"], " [news report: %s]" % src["outlet"] if src["outlet"] else "",
                             found["url"], found["retrieved"]))
                ctx = priority_context(conn)
            saved, form = found, {"source_type": form["source_type"]}
        except priorities.PriorityError as exc:
            error = str(exc)
        return render(request, "priority.html", status_code=422 if error else 200, form=form, error=error,
                      saved=saved, edited="", **ctx)

    def priority_form(family, url, words, section, page_date, source_type, outlet, whose_words):
        return {"family": family, "url": url, "words": words, "section": section, "page_date": page_date,
                "source_type": source_type, "outlet": outlet, "whose_words": whose_words}

    @app.post("/priority", response_class=HTMLResponse)
    def priority_save(request: Request, family: str = Form(""), url: str = Form(""), words: str = Form(""),
                      section: str = Form(""), page_date: str = Form(""), source_type: str = Form(priorities.OWN_SITE),
                      outlet: str = Form(""), whose_words: str = Form("")):
        require_admin(request)
        same_origin(request)
        return priority_submit(request, priority_form(family, url, words, section, page_date, source_type, outlet,
                                                      whose_words))

    @app.get("/priority/{key}/edit", response_class=HTMLResponse)
    def priority_edit_page(request: Request, key: str):
        require_admin(request)
        with db.session() as conn:
            ctx = priority_context(conn)
            ctx["editing"] = row = get_priority(conn, key)
            ctx["earlier"] = earlier_versions(conn, key)
        return render(request, "priority.html", form=form_of(row), error="", saved=None, edited="", **ctx)

    @app.post("/priority/{key}/edit", response_class=HTMLResponse)
    def priority_edit_save(request: Request, key: str, family: str = Form(""), url: str = Form(""),
                           words: str = Form(""), section: str = Form(""), page_date: str = Form(""),
                           source_type: str = Form(priorities.OWN_SITE), outlet: str = Form(""),
                           whose_words: str = Form("")):
        require_admin(request)
        same_origin(request)
        return priority_submit(request, priority_form(family, url, words, section, page_date, source_type, outlet,
                                                      whose_words), key)

    return app


app = create_app()
