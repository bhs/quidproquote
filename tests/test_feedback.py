"""Reporter feedback: saving, the card link, the admin-only queue and its audit rows, the honeypot, the rate limit,
the weekly counts and the view tally, the origin and daily visitor counts and the report's layout of them. Each option of the form's switches is also called directly, so this passes
whichever option the environment chooses."""

import contextlib
import datetime
import os
import tempfile
import unittest
from unittest import mock

from fastapi.testclient import TestClient

from pairing_site import app as app_module, db, feedback, origins, traits, views, wording

from helpers import temp_database
from test_db import insert_pairing, pairing_row
from test_site import SiteCase


class FeedbackCase(SiteCase):
    def setUp(self):
        feedback.PER_SENDER.reset()
        feedback.OVERALL.reset()
        self.anon = TestClient(self.client.app, follow_redirects=False)
        self.admin = TestClient(self.client.app, follow_redirects=False)
        self.assertEqual(self.admin.post("/login", data={"token": "tok-123", "next": "/review"}).status_code, 303)

    def card(self):
        with db.session() as conn:
            return dict(conn.execute("SELECT id, slug FROM pairings WHERE status = 'approved' ORDER BY id LIMIT 1").fetchone())

    def latest(self):
        with db.session() as conn:
            return conn.execute("SELECT * FROM feedback ORDER BY id DESC LIMIT 1").fetchone()

    def count(self):
        with db.session() as conn:
            return conn.execute("SELECT count(*) AS n FROM feedback").fetchone()["n"]

    def send(self, client=None, **data):
        form = {"kind": "correction", "area": "money", "message": "The second line is wrong."}
        form.update(data)
        return (client or self.anon).post("/feedback", data=form)

    def placement(self):
        return feedback.placement(None)

    def offered(self, name):
        return any(f.name == name for f in feedback.optional_fields(None))


class Capture(FeedbackCase):
    def test_a_card_page_submission_is_saved_with_its_card(self):
        card = self.card()
        res = self.send(pairing=card["slug"], outlet="Mission Local", reply_method="reporter@example.org")
        self.assertEqual(res.status_code, 303)
        self.assertEqual(res.headers["location"], "/feedback/thanks?card=" + card["slug"])
        row = self.latest()
        self.assertEqual((row["pairing_id"], row["kind"], row["area"], row["status"]),
                         (card["id"], "correction", "money", "new"))
        self.assertEqual(row["message"], "The second line is wrong.")
        self.assertEqual(row["outlet"], "Mission Local" if self.offered("outlet") else "")
        self.assertEqual(row["reply_method"], "reporter@example.org" if self.offered("reply_method") else "")

    def test_a_front_page_submission_has_no_card(self):
        res = self.send(kind="request", area="", message="Add a committee filter.")
        self.assertEqual(res.status_code, 303)
        row = self.latest()
        self.assertEqual((row["pairing_id"], row["kind"], row["area"]), (None, "request", None))
        self.assertIn("Thank you", self.anon.get(res.headers["location"]).text)

    def test_a_correction_without_an_area_is_filed_under_other(self):
        self.send(area="")
        self.assertEqual(self.latest()["area"], "other")

    def test_invalid_input_is_refused_and_nothing_is_saved(self):
        before = self.count()
        for data in ({"message": "   "}, {"kind": "praise"}, {"area": "weather"},
                     {"message": "x" * (feedback.MESSAGE_MAX + 1)}, {"pairing": "no-such-card"}):
            self.assertEqual(self.send(**data).status_code, 422, data)
        res = self.send(message="")
        self.assertEqual(res.status_code, 422)
        self.assertIn("Write a message", res.text)
        self.assertIn('name="message"', res.text)  # the form is shown again
        self.assertEqual(self.count(), before)

    def test_a_pending_card_takes_no_feedback(self):
        with db.session() as conn:
            slug = conn.execute("SELECT slug FROM pairings WHERE status = 'pending' LIMIT 1").fetchone()["slug"]
        before = self.count()
        self.assertEqual(self.send(pairing=slug).status_code, 422)
        self.assertEqual(self.count(), before)

    def test_the_forms_are_on_the_card_page_and_the_front_page(self):
        card = self.card()
        page = self.anon.get(wording.current().url(card["slug"])).text
        placement = self.placement()
        needles = ("Send a correction or comment", 'action="/feedback"', 'name="pairing" value="%s"' % card["slug"],
                   'name="website"', '<option value="speaker_credit">Speaker credit', '<option value="donor_page">Donor page')
        for needle in needles:
            self.assertEqual(needle in page, not placement.own_page, needle)
        front = self.anon.get("/").text
        link = "/feedback?card=" + card["slug"] if placement.own_page else wording.current().url(card["slug"]) + "#feedback"
        self.assertIn('href="%s"' % link, front)
        self.assertEqual(front.count('action="/feedback"'), 1)
        self.assertNotIn('name="pairing"', front)

    def test_the_card_page_form_is_closed_or_open_as_placed(self):
        page = self.anon.get(wording.current().url(self.card()["slug"])).text
        self.assertEqual('<details class="feedback" id="feedback">' in page, self.placement().page == "_feedback_collapsed.html")

    def test_the_feedback_page_is_the_form_with_the_card_title_or_goes_to_where_the_form_sits(self):
        card = self.card()
        res = self.anon.get("/feedback?card=" + card["slug"])
        if self.placement().own_page:
            self.assertEqual(res.status_code, 200)
            self.assertIn('name="pairing" value="%s"' % card["slug"], res.text)
            self.assertIn('About the %s: <a href="%s">' % (wording.current().unit, wording.current().url(card["slug"])), res.text)
            self.assertEqual(self.anon.get("/feedback?card=no-such-card").status_code, 404)
            res = self.send(pairing=card["slug"], message="")  # an error shows the form again, still with the title
            self.assertIn("About the %s:" % wording.current().unit, res.text)
            self.assertEqual(self.anon.get("/feedback").status_code, 200)
        else:
            self.assertEqual((res.status_code, res.headers["location"]), (303, wording.current().url(card["slug"]) + "#feedback"))
            self.assertEqual(self.anon.get("/feedback").headers["location"], "/#feedback")

    def test_a_reply_method_on_the_form_says_only_the_maintainer_sees_it(self):
        page = self.anon.get("/").text
        self.assertEqual("Only the site&#39;s maintainer sees this" in page, self.offered("reply_method"))
        self.assertEqual('name="outlet"' in page, self.offered("outlet"))


