"""What the worker brings in from outside: caption files from the city's video host and news from Newsdata.io. No test
touches the network."""

import datetime
import io
import json
import os
import unittest
import urllib.error
from unittest import mock

from fastapi.testclient import TestClient

from pairing_site import app as app_module, captions, config, db, news, pipeline, reference, status, worker

from helpers import temp_database

import ff_lib as ff
import legistar as lg

VTT = """WEBVTT

00:00:16.156 --> 00:00:16.890
DECEMBER 15TH.

00:00:16.890 --> 00:00:17.925
>> 2026 REGULAR MEETING OF.

1
00:00:18.591 --> 00:00:21.328 align:start
<c.white>FRANCISCO BOARD</c> OF SUPERVISORS.
MADAM &amp; CLERK

00:00:22.000 --> 00:00:23.000

06:13:24.923 --> 06:13:27.323
THEN WE. ARE ADJOURNED.
"""

KEY = "pub_not_a_real_key"
TODAY = datetime.date(2026, 12, 28)


def long_vtt(n=60):
    return "WEBVTT\n\n" + "\n".join("00:%02d:%02d.000 --> 00:%02d:%02d.900\nLINE %d.\n" % (
        i // 60, i % 60, i // 60, i % 60, i) for i in range(n))


def feed(*clips):
    return "<rss>" + "".join("<item><title>Board dated Tuesday, %s</title><link>https://x/?clip_id=%d</link></item>" % (
        date, cid) for cid, date in clips) + "</rss>"


class Vtt(unittest.TestCase):
    def test_every_cue_keeps_its_time_and_its_words(self):
        self.assertEqual(captions.parse_vtt(VTT), [
            ("00:00:16", "DECEMBER 15TH."), ("00:00:16", ">> 2026 REGULAR MEETING OF."),
            ("00:00:18", "FRANCISCO BOARD OF SUPERVISORS. MADAM & CLERK"), ("06:13:24", "THEN WE. ARE ADJOURNED.")])

    def test_minutes_only_stamps_and_windows_line_ends(self):
        self.assertEqual(captions.parse_vtt("\ufeffWEBVTT\r\n\r\n01:05.000 --> 01:06.000\r\nHELLO\r\n"), [("00:01:05", "HELLO")])

    def test_rows_survive_storage(self):
        rows = captions.parse_vtt(VTT)
        self.assertEqual(pipeline.parse_captions(pipeline.captions_text(rows)), rows)

    def test_a_file_without_a_transcript_is_an_error(self):
        with mock.patch.object(lg, "get_text", return_value="WEBVTT\n"):
            with self.assertRaises(lg.FetchError):
                captions.fetch(5)


class Refusal(unittest.TestCase):
    def test_a_refused_request_is_not_repeated(self):
        refuse = mock.Mock(side_effect=lambda *a, **k: (_ for _ in ()).throw(
            urllib.error.HTTPError("https://x", 403, "Forbidden", {}, io.BytesIO(b""))))
        with mock.patch.object(lg.urllib.request, "urlopen", refuse), mock.patch.object(lg.time, "sleep"):
            with self.assertRaises(lg.FetchError):
                lg.get("https://x")
            self.assertEqual(refuse.call_count, 1)


class Settings(unittest.TestCase):
    def test_pairs_are_held_and_captions_off_unless_said_otherwise(self):
        with mock.patch.dict(os.environ):
            for name in ("PUBLISH_PAIRS", "MEETING_CAPTIONS"):
                os.environ.pop(name, None)
            self.assertEqual((config.publish_pairs(), config.meeting_captions()), ("hold", "off"))
            os.environ["PUBLISH_PAIRS"] = "auto"
            self.assertEqual(config.publish_pairs(), "auto")
            os.environ["PUBLISH_PAIRS"] = "yes"
            with self.assertRaises(config.ConfigError):
                config.publish_pairs()


class DatabaseCase(unittest.TestCase):
    def setUp(self):
        ctx = temp_database()
        ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        env = mock.patch.dict(os.environ, {"NEWSDATA_API_KEY": KEY, "ADMIN_TOKEN": "tok-123"})
        env.start()
        self.addCleanup(env.stop)
        db.migrate()
        with db.session(write=True) as conn:
            reference.ensure(conn)
        self.cfg = dict(worker.settings(), pause_s=0, captions="granicus")

    def rows(self, sql):
        with db.session() as conn:
            return conn.execute(sql).fetchall()


class Feeds(unittest.TestCase):
    def test_the_board_and_each_standing_committee_has_a_feed_and_a_recording_link(self):
        self.assertEqual(set(lg.RSS_VIEWS.values()), set(lg.BODIES))
        for view, body in lg.RSS_VIEWS.items():
            self.assertIn("view_id=%d&clip_id=5" % view, pipeline.recording_url(5, body))
            self.assertIn("view_id=%d&clip_id=5" % view, captions.viewer_url(5, body))


class Terms(DatabaseCase):
    """Two members leave the Board and two join it on 2027-01-08."""

    def committees(self):
        with db.session() as conn:
            return reference.get_sources(conn)["committees"]

    def test_the_board_has_eleven_members_before_and_after(self):
        rows = self.committees()
        for day, there, gone in (("2027-01-07", {"Rafael Mandelman", "Shamann Walton"}, {"Gary McCoy", "Theo Ellington"}),
                                 ("2027-01-08", {"Gary McCoy", "Theo Ellington"}, {"Rafael Mandelman", "Shamann Walton"})):
            seated = {(c["district"], c["official"]) for c in rows
                      if c["office"] == "Supervisor" and reference.in_office(c, day)}
            names = {n for _, n in seated}
            self.assertEqual(sorted(int(d) for d, _ in seated), list(range(1, 12)), day)
            self.assertTrue(there <= names and not gone & names, day)
        self.assertEqual({c["official"] for c in rows}, set(ff.VARIANTS))

    def test_words_are_credited_only_to_who_held_the_seat_that_day(self):
        line = " WE MUST REFORM THE TRANSFER TAX SO THAT IT NO LONGER PENALIZES HOUSING IN OUR CITY TODAY. "
        names = {"MCCOY": "Gary McCoy", "ELLINGTON": "Theo Ellington", "MANDELMAN": "Rafael Mandelman", "WALTON": "Shamann Walton"}
        text = "".join(">> SUPERVISOR %s.%s" % (n, line) for n in names) + ">> MADAM CLERK"
        pairs = {(o, "fam"): {"tied": True} for o in names.values()}
        prios = {"fam": [{"section": "", "text": "Reform the transfer tax. Transfer Tax reform helps housing."}]}
        subject = {"anchor": ["TRANSFER TAX"], "topic": []}
        for day, expected in ((datetime.date(2027, 1, 5), {"Rafael Mandelman", "Shamann Walton"}),
                              (datetime.date(2027, 1, 12), {"Gary McCoy", "Theo Ellington"})):
            tr = pipeline.Transcript({"id": 1, "meeting_date": day, "captions": pipeline.captions_text([("00:00:01", text)])})
            with mock.patch.object(pipeline, "subject_terms", return_value=subject):
                found, _, _ = pipeline.shortlist([tr], pairs, prios, set(), 50, self.committees())
            self.assertEqual({c["official"] for c in found}, expected, day)

    def test_a_database_with_the_old_roster_gets_the_new_one_and_keeps_the_rest(self):
        with db.session(write=True) as conn:
            old = [c for c in self.committees() if c["official"] not in ("Gary McCoy", "Theo Ellington")]
            reference.put_source(conn, "committees", old)
            reference.put_source(conn, "families", {"families": []})
            self.assertEqual(reference.ensure(conn), ["committees"])
            self.assertEqual(reference.ensure(conn), [])
            self.assertEqual(reference.get_sources(conn)["families"], {"families": []})
        self.assertIn("Gary McCoy", {c["official"] for c in self.committees()})

    def test_a_changed_roster_refreshes_the_money_at_once(self):
        asked = []

        def refresh(committees, families, pause_s, store):
            asked.append(1)
            store("meta", {"retrieved": "", "data_loaded_at": "", "filers": worker.money.filers(committees)})
            return {}
        with db.session(write=True) as conn:
            reference.put_source(conn, "meta", {"retrieved": "", "data_loaded_at": "", "filers": ["1"]})
        with mock.patch.object(worker.money, "refresh", refresh):
            self.assertEqual([worker.step_money(self.cfg)[0] for _ in range(2)], ["ok", "skipped"])
        self.assertEqual(asked, [1])

    def test_news_follows_the_newly_elected_and_lets_the_departed_go(self):
        asked = lambda day: {p["name"] for p in news.officials_of(self.committees(), datetime.date.fromisoformat(day))}
        self.assertEqual(len(asked("2026-12-29")), 14)
        self.assertEqual(asked("2026-12-29") - asked("2027-01-08"), {"Rafael Mandelman", "Shamann Walton"})
        self.assertTrue(all(len(q) <= 100 for q in news.queries(news.officials_of(self.committees(), "2026-12-29"))))


class Meetings(DatabaseCase):
    def run_step(self, pages, **cfg):
        """step_meetings with get_text answering from {part of the address: text or exception}."""
        asked = []

        def get_text(url, data=None):
            asked.append(url)
            for part, answer in pages.items():
                if part in url:
                    if isinstance(answer, Exception):
                        raise answer
                    return answer
            return "<rss></rss>"

        with mock.patch.object(lg, "get_text", get_text), \
                mock.patch.object(captions, "since", lambda days: TODAY - datetime.timedelta(days=days)):
            return worker.step_meetings(dict(self.cfg, **cfg)), asked

    def test_new_meetings_are_stored_newest_first_a_few_per_run(self):
        pages = {"view_id=10": feed((1, "1 December 2026"), (2, "8 December 2026"), (3, "15 December 2026"),
                                    (4, "2 January 2020")), "captions.vtt": long_vtt()}
        (outcome, _, counts), asked = self.run_step(pages, max_transcripts=2)
        self.assertEqual((outcome, counts["added"], counts["left_for_next_run"]), ("ok", 2, 1))
        self.assertEqual([r["id"] for r in self.rows("SELECT id FROM meetings ORDER BY id")], [2, 3])
        self.assertFalse([u for u in asked if "legistar.com" in u])
        (_, _, counts), _ = self.run_step(pages, max_transcripts=2)
        self.assertEqual((counts["added"], counts["already_stored"], counts["left_for_next_run"]), (1, 2, 0))
        row = self.rows("SELECT * FROM meetings WHERE id = 3")[0]
        self.assertEqual((row["body"], str(row["meeting_date"]), row["row_count"]), ("Board of Supervisors", "2026-12-15", 60))
        self.assertIn("TranscriptViewer.php?view_id=10&clip_id=3", row["url"])
        self.assertIn("MediaPlayer.php?view_id=10&clip_id=3", row["recording_url"])

    def test_a_clip_without_captions_yet_does_not_stop_the_others(self):
        pages = {"view_id=10": feed((8, "8 December 2026"), (9, "15 December 2026")),
                 "videos/9/": lg.FetchError("HTTP Error 404"), "videos/8/": long_vtt()}
        (outcome, detail, counts), _ = self.run_step(pages)
        self.assertEqual((outcome, counts["added"], counts["without_captions"]), ("ok", 1, 1))
        self.assertIn("404", detail)

    def test_a_refusal_everywhere_is_an_error(self):
        (outcome, detail, _), _ = self.run_step({"view_id=10": feed((9, "15 December 2026")),
                                                 "captions.vtt": lg.FetchError("HTTP Error 403")})
        self.assertEqual(outcome, "error")
        self.assertIn("403", detail)
        with self.assertRaises(lg.FetchError):
            self.run_step({"RSS": lg.FetchError("HTTP Error 403")})

    def test_switched_off_asks_for_nothing_and_says_why(self):
        (outcome, detail, _), asked = self.run_step({}, captions="off")
        self.assertEqual((outcome, asked), ("skipped", []))
        self.assertIn("Legistar", detail)


OFFICIALS = [{"name": n, "title": t, "jurisdiction": "San Francisco", "county": "San Francisco"} for n, t in (
    ("Connie Chan", "Supervisor"), ("Daniel Lurie", "Mayor"), ("Matt Dorsey", "Supervisor"), ("Myrna Melgar", "Supervisor"),
    ("Jackie Fielder", "Supervisor"), ("Alan Wong", "Supervisor"))]
BODY = ("A long report from San Francisco City Hall about the budget. " * 5 + "\n\u201cWe will open two hundred new beds this "
        "winter,\u201d said Supervisor Matt Dorsey on Monday.\nThe vote is next week.")


def article(**extra):
    raw = {"id": "a1", "title": "Beds vote nears", "meta_description": "The board votes.", "content": BODY,
           "url": "https://outlet.example/beds", "published_at": "2026-12-20T08:00:00Z",
           "source": {"name": "The Outlet", "url": "https://outlet.example"}}
    raw.update(extra)
    return raw


class ReadingNews(unittest.TestCase):
    def test_queries_name_every_official_within_the_length(self):
        qs = news.queries(OFFICIALS)
        self.assertTrue(all(len(q) <= 100 and q.endswith('AND "San Francisco"') for q in qs))
        self.assertEqual(qs[0], '("Daniel Lurie") AND "San Francisco"')
        for person in OFFICIALS:
            self.assertEqual(sum('"%s"' % person["name"] in q for q in qs), 1)

    def test_an_article_with_a_checked_quotation(self):
        row = news.read_article(article(), OFFICIALS)
        self.assertEqual((row["outlet"], row["officials"], row["quote_speaker"]), ("The Outlet", ["Matt Dorsey"], "Matt Dorsey"))
        self.assertIn("two hundred new beds", row["quote"])
        self.assertNotIn(BODY[:80], json.dumps(row, default=str))

    def test_words_go_only_to_the_one_the_article_says_said_them(self):
        q = "\u201cWe will open two hundred new beds this winter,\u201d"
        intro = "Supervisor Matt Dorsey and Mayor Daniel Lurie met in San Francisco. "
        for line, speaker in (
                (q + " said Supervisor Matt Dorsey on Monday.", "Matt Dorsey"), (q + " Dorsey said.", "Matt Dorsey"),
                (q + " Mayor Lurie told reporters.", "Daniel Lurie"),
                ("Dorsey said in a statement: " + q[:-2] + ".\u201d", "Matt Dorsey"),
                (q + " said Pat Doe, who has met Supervisor Matt Dorsey.", ""), (q + " said Dorsey's aide.", ""),
                (q + " said a spokesperson for Mayor Lurie.", ""), ("A spokesperson for Lurie said, " + q, ""),
                (q + " she said. Dorsey said nothing.", ""), ("Dorsey spoke. " + q, "")):
            with self.subTest(line=line):
                self.assertEqual(news.quotation(intro + "\n" + line, OFFICIALS)[1], speaker)
        other = intro + "Residents John Dorsey came too.\n" + q + " Dorsey said."
        self.assertEqual(news.quotation(other, OFFICIALS), ("", ""))

    def test_without_full_text_no_quotation_is_kept(self):
        row = news.read_article(article(content="ONLY AVAILABLE IN PAID PLANS", meta_description=(
            "Supervisor Matt Dorsey of San Francisco said \"we will open two hundred new beds this winter\".")), OFFICIALS)
        self.assertEqual((row["quote"], row["officials"]), ("", ["Matt Dorsey"]))

    def test_what_is_not_about_them_or_lacks_a_link_or_date_is_left_out(self):
        for raw in (article(content=BODY.replace("San Francisco", "Oakland")), article(content=BODY.replace("Matt Dorsey", "Pat Doe")),
                    article(url="javascript:alert(1)"), article(published_at=""), article(source={})):
            self.assertIsNone(news.read_article(raw, OFFICIALS))

    def test_the_key_is_in_a_header_and_never_in_an_error(self):
        body = json.dumps({"status": "error", "results": {"code": "Unauthorized", "message": "bad key " + KEY}}).encode()
        seen = []

        def refuse(req, timeout=0):
            seen.append(req)
            raise urllib.error.HTTPError(req.full_url, 401, "no", {}, io.BytesIO(body))

        with mock.patch.object(news.urllib.request, "urlopen", refuse):
            with self.assertRaises(news.NewsError) as caught:
                news.request(KEY, "q")
        self.assertNotIn(KEY, seen[0].full_url)
        self.assertEqual(seen[0].get_header("X-access-key"), KEY)
        self.assertNotIn(KEY, str(caught.exception))
        self.assertIn("401", str(caught.exception))


class StoringNews(DatabaseCase):
    def answer(self, *articles, **extra):
        return dict({"status": "success", "results": list(articles), "next_page": None}, **extra), 90

    def test_articles_are_stored_once_and_shown_and_counted(self):
        ask = mock.Mock(return_value=self.answer(article(), article(id="a2")))  # a2 has the same address
        counts, problems = news.refresh(OFFICIALS, 8, 0, ask)
        self.assertEqual((counts["added"], problems, counts["credits_left"]), (1, [], 90))
        self.assertEqual(news.refresh(OFFICIALS, 8, 0, ask)[0]["added"], 0)
        with db.session() as conn:
            self.assertEqual(status.summary(conn)["counts"]["news_articles_stored"], 1)
        client = TestClient(app_module.create_app())
        page = client.get("/news").text
        for text in ("Beds vote nears", "The Outlet", "2026-12-20", 'href="https://outlet.example/beds"', "two hundred new beds"):
            self.assertIn(text, page)
        self.assertNotIn("The vote is next week", page)
        self.assertIn("Beds vote nears", client.get("/news", params={"official": "Matt Dorsey"}).text)
        self.assertIn("Beds vote nears", client.get("/news", params={"official": "nobody"}).text)
        self.assertIn('href="/news"', client.get("/").text)

    def test_requests_are_capped_and_further_pages_only_follow_new_articles(self):
        n = iter(range(1000))
        ask = mock.Mock(side_effect=lambda *a: self.answer(article(id="x%d" % next(n), url="https://o.example/%d" % next(n)),
                                                           next_page="more"))
        self.assertEqual(news.refresh(OFFICIALS, 5, 0, ask)[0]["requests"], 5)
        self.assertEqual(ask.call_count, 5)
        stale = mock.Mock(side_effect=lambda *a: self.answer(next_page="more"))
        news.refresh(OFFICIALS, 50, 0, stale)
        self.assertEqual(stale.call_count, len(news.queries(OFFICIALS)))

    def test_a_refusal_stops_the_asking_and_is_reported(self):
        ask = mock.Mock(side_effect=news.NewsError("Newsdata.io answered HTTP 429"))
        with mock.patch.object(news, "request", ask):
            outcome, detail, _ = worker.step_news(self.cfg)
        self.assertEqual((outcome, ask.call_count), ("error", 2))
        self.assertIn("429", detail)

    def test_a_restart_soon_after_spends_nothing(self):
        ask = mock.Mock(return_value=self.answer(article()))
        with mock.patch.object(news, "request", ask):
            progress = worker.Progress("r1")
            row = progress.start("news")
            outcome, detail, counts = worker.step_news(self.cfg)
            progress.finish(row, outcome, detail, counts)
            used = ask.call_count
            self.assertEqual(worker.step_news(self.cfg)[0], "skipped")
            self.assertEqual(ask.call_count, used)
            self.assertEqual(worker.step_news(dict(self.cfg, news_min_age_h=0))[0], "ok")

    def test_without_a_key_the_step_fails_by_name(self):
        os.environ.pop("NEWSDATA_API_KEY")
        with self.assertRaises(config.ConfigError):
            worker.step_news(self.cfg)


class ReviewPage(DatabaseCase):
    def test_the_page_says_whether_everything_is_held(self):
        client = TestClient(app_module.create_app(), follow_redirects=False)
        client.post("/login", data={"token": "tok-123"})
        with mock.patch.dict(os.environ, {"PUBLISH_PAIRS": "hold"}):
            self.assertIn("nothing is\npublished by itself", client.get("/review").text)
            self.assertIn("holds the rest", client.get("/status").json()["does"])
        with mock.patch.dict(os.environ, {"PUBLISH_PAIRS": "auto"}):
            self.assertIn("published at once", client.get("/review").text)


if __name__ == "__main__":
    unittest.main()
