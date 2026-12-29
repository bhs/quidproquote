"""Officials' quotations from the news against donors' priorities: the shortlist, the filter, the card and the review.
No test touches the network."""

import datetime
import os
import unittest
from unittest import mock

from fastapi.testclient import TestClient

from pairing_site import app as app_module, db, pipeline, seed, spotcheck, wording, worker

from helpers import temp_database

QUOTE = "Those who build housing point to the transfer tax as a main barrier,"
UTC = datetime.timezone.utc
KEPT = {"overlap": "real", "speaker_type": "official", "stance": "agrees", "reason": "Both speak of the transfer tax.", "model": "m"}
LOOSER = dict(KEPT, overlap="loose")
STATEMENT = {"section": "", "text": "All San Franciscans gain when we lower the Transfer Tax on new homes."}


def article(aid="n1", quote=QUOTE, speaker="Bilal Mahmood", day=20, outlet="The <Outlet>"):
    return {"id": aid, "title": "Tax & homes", "outlet": outlet, "url": "https://outlet.example/" + aid,
            "published_at": datetime.datetime(2026, 12, day, 8, tzinfo=UTC), "officials": [speaker], "quote": quote,
            "quote_speaker": speaker, "retrieved": datetime.date(2026, 12, 28)}


class Matching(unittest.TestCase):
    PAIRS = {("Bilal Mahmood", "d"): {"tied": True}}

    def find(self, *articles, seen=(), committees=()):
        return pipeline.shortlist([], self.PAIRS, {"d": [STATEMENT]}, set(seen), 10, committees, articles)[0]

    def test_a_quotation_is_matched_only_for_the_one_who_said_it(self):
        found = self.find(article(), article("n2", speaker="Matt Dorsey"), article("n3", quote="Good morning to everyone here,"))
        self.assertEqual([(c["article"]["id"], c["passage"]["tier"]) for c in found], [("n1", "specific")])

    def test_the_same_words_in_two_outlets_are_one_candidate_and_are_judged_once(self):
        found = self.find(article(), article("n2", quote=QUOTE.rstrip(",") + ".", outlet="Other", day=21))
        self.assertEqual([c["article"]["id"] for c in found], ["n1"])
        self.assertEqual(self.find(article("n9"), seen=[found[0]["key"]]), [])

    def test_words_count_only_while_in_office(self):
        for term, n in (({"until": "2026-12-19"}, 0), ({"from": "2026-12-21"}, 0), ({"from": "2026-12-20"}, 1)):
            self.assertEqual(len(self.find(article(), committees=[dict(term, official="Bilal Mahmood")])), n, term)

    def test_naming_the_people_of_the_city_is_no_match(self):
        self.assertEqual(self.find(article(quote="San Franciscans deserve safe and clean streets,")), [])
        self.assertEqual([t for t in pipeline.subject_terms([STATEMENT])["anchor"] if "FRANCISCAN" in t], [])
        self.assertIn("TRANSFER TAX", pipeline.subject_terms([STATEMENT])["anchor"])

    def test_the_filter_is_told_that_it_reads_a_news_quotation(self):
        prompt = pipeline.prompt_for(self.find(article())[0], "A donor")
        self.assertIn(QUOTE, prompt)
        self.assertIn(pipeline.NEWS_NOTE, prompt)
        self.assertNotIn("captions are in capitals", prompt)
        self.assertTrue(prompt.rstrip().endswith("}"))


class Deciding(unittest.TestCase):
    def test_a_loose_overlap_is_kept_only_on_the_donors_side(self):
        for overlap, stance, speaker, kept in (
                ("real", "agrees", "official", True), ("real", "no_position", "unclear", True), ("real", "opposes", "official", False),
                ("loose", "agrees", "official", True), ("loose", "agrees", "unclear", True), ("loose", "agrees", "public_comment", False),
                ("loose", "opposes", "official", False), ("loose", "mixed", "official", False), ("loose", "no_position", "official", False),
                ("none", "agrees", "official", False)):
            with self.subTest(overlap=overlap, stance=stance, speaker=speaker):
                self.assertEqual(pipeline.decide(dict(KEPT, overlap=overlap, stance=stance, speaker_type=speaker))[0], kept)