class OptionCode(unittest.TestCase):
    def test_each_option_of_the_form_switches(self):
        self.assertEqual(feedback.collapsed_under_the_card(), feedback.Placement("_feedback_collapsed.html", "_feedback_list_link.html"))
        separate = feedback.separate_feedback_page()
        self.assertEqual((separate.page, separate.list_link, separate.own_page),
                         ("", "_feedback_list_link_page.html", True))
        self.assertEqual(feedback.outlet_on().name, "outlet")
        self.assertIsNone(feedback.outlet_off())
        self.assertEqual(feedback.reply_method_on().name, "reply_method")
        self.assertIn("maintainer", feedback.reply_method_on().note)
        self.assertIsNone(feedback.reply_method_off())

    def test_check_keeps_only_the_fields_offered(self):
        form = {"kind": "other", "area": "money", "message": " Hello ", "outlet": " The  Chronicle ", "reply_method": "phone"}
        both, error = feedback.check(form, [feedback.outlet_on(), feedback.reply_method_on()])
        self.assertEqual(error, "")
        self.assertEqual(both, {"kind": "other", "area": None, "message": "Hello", "outlet": "The Chronicle",
                                "reply_method": "phone"})
        none, error = feedback.check(form, [])
        self.assertEqual((none["outlet"], none["reply_method"]), ("", ""))
        _, error = feedback.check(dict(form, outlet="x" * 121), [feedback.outlet_on()])
        self.assertIn("at most 120", error)

    def test_the_rate_limit_counts_per_sender_in_a_window(self):
        limit = feedback.RateLimit(2, 60)
        self.assertEqual([limit.allow("a", now=t) for t in (0, 1, 2)], [True, True, False])
        self.assertTrue(limit.allow("b", now=2))
        self.assertTrue(limit.allow("a", now=61))


class Abuse(FeedbackCase):
    def test_the_honeypot_saves_nothing(self):
        before = self.count()
        res = self.send(website="https://spam.example.com")
        self.assertEqual(res.status_code, 303)
        self.assertEqual(self.count(), before)

    def test_too_many_messages_from_one_sender_are_refused(self):
        before = self.count()
        codes = [self.send(message="Message %d" % i).status_code for i in range(7)]
        self.assertEqual(codes, [303] * 5 + [429] * 2)
        self.assertEqual(self.count(), before + 5)

    def test_a_cross_site_post_is_refused(self):
        before = self.count()
        res = self.anon.post("/feedback", data={"kind": "other", "message": "hi"}, headers={"Origin": "https://evil.example.com"})
        self.assertEqual(res.status_code, 403)
        self.assertEqual(self.count(), before)


