"""Reporter feedback: saving, the card link, the admin-only queue and its audit rows, the honeypot, the rate limit,
the weekly counts and the view tally. Each option of the form's switches is also called directly, so this passes
whichever option the environment chooses."""

import datetime
import os
import tempfile
import unittest
from unittest import mock

from fastapi.testclient import TestClient

from pairing_site import app as app_module, db, feedback, traits, views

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
        page = self.anon.get("/pairings/" + card["slug"]).text
        placement = self.placement()
        needles = ("Send a correction or comment", 'action="/feedback"', 'name="pairing" value="%s"' % card["slug"],
                   'name="website"', '<option value="speaker_credit">Speaker credit', '<option value="donor_page">Donor page')
        for needle in needles:
            self.assertEqual(needle in page, not placement.own_page, needle)
        front = self.anon.get("/").text
        link = "/feedback?card=" + card["slug"] if placement.own_page else "/pairings/%s#feedback" % card["slug"]
        self.assertIn('href="%s"' % link, front)
        self.assertEqual(front.count('action="/feedback"'), 1)
        self.assertNotIn('name="pairing"', front)

    def test_the_card_page_form_is_closed_or_open_as_placed(self):
        page = self.anon.get("/pairings/" + self.card()["slug"]).text
        self.assertEqual('<details class="feedback" id="feedback">' in page, self.placement().page == "_feedback_collapsed.html")
        self.assertEqual('<section class="feedback" id="feedback">' in page, self.placement().page == "_feedback_open.html")

    def test_the_feedback_page_is_the_form_with_the_card_title_or_goes_to_where_the_form_sits(self):
        card = self.card()
        res = self.anon.get("/feedback?card=" + card["slug"])
        if self.placement().own_page:
            self.assertEqual(res.status_code, 200)
            self.assertIn('name="pairing" value="%s"' % card["slug"], res.text)
            self.assertIn('About the card: <a href="/pairings/%s">' % card["slug"], res.text)
            self.assertEqual(self.anon.get("/feedback?card=no-such-card").status_code, 404)
            res = self.send(pairing=card["slug"], message="")  # an error shows the form again, still with the title
            self.assertIn("About the card:", res.text)
            self.assertEqual(self.anon.get("/feedback").status_code, 200)
        else:
            self.assertEqual((res.status_code, res.headers["location"]), (303, "/pairings/%s#feedback" % card["slug"]))
            self.assertEqual(self.anon.get("/feedback").headers["location"], "/#feedback")

    def test_a_reply_method_on_the_form_says_only_the_maintainer_sees_it(self):
        page = self.anon.get("/").text
        self.assertEqual("Only the site&#39;s maintainer sees this" in page, self.offered("reply_method"))
        self.assertEqual('name="outlet"' in page, self.offered("outlet"))


class OptionCode(unittest.TestCase):
    def test_each_option_of_the_form_switches(self):
        self.assertEqual(feedback.collapsed_under_the_card(), feedback.Placement("_feedback_collapsed.html", "_feedback_list_link.html"))
        self.assertEqual(feedback.open_form_below_the_card(), feedback.Placement("_feedback_open.html", "_feedback_list_link.html"))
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
        self.assertIn('href="/pairings/%s"' % card["slug"], page)
        self.assertEqual("&lt;b&gt;Daily&lt;/b&gt;" in page, self.offered("outlet"))
        self.assertEqual("&lt;i&gt;call&lt;/i&gt;" in page, self.offered("reply_method"))
        self.assertNotIn("<b>Daily</b>", self.anon.get("/pairings/" + card["slug"]).text)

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
        with mock.patch.object(views, "view_counting", lambda request: views.WEEKLY_TALLY):
            self.assertEqual(self.anon.get("/pairings/" + card["slug"]).status_code, 200)
            self.assertEqual(self.views_of(card["id"]), before + 1)
            self.assertEqual(self.admin.get("/pairings/" + card["slug"]).status_code, 200)
            self.assertEqual(self.anon.get("/pairings/no-such-card").status_code, 404)
        self.assertEqual(self.views_of(card["id"]), before + 1)
        with db.session() as conn:
            self.assertEqual({r["name"] for r in conn.execute("PRAGMA table_info(page_views)")},
                             {"pairing_id", "week_start", "views"})

    def test_no_view_counts_records_nothing_and_the_report_says_so(self):
        card = self.card()
        before = self.views_of(card["id"])
        with mock.patch.object(views, "view_counting", lambda request: views.NO_VIEW_COUNTS):
            self.assertEqual(self.anon.get("/pairings/" + card["slug"]).status_code, 200)
            self.send()
            res = self.admin.get("/review/feedback/weekly")
        self.assertEqual(self.views_of(card["id"]), before)
        self.assertEqual(res.status_code, 200)
        self.assertIn("Views are not recorded", res.text)
        self.assertNotIn("<th>Views</th>", res.text)
        self.assertNotIn("counted.", res.text)
        self.assertIn(feedback.GENERAL, res.text)

    def test_the_report_page_with_views_shows_the_views_column(self):
        self.send()
        with mock.patch.object(views, "view_counting", lambda request: views.WEEKLY_TALLY):
            res = self.admin.get("/review/feedback/weekly")
        self.assertIn("<th>Views</th>", res.text)
        self.assertNotIn("Views are not recorded", res.text)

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

    def test_no_view_counts_leaves_the_views_out_of_the_report(self):
        with temp_database():
            db.migrate()
            with db.session(write=True) as conn:
                a = insert_pairing(conn, pairing_row("card-a", status="approved", card={"title": "Card A"}))
                conn.execute("INSERT INTO feedback (pairing_id, kind, message) VALUES (?, 'correction', 'm')", (a,))
            views.no_view_counts(a, today=datetime.date(2025, 3, 9))
            views.weekly_tally_per_card(a)
            with db.session() as conn:
                report = feedback.weekly_report(conn, with_views=False)
                tallied = conn.execute("SELECT count(*) AS n FROM page_views").fetchone()["n"]
        self.assertEqual(tallied, 1)  # only the tally above wrote a row; no_view_counts wrote none
        card = report[0]["cards"][0]
        self.assertEqual((report[0]["total"], report[0]["views"], card["views"]), (1, 0, None))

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


class Placements(FeedbackCase):
    """Each placement's code put in place directly, so these pass whichever option the environment chooses."""

    def test_the_open_form_is_a_section_with_the_form_inside(self):
        card = self.card()
        with mock.patch.object(feedback, "placement", lambda request: feedback.open_form_below_the_card()):
            page = self.anon.get("/pairings/" + card["slug"]).text
        self.assertIn('<section class="feedback" id="feedback">', page)
        self.assertNotIn("<details class=\"feedback\"", page)
        self.assertIn('action="/feedback"', page)

    def test_the_separate_page_leaves_the_card_page_without_a_form(self):
        card = self.card()
        with mock.patch.object(feedback, "placement", lambda request: feedback.separate_feedback_page()):
            page = self.anon.get("/pairings/" + card["slug"]).text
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