class FromFilterToReview(unittest.TestCase):
    def setUp(self):
        ctx = temp_database()
        ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        env = mock.patch.dict(os.environ, {"ADMIN_TOKEN": "tok-123", "FETCH_CONTACT_EMAIL": "maintainer@example.org",
                                           "PUBLISH_PAIRS": "hold"})
        env.start()
        self.addCleanup(env.stop)
        self.assertEqual(seed.run(reset=True), 0)
        a = article()
        with db.session(write=True) as conn:
            conn.execute("INSERT INTO news_articles (id, title, outlet, url, published_at, officials, quote, quote_speaker, "
                         "retrieved) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                             a["id"], a["title"], a["outlet"], a["url"], a["published_at"], db.json_value(a["officials"]),
                             a["quote"], a["quote_speaker"], a["retrieved"]))
        self.client = TestClient(app_module.create_app(), follow_redirects=False)
        self.client.post("/login", data={"token": "tok-123"})

    def run_worker(self, record):
        """The shortlist and the filter over the stored articles alone, with one answer from the model."""
        found, cfg = {}, worker.settings()
        state = worker.load_state()
        with mock.patch.object(worker, "load_state", return_value=(state[0], [], *state[2:])):
            _, _, counts = worker.step_shortlist(cfg, found)
        judge = mock.Mock(fatal=None)
        judge.judge_many.side_effect = lambda prompts: {k: dict(record) for k in prompts}
        with mock.patch.object(worker.judge_mod, "Judge", return_value=judge):
            outcome = worker.step_filter(cfg, found)
        self.assertEqual(outcome[0], "ok" if counts["sent_to_filter"] else "skipped", outcome)
        return counts

    def rows(self, table):
        with db.session() as conn:
            return conn.execute("SELECT * FROM %s WHERE article_id = 'n1' ORDER BY id" % table).fetchall()

    def test_a_kept_quotation_waits_then_is_published_naming_its_outlet(self):
        counts = self.run_worker(KEPT)
        self.assertEqual((counts["news_quotes_read"], counts["sent_from_news"]), (1, counts["sent_to_filter"]))
        row = self.rows("pairings")[0]
        self.assertEqual((row["status"], row["quote_text"], str(row["meeting_date"])), ("pending", QUOTE, "2026-12-20"))
        with db.session() as conn:
            self.assertEqual(spotcheck.problems(conn, row), [])
        queue = self.client.get("/review").text
        self.assertIn('I opened the <a href="https://outlet.example/n1"', queue)
        self.assertNotIn("transcript time </", queue)
        self.assertEqual(self.client.post("/review/%d/approve" % row["id"], data={}).status_code, 303)
        page = self.client.get(wording.current().url(row["slug"]))
        self.assertEqual(page.status_code, 200)
        for text in ("As quoted by The &lt;Outlet&gt;, 2026-12-20", 'href="https://outlet.example/n1"', "Tax &amp; homes",
                     "; article not checked", ">news article</a>"):
            self.assertIn(text, page.text)
        for text in ("City transcript", "Meeting recording", "caption transcript", "transcript time"):
            self.assertNotIn(text, page.text)
        self.assertIn("I opened it and the words match", self.client.get("/review").text)
        self.client.post("/review/%d/verify" % row["id"], data={"recording_checked": "on"})
        self.assertIn("verified by a human against the article on", self.client.get(wording.current().url(row["slug"])).text)
        self.assertEqual(self.run_worker(KEPT)["sent_from_news"], 0)  # judged once

    def test_a_dropped_quotation_keeps_its_reason_and_outlet(self):
        self.run_worker(dict(KEPT, overlap="loose", stance="no_position"))
        self.assertEqual(self.rows("pairings"), [])
        self.assertEqual(self.rows("dropped_pairs")[0]["quote_text"], QUOTE)
        self.assertIn("As quoted by The &lt;Outlet&gt;, 2026-12-20", self.client.get("/review/dropped").text)

    def test_a_looser_match_always_waits_and_says_so(self):
        with mock.patch.dict(os.environ, {"PUBLISH_PAIRS": "auto"}):
            self.run_worker(LOOSER)
        row = self.rows("pairings")[0]
        self.assertEqual(row["status"], "pending")
        topic = pipeline.confidence(row["card"])[1]
        self.assertEqual((topic["level"], topic["reason"][:13]), ("med", "Looser match:"))
        self.assertIn("take the same side on the broad subject as the donor's", row["card"]["reading"]["differs"])
        self.client.post("/review/%d/approve" % row["id"], data={})
        self.assertIn("Looser match</span>", self.client.get(wording.current().url(row["slug"])).text)
        self.assertEqual(self.client.get("/").text.count("Looser match</span>"), 1)  # and on no other card

    def test_a_recheck_moves_what_is_kept_now_and_leaves_the_rest(self):
        self.run_worker(dict(KEPT, overlap="loose", stance="no_position"))
        dropped = self.rows("dropped_pairs")
        self.assertTrue(dropped)
        self.assertEqual(self.run_worker(LOOSER)["sent_to_filter"], 0)
        kept = dropped[0]["candidate_key"]

        def answers(prompts):
            return {k: dict(LOOSER if k == kept else KEPT, overlap="loose", **({} if k == kept else {"stance": "no_position"})) for k in prompts}
        judge = mock.Mock(fatal=None)
        judge.judge_many.side_effect = answers
        state = worker.load_state()
        with mock.patch.object(worker.judge_mod, "Judge", return_value=judge), \
                mock.patch.object(worker, "load_state", return_value=(state[0], [], *state[2:])):
            outcomes = worker.recheck_loose(worker.settings())
        self.assertEqual([o[0] for o in outcomes], ["ok", "ok"])
        self.assertEqual([r["candidate_key"] for r in self.rows("pairings")], [kept])
        self.assertEqual([r["candidate_key"] for r in self.rows("dropped_pairs")], [r["candidate_key"] for r in dropped[1:]])

    def test_a_quotation_that_no_longer_matches_its_article_is_not_approved(self):
        self.run_worker(KEPT)
        row = self.rows("pairings")[0]
        with db.session(write=True) as conn:
            conn.execute("UPDATE news_articles SET quote = 'Other words' WHERE id = 'n1'")
        self.client.post("/review/%d/approve" % row["id"], data={})
        self.assertEqual(self.rows("pairings")[0]["status"], "pending")


if __name__ == "__main__":
    unittest.main()