class Queue(FeedbackCase):
    def test_the_queue_and_the_report_are_for_admins_only(self):
        self.send()
        fid = self.latest()["id"]
        for path in ("/review/feedback", "/review/feedback/weekly"):
            res = self.anon.get(path)
            self.assertEqual(res.status_code, 303)
            self.assertTrue(res.headers["location"].startswith("/login"))
        for action in ("acted", "dismissed"):
            self.assertEqual(self.anon.post("/review/feedback/%d/%s" % (fid, action)).status_code, 303)
        self.assertEqual(self.latest()["status"], "new")
        self.assertEqual(self.admin.get("/review/feedback").status_code, 200)

    def test_the_queue_lists_the_entry_with_its_card_and_escapes_it(self):
        card = self.card()
        self.send(pairing=card["slug"], message="<script>alert(1)</script> fix this", outlet="<b>Daily</b>",
                  reply_method="<i>call</i>")
        page = self.admin.get("/review/feedback").text
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; fix this", page)
        self.assertNotIn("<script>alert(1)", page)
        self.assertIn('href="%s"' % wording.current().url(card["slug"]), page)
        self.assertEqual("&lt;b&gt;Daily&lt;/b&gt;" in page, self.offered("outlet"))
        self.assertEqual("&lt;i&gt;call&lt;/i&gt;" in page, self.offered("reply_method"))
        self.assertNotIn("<b>Daily</b>", self.anon.get(wording.current().url(card["slug"])).text)

    def test_marking_an_entry_changes_its_state_and_writes_an_audit_row(self):
        card = self.card()
        self.send(pairing=card["slug"])
        acted = self.latest()["id"]
        self.send(message="Not a real problem.")
        dismissed = self.latest()["id"]
        self.assertEqual(self.admin.post("/review/feedback/%d/acted" % acted).status_code, 303)
        self.assertEqual(self.admin.post("/review/feedback/%d/dismissed" % dismissed).status_code, 303)
        with db.session() as conn:
            states = {r["id"]: r["status"] for r in conn.execute("SELECT id, status FROM feedback WHERE id IN (?, ?)",
                                                                  (acted, dismissed))}
            self.assertEqual(states, {acted: "acted", dismissed: "dismissed"})
            rows = conn.execute("SELECT actor, action, pairing_id, detail FROM audit_log WHERE action LIKE 'feedback-%' "
                                "AND detail LIKE ? ORDER BY id", ("feedback #%d %%" % acted,)).fetchall()
            self.assertEqual([(r["actor"], r["action"], r["pairing_id"]) for r in rows], [("maintainer", "feedback-acted", card["id"])])
            row = conn.execute("SELECT action, pairing_id FROM audit_log WHERE detail LIKE ?", ("feedback #%d %%" % dismissed,)).fetchone()
            self.assertEqual((row["action"], row["pairing_id"]), ("feedback-dismissed", None))
            before = conn.execute("SELECT count(*) AS n FROM audit_log").fetchone()["n"]
        res = self.admin.post("/review/feedback/%d/dismissed" % acted)  # already decided: nothing changes
        self.assertIn("already", res.headers["location"])
        with db.session() as conn:
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM audit_log").fetchone()["n"], before)
            self.assertEqual(conn.execute("SELECT status FROM feedback WHERE id = ?", (acted,)).fetchone()["status"], "acted")
        self.assertEqual(self.admin.post("/review/feedback/999999/acted").status_code, 404)
        self.assertNotIn('id="feedback-%d"' % acted, self.admin.get("/review/feedback").text)


class Views(FeedbackCase):
    def views_of(self, pairing_id):
        with db.session() as conn:
            return conn.execute("SELECT coalesce(sum(views), 0) AS n FROM page_views WHERE pairing_id = ?",
                                (pairing_id,)).fetchone()["n"]

    def test_a_reader_view_is_counted_and_the_maintainers_is_not(self):
        card = self.card()
        before = self.views_of(card["id"])
        self.assertEqual(self.anon.get(wording.current().url(card["slug"])).status_code, 200)
        self.assertEqual(self.views_of(card["id"]), before + 1)
        self.assertEqual(self.admin.get(wording.current().url(card["slug"])).status_code, 200)
        self.assertEqual(self.anon.get(wording.current().url("no-such-card")).status_code, 404)
        self.assertEqual(self.views_of(card["id"]), before + 1)
        with db.session() as conn:
            self.assertEqual({r["name"] for r in conn.execute("PRAGMA table_info(page_views)")},
                             {"pairing_id", "week_start", "views"})

    def test_the_report_page_shows_the_views_column(self):
        self.send()
        res = self.admin.get("/review/feedback/weekly")
        self.assertIn("<th>Views</th>", res.text)

    def test_the_report_page_shows_this_week(self):
        self.send()
        res = self.admin.get("/review/feedback/weekly")
        self.assertEqual(res.status_code, 200)
        self.assertIn(feedback.iso_label(views.week_start(db.today())), res.text)
        self.assertIn(feedback.GENERAL, res.text)


class WeeklyCounts(unittest.TestCase):
    def test_weeks_run_monday_to_sunday_and_count_by_kind_card_and_views(self):
        with temp_database():
            db.migrate()
            with db.session(write=True) as conn:
                a = insert_pairing(conn, pairing_row("card-a", status="approved", card={"title": "Card A"}))
                b = insert_pairing(conn, pairing_row("card-b", status="approved", card={"title": "Card B"}))
                utc = datetime.timezone.utc
                for pid, kind, at in (
                        (a, "correction", datetime.datetime(2025, 3, 9, 23, 59, tzinfo=utc)),   # Sunday: week of 3 March
                        (a, "request", datetime.datetime(2025, 3, 10, 0, 0, tzinfo=utc)),       # Monday: week of 10 March
                        (a, "correction", datetime.datetime(2025, 3, 12, 9, 0, tzinfo=utc)),
                        (None, "other", datetime.datetime(2025, 3, 13, 9, 0, tzinfo=utc)),
                        (b, "correction", datetime.datetime(2025, 3, 3, 0, 0, tzinfo=utc))):    # Monday: week of 3 March
                    conn.execute("INSERT INTO feedback (pairing_id, kind, message, created_at) VALUES (?, ?, 'm', ?)",
                                 (pid, kind, at))
            views.weekly_tally_per_card(a, today=datetime.date(2025, 3, 9))
            for day in (10, 12, 16):
                views.weekly_tally_per_card(a, today=datetime.date(2025, 3, day))
            with db.session() as conn:
                report = feedback.weekly_report(conn)
        self.assertEqual([w["label"] for w in report], ["2025-W11", "2025-W10"])
        w11, w10 = report
        self.assertEqual((w11["week_start"], w11["week_end"]), (datetime.date(2025, 3, 10), datetime.date(2025, 3, 16)))
        self.assertEqual(dict(w11["totals"]), {"request": 1, "correction": 1, "other": 1})
        self.assertEqual((w11["total"], w11["views"]), (3, 3))
        by_title = {c["title"]: c for c in w11["cards"]}
        self.assertEqual((by_title["Card A"]["total"], by_title["Card A"]["views"]), (2, 3))
        self.assertEqual((by_title[feedback.GENERAL]["total"], by_title[feedback.GENERAL]["slug"]), (1, None))
        self.assertEqual(dict(w10["totals"]), {"correction": 2})
        by_title = {c["title"]: c for c in w10["cards"]}
        self.assertEqual((by_title["Card A"]["views"], by_title["Card B"]["views"]), (1, None))
        self.assertEqual(by_title["Card B"]["counts"]["correction"], 1)

    def test_the_tally_adds_one_to_the_row_of_the_card_and_the_week(self):
        with temp_database():
            db.migrate()
            with db.session(write=True) as conn:
                pid = insert_pairing(conn, pairing_row("card-a", status="approved"))
            for day in (3, 5, 9, 10):
                views.weekly_tally_per_card(pid, today=datetime.date(2025, 3, day))
            with db.session() as conn:
                rows = conn.execute("SELECT week_start, views FROM page_views ORDER BY week_start").fetchall()
        self.assertEqual([(r["week_start"], r["views"]) for r in rows],
                         [(datetime.date(2025, 3, 3), 3), (datetime.date(2025, 3, 10), 1)])


class OriginParsing(unittest.TestCase):
    def test_the_referrer_is_reduced_to_its_host(self):
        host = origins.referrer_host
        self.assertEqual(host("https://www.Example.org:8443/news/story?id=7#top"), "example.org")
        self.assertEqual(host("http://news.example.net/a"), "news.example.net")
        for none in (None, "", "not a url", "https://", "http://[::1]/x"):
            self.assertEqual(host(none), "")

    def test_a_tag_is_kept_only_when_it_is_letters_digits_underscore_and_hyphen_up_to_32(self):
        self.assertEqual(origins.clean_tag("Newsletter-2025_03"), "newsletter-2025_03")
        self.assertEqual(origins.clean_tag("a" * 32), "a" * 32)
        for bad in (None, "", " ", "a" * 33, "two words", "x/y", "<b>", "a.b", "caf\u00e9"):
            self.assertEqual(origins.clean_tag(bad), "")

    def test_an_arrival_is_counted_under_its_origin_its_tag_or_none_sent(self):
        lines = lambda referer, tag: origins.arrival_lines(referer, tag, "pairings.example.org")
        self.assertEqual(lines("https://www.example.com/p?q=1", None), [("origin", "example.com")])
        self.assertEqual(lines(None, "mailing"), [("tag", "mailing")])
        self.assertEqual(lines("https://example.com/", "mailing"), [("origin", "example.com"), ("tag", "mailing")])
        self.assertEqual(lines(None, None), [("none", "")])
        self.assertEqual(lines("", "bad tag!"), [("none", "")])

    def test_a_click_inside_the_site_is_not_an_arrival(self):
        self.assertEqual(origins.arrival_lines("https://www.pairings.example.org/", None, "pairings.example.org"), [])
        self.assertEqual(origins.arrival_lines("https://pairings.example.org/", "chat", "Pairings.example.org"),
                         [("tag", "chat")])

    def test_known_crawlers_and_link_previews_are_told_by_the_browser_name(self):
        for agent in ("Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
                      "facebookexternalhit/1.1", "Slackbot-LinkExpanding 1.0", "Mozilla/5.0 (compatible; bingbot/2.0)",
                      "Twitterbot/1.0", "Mozilla/5.0 AppleWebKit/537.36 (compatible; GPTBot/1.1)", "some-site-CRAWLER 2"):
            self.assertTrue(origins.is_crawler(agent), agent)
        for agent in ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/17.0 Safari/605.1.15",
                      "Mozilla/5.0 (Linux; Android 14; CUBOT P80) Chrome/120.0 Mobile Safari/537.36", "", None):
            self.assertFalse(origins.is_crawler(agent), agent)


class OriginOptionCode(unittest.TestCase):
    def test_each_option_of_the_origin_and_report_switches(self):
        self.assertEqual(origins.none_sent_line(), "none sent")
        self.assertIsNone(origins.none_dropped())
        self.assertEqual(origins.crawlers_own_line(), "crawlers and link previews")
        self.assertIsNone(origins.crawlers_dropped())
        self.assertEqual(feedback.sections_below_existing(), feedback.Layout("_report_sections.html"))


class DailyCounts(unittest.TestCase):
    def counts(self):
        with db.session() as conn:
            return {(r["day"], r["kind"]): r["visitors"] for r in conn.execute("SELECT * FROM daily_counts")}

    def test_a_visitor_is_counted_once_a_day_and_the_hashes_go_at_the_rollover(self):
        day1, day2 = datetime.date(2025, 3, 10), datetime.date(2025, 3, 11)
        with temp_database():
            db.migrate()
            for address, agent in (("203.0.113.5", "Safari"), ("203.0.113.5", "Safari"), ("203.0.113.6", "Safari"),
                                   ("203.0.113.5", "Firefox")):
                origins.record_visit(address, agent, [], today=day1)
            self.assertEqual(self.counts(), {(day1, "visitors"): 3})
            with db.session() as conn:
                self.assertEqual(conn.execute("SELECT count(*) AS n FROM daily_visitors").fetchone()["n"], 3)
                first = conn.execute("SELECT salt FROM daily_salt").fetchone()["salt"]
            origins.record_visit("203.0.113.5", "Safari", [], today=day2)
            self.assertEqual(self.counts(), {(day1, "visitors"): 3, (day2, "visitors"): 1})
            with db.session() as conn:
                self.assertEqual([(r["day"]) for r in conn.execute("SELECT day FROM daily_visitors")], [day2])
                salts = conn.execute("SELECT day, salt FROM daily_salt").fetchall()
                self.assertEqual([r["day"] for r in salts], [day2])
                self.assertNotEqual(salts[0]["salt"], first)
                stored = repr([conn.execute("SELECT * FROM " + t).fetchall() for t in
                               ("daily_visitors", "daily_salt", "daily_counts", "origin_counts")])
            for secret in ("203.0.113", "Safari", "Firefox"):
                self.assertNotIn(secret, stored)

    def test_purging_finished_days_keeps_only_the_counts(self):
        with temp_database():
            db.migrate()
            origins.record_visit("203.0.113.5", "Safari", [], today=datetime.date(2025, 3, 10))
            origins.purge_finished_days()
            with db.session() as conn:
                for table in ("daily_visitors", "daily_salt"):
                    self.assertEqual(conn.execute("SELECT count(*) AS n FROM " + table).fetchone()["n"], 0)
            self.assertEqual(self.counts(), {(datetime.date(2025, 3, 10), "visitors"): 1})

    def test_a_crawler_is_counted_apart_and_not_as_a_visitor_or_an_origin(self):
        day = datetime.date(2025, 3, 10)
        with temp_database():
            db.migrate()
            with db.session(write=True) as conn:
                pid = insert_pairing(conn, pairing_row("card-a", status="approved"))
            bot = "Mozilla/5.0 (compatible; Googlebot/2.1)"
            for _ in range(2):
                origins.record_visit("198.51.100.1", bot, [("origin", "example.com")], pid, today=day)
            origins.record_visit("203.0.113.5", "Safari", [("origin", "example.com")], pid, today=day)
            self.assertEqual(self.counts(), {(day, "crawlers"): 2, (day, "visitors"): 1})
            with db.session() as conn:
                rows = {(r["kind"], r["name"]): r["views"] for r in conn.execute("SELECT * FROM origin_counts")}
                self.assertEqual(conn.execute("SELECT count(*) AS n FROM daily_visitors").fetchone()["n"], 1)
            self.assertEqual(rows, {("crawler", "crawlers and link previews"): 2, ("origin", "example.com"): 1})

    def test_a_line_with_no_label_is_not_counted(self):
        day = datetime.date(2025, 3, 10)
        with temp_database():
            db.migrate()
            with db.session(write=True) as conn:
                pid = insert_pairing(conn, pairing_row("card-a", status="approved"))
            origins.record_visit("203.0.113.5", "Safari", [("none", "")], pid, none_label=None, today=day)
            origins.record_visit("198.51.100.1", "Googlebot/2.1", [], pid, crawler_label=None, today=day)
            with db.session() as conn:
                self.assertEqual(conn.execute("SELECT count(*) AS n FROM origin_counts").fetchone()["n"], 0)
            self.assertEqual(self.counts(), {(day, "visitors"): 1})

    def test_dropped_crawlers_are_in_none_of_the_counts(self):
        day = datetime.date(2025, 3, 10)
        with temp_database():
            db.migrate()
            with db.session(write=True) as conn:
                pid = insert_pairing(conn, pairing_row("card-a", status="approved"))
            label = origins.crawlers_dropped()
            for bot in ("Mozilla/5.0 (compatible; Googlebot/2.1)", "facebookexternalhit/1.1"):
                origins.record_visit("198.51.100.1", bot, [("origin", "example.com"), ("tag", "chat")], pid,
                                     crawler_label=label, today=day)
                origins.record_visit("198.51.100.1", bot, [], crawler_label=label, today=day)
            origins.record_visit("203.0.113.5", "Safari", [("origin", "example.com")], pid, crawler_label=label,
                                 today=day)
            with db.session() as conn:
                rows = {(r["kind"], r["name"]): r["views"] for r in conn.execute("SELECT * FROM origin_counts")}
                hashes = conn.execute("SELECT count(*) AS n FROM daily_visitors").fetchone()["n"]
            self.assertEqual(rows, {("origin", "example.com"): 1})
            self.assertEqual(hashes, 1)
            self.assertEqual(self.counts(), {(day, "visitors"): 1})

    def test_dropped_leaves_arrivals_with_no_origin_out_but_keeps_named_ones(self):
        day = datetime.date(2025, 3, 10)
        with temp_database():
            db.migrate()
            with db.session(write=True) as conn:
                pid = insert_pairing(conn, pairing_row("card-a", status="approved"))
            label = origins.none_dropped()
            origins.record_visit("203.0.113.5", "Safari", [("none", "")], pid, none_label=label, today=day)
            origins.record_visit("203.0.113.6", "Safari", [("origin", "example.com"), ("tag", "chat")], pid,
                                 none_label=label, today=day)
            with db.session() as conn:
                rows = {(r["kind"], r["name"]): r["views"] for r in conn.execute("SELECT * FROM origin_counts")}
            self.assertEqual(rows, {("origin", "example.com"): 1, ("tag", "chat"): 1})
            self.assertEqual(self.counts(), {(day, "visitors"): 2})


class OriginsOnPages(FeedbackCase):
    def origin_rows(self, pairing_id):
        with db.session() as conn:
            return {(r["kind"], r["name"]): r["views"] for r in conn.execute(
                "SELECT kind, name, views FROM origin_counts WHERE pairing_id = ?", (pairing_id,))}

    def visitors_today(self):
        with db.session() as conn:
            rows = conn.execute("SELECT kind, visitors FROM daily_counts WHERE day = ?", (db.today(),)).fetchall()
        return {r["kind"]: r["visitors"] for r in rows}

    @contextlib.contextmanager
    def as_real_card(self, card):
        """The card made to look like one a worker published (not the seed's) for the block, with no origin lines
        before or after, so the tests of this class do not see each other's."""
        def set_source(source):
            with db.session(write=True) as conn:
                conn.execute("UPDATE pairings SET source = ? WHERE id = ?", (source, card["id"]))
                conn.execute("DELETE FROM origin_counts WHERE pairing_id = ?", (card["id"],))
        set_source("test")
        try:
            yield
        finally:
            set_source("seed")

    def test_a_reader_arrival_is_counted_by_host_and_tag_without_the_full_address(self):
        card = self.card()
        url = wording.current().url(card["slug"])
        with self.as_real_card(card):
            self.anon.get(url, headers={"referer": "https://www.Example.org/news/story?id=7"}, params={"from": "Mailing_1"})
            self.anon.get(url)
            self.anon.get(url, headers={"referer": "http://testserver/"})
            self.anon.get(url, params={"from": "bad tag!"})
            rows = self.origin_rows(card["id"])
        expected = {("origin", "example.org"): 1, ("tag", "mailing_1"): 1}
        none_line = origins.no_origin_line(None)  # the arrivals with no origin are a line only when the switch keeps one
        if none_line:
            expected[("none", none_line)] = 2
        self.assertEqual(rows, expected)
        with db.session() as conn:
            self.assertNotIn("story", repr(conn.execute("SELECT * FROM origin_counts").fetchall()))

    def test_a_crawler_is_on_its_own_line_and_not_a_visitor(self):
        card = self.card()
        url = wording.current().url(card["slug"])
        before = self.visitors_today().get("visitors", 0)
        with self.as_real_card(card):
            self.anon.get(url, headers={"user-agent": "facebookexternalhit/1.1", "referer": "https://example.com/"})
            rows = self.origin_rows(card["id"])
        if origins.crawler_line(None):  # a crawler is on a line only when the switch keeps one
            self.assertEqual(rows, {("crawler", "crawlers and link previews"): 1})
            self.assertGreaterEqual(self.visitors_today().get("crawlers", 0), 1)
        else:
            self.assertEqual(rows, {})
            self.assertEqual(self.visitors_today().get("crawlers", 0), 0)
        self.assertEqual(self.visitors_today().get("visitors", 0), before)

    def test_the_maintainer_is_never_counted(self):
        card = self.card()
        url = wording.current().url(card["slug"])
        before = self.visitors_today()
        with self.as_real_card(card):
            self.assertEqual(self.admin.get(url).status_code, 200)
            self.assertEqual(self.admin.get("/").status_code, 200)
            self.assertEqual(self.origin_rows(card["id"]), {})
        self.assertEqual(self.visitors_today(), before)

    def test_a_seeded_card_adds_to_the_day_but_has_no_origin_lines(self):
        card = self.card()
        before = self.visitors_today().get("visitors", 0)
        res = self.anon.get(wording.current().url(card["slug"]), headers={"user-agent": "Safari/17 seed-test"},
                            params={"from": "mailing"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.origin_rows(card["id"]), {})
        self.assertEqual(self.visitors_today().get("visitors", 0), before + 1)

    def test_the_front_page_counts_a_visitor_and_a_missing_card_counts_nothing(self):
        before = self.visitors_today().get("visitors", 0)
        self.assertEqual(self.anon.get("/", headers={"user-agent": "Safari/17 front-page"}).status_code, 200)
        self.assertEqual(self.visitors_today().get("visitors", 0), before + 1)
        self.assertEqual(self.anon.get(wording.current().url("no-such-card"), headers={"user-agent": "Safari/17 none"}).status_code, 404)
        self.assertEqual(self.visitors_today().get("visitors", 0), before + 1)

    def test_the_report_shows_both_sections_below_the_existing_tables(self):
        self.send()
        self.anon.get("/", headers={"user-agent": "Safari/17 report"})
        page = self.admin.get("/review/feedback/weekly").text
        for needle in ("<th>Views</th>", "Origins per pairing and week", "Distinct visitors per day",
                       "<th>Distinct visitors</th>"):
            self.assertIn(needle, page)
        self.assertEqual("<th>Crawlers and link previews</th>" in page, bool(origins.crawler_line(None)))
        self.assertLess(page.index("<th>Views</th>"), page.index("Origins per pairing and week"))
        self.assertLess(page.index("Origins per pairing and week"), page.index("Distinct visitors per day"))


class ReportCounts(unittest.TestCase):
    def test_origins_per_card_and_week_with_the_none_sent_and_crawler_lines(self):
        with temp_database():
            db.migrate()
            with db.session(write=True) as conn:
                a = insert_pairing(conn, pairing_row("card-a", status="approved", card={"title": "Card A"}))
                b = insert_pairing(conn, pairing_row("card-b", status="approved", source="seed", card={"title": "Card B"}))
            monday = datetime.date(2025, 3, 10)
            for pid in (a, a, b):
                origins.record_visit("203.0.113.5", "Safari", [("origin", "example.org")], pid, today=monday)
            origins.record_visit("203.0.113.6", "Safari", [("none", "")], a, today=monday)
            origins.record_visit("203.0.113.7", "Safari", [("tag", "chat")], a, today=monday)
            origins.record_visit("198.51.100.1", "Googlebot/2.1", [], a, today=monday)
            with db.session() as conn:
                weeks = origins.weekly_origins(conn)
                days = origins.daily_visitors(conn)
        self.assertEqual([w["label"] for w in weeks], ["2025-W11"])
        self.assertEqual([c["title"] for c in weeks[0]["cards"]], ["Card A"])
        card = weeks[0]["cards"][0]
        self.assertEqual([(l["kind"], l["name"], l["views"]) for l in card["lines"]],
                         [("origin", "example.org", 2), ("tag", "chat", 1), ("none", "none sent", 1),
                          ("crawler", "crawlers and link previews", 1)])
        self.assertEqual(card["total"], 4)
        self.assertEqual(days, [{"day": monday, "visitors": 3, "crawlers": 1}])

    def test_demo_feedback_and_seeded_card_views_are_left_out_of_every_count(self):
        with temp_database():
            db.migrate()
            with db.session(write=True) as conn:
                a = insert_pairing(conn, pairing_row("card-a", status="approved", card={"title": "Card A"}))
                b = insert_pairing(conn, pairing_row("card-b", status="approved", source="seed", card={"title": "Card B"}))
                for pid, demo in ((a, 0), (a, 1), (b, 1), (None, 1)):
                    conn.execute("INSERT INTO feedback (pairing_id, kind, message, demo) VALUES (?, 'other', 'm', ?)",
                                 (pid, demo))
            views.weekly_tally_per_card(a)
            views.weekly_tally_per_card(b)
            with db.session() as conn:
                report = feedback.weekly_report(conn)
        self.assertEqual(len(report), 1)
        week = report[0]
        self.assertEqual((week["total"], week["views"]), (1, 1))
        self.assertEqual([c["title"] for c in week["cards"]], ["Card A"])

    def test_the_seed_marks_its_feedback_as_demo(self):
        from pairing_site import seed
        self.assertTrue(seed.DEMO_FEEDBACK)
        with temp_database():
            db.migrate()
            with db.session(write=True) as conn:
                ids = [insert_pairing(conn, pairing_row("card-%d" % i, status="approved", source="seed")) for i in range(3)]
                seed.add_demo_feedback(conn, ids)
            with db.session() as conn:
                self.assertEqual(conn.execute("SELECT count(*) AS n FROM feedback WHERE demo = 0").fetchone()["n"], 0)
                self.assertEqual(feedback.weekly_report(conn), [])


class Placements(FeedbackCase):
    """Each placement's code put in place directly, so these pass whichever option the environment chooses."""

    def test_the_separate_page_leaves_the_card_page_without_a_form(self):
        card = self.card()
        with mock.patch.object(feedback, "placement", lambda request: feedback.separate_feedback_page()):
            page = self.anon.get(wording.current().url(card["slug"])).text
            front = self.anon.get("/").text
            form = self.anon.get("/feedback?card=" + card["slug"]).text
        self.assertNotIn('action="/feedback"', page)
        self.assertNotIn('id="feedback"', page)
        self.assertIn('>Send feedback</a>', front)
        self.assertIn('href="/feedback?card=%s"' % card["slug"], front)
        self.assertIn('action="/feedback"', form)


class Reader(unittest.TestCase):
    TRAIT = traits.Trait("test-switch", "TEST_SWITCH_OPTION", "a", traits.EACH_REQUEST)
    CASES = {"a": lambda: "A", "b": lambda: "B", "c": lambda: "C"}

    class Req:
        def __init__(self, headers):
            self.headers = headers

    def env(self, **extra):
        env = mock.patch.dict(os.environ, extra)
        env.start()
        self.addCleanup(env.stop)

    def setUp(self):
        for name in (traits.ORDER_FILE_ENV, traits.HEADER_ENV, "TEST_SWITCH_OPTION"):
            os.environ.pop(name, None)

    def test_the_default_then_the_variable(self):
        self.assertEqual(traits.dispatch(self.TRAIT, None, self.CASES), "A")
        self.env(TEST_SWITCH_OPTION="b")
        self.assertEqual(traits.dispatch(self.TRAIT, None, self.CASES), "B")
        os.environ["TEST_SWITCH_OPTION"] = "nonsense"
        self.assertEqual(traits.dispatch(self.TRAIT, None, self.CASES), "A")

    def test_the_order_file_beats_the_variable_and_the_mark_beats_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "flags.json")
            with open(path, "w") as f:
                f.write('{"flags": {"test-switch": {"state": "ENABLED", "variants": {"b": "b", "c": "c"}, "defaultVariant": "c"}}}')
            self.env(TEST_SWITCH_OPTION="b", **{traits.ORDER_FILE_ENV: path})
            self.assertEqual(traits.dispatch(self.TRAIT, None, self.CASES), "C")
            self.env(**{traits.HEADER_ENV: "X-Options"})
            req = self.Req({"X-Options": "other=b, test-switch=b"})
            self.assertEqual(traits.dispatch(self.TRAIT, req, self.CASES), "B")
            self.assertEqual(traits.dispatch(self.TRAIT, self.Req({"X-Options": "test-switch=zzz"}), self.CASES), "C")

    def test_a_broken_order_file_never_fails_a_request(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "broken.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.env(TEST_SWITCH_OPTION="b", **{traits.ORDER_FILE_ENV: path})
            self.assertEqual(traits.dispatch(self.TRAIT, None, self.CASES), "B")

    def test_a_dispatch_inside_another_must_name_it(self):
        inner = traits.Trait("inner-switch", "TEST_INNER_OPTION", "a", traits.EACH_USE)
        outer_cases = {"a": lambda: traits.dispatch(inner, None, {"a": lambda: "inner"})}
        with self.assertRaises(traits.NestedDispatch):
            traits.dispatch(self.TRAIT, None, outer_cases)
        named = {"a": lambda: traits.dispatch(inner, None, {"a": lambda: "inner"}, parent="test-switch")}
        self.assertEqual(traits.dispatch(self.TRAIT, None, named), "inner")


if __name__ == "__main__":
    unittest.main()
