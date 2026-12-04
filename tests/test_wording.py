"""The words of the site: each option's code, the reader that picks an option, and the public pages and the review
screen under the option in force (whichever the environment chose): one name for what a card shows, no word that
puts money first or hints at a cause, and the same framing line on the front page and in the footer."""

import os
import re
import unittest
from html.parser import HTMLParser
from unittest import mock

from pairing_site import db, pipeline, traits, wording

import test_site

PUBLIC_NAME_WORDS = {"card", "cards", "pair", "pairs", "pairing", "pairings"}
BANNED = ("pay-to-play", "pay to play", "money trail", "follow the money", "bankroll", "quid pro quo", "money in,")
DATA_CLASSES = {"quote", "bubble", "strip", "chips", "checklist", "cue", "sources"}  # the sources' own words, not the site's
VOID = {"meta", "link", "input", "br", "hr", "img"}


class VisibleText(HTMLParser):
    """The words a reader sees, leaving out quotes and the other regions that hold the sources' own words."""

    def __init__(self):
        super().__init__()
        self.stack, self.parts = [], []

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        classes = set((dict(attrs).get("class") or "").split())
        self.stack.append((tag, tag in ("script", "style", "blockquote") or bool(classes & DATA_CLASSES)))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if not any(skip for _, skip in self.stack):
            self.parts.append(data)

    def text(self):
        return re.sub(r"\s+", " ", " ".join(self.parts))


def visible(html_text):
    parser = VisibleText()
    parser.feed(html_text)
    return parser.text()


def all_words():
    return [wording.Words(unit(), wording.outside_spending_term()) for unit in wording.UNIT_OPTIONS.values()]


def card_with_outside_spending():
    return {"speaker_credit": {"doubt": "low", "reason": "the cue names the surname"}, "highlight": ["Prop H"],
            "quote": {"text": "I support Prop H."},
            "donor": {"name": "Chamber", "tie": {"text": "Tie to the donor recognised by Filers id: A1 (Chamber)."},
                      "statements": [{"section": "Prop H", "text": "The Chamber backs Prop H.", "kind": "policy page",
                                      "whose_words": "", "url": "https://example.org"}]},
            "money": {"committees": [{"kind": "officeholder committee", "committee": "Friends of A",
                                      "schedule_a_total_text": "$10,000"}],
                      "outside_spending": [{"amount_text": "$5,000", "spender": "Example PAC", "stance": "supporting"}]}}


class OptionCode(unittest.TestCase):
    def test_the_pairing_option_names_the_unit_and_keeps_the_path(self):
        unit = wording.pairing_unit()
        self.assertEqual((unit.singular, unit.plural, unit.path), ("pairing", "pairings", "pairings"))
        words = wording.Words(unit, wording.outside_spending_term())
        self.assertEqual((words.Unit, words.Units), ("Pairing", "Pairings"))
        self.assertEqual(words.url("a-b"), "/pairings/a-b")
        self.assertEqual(words.count(1), "1 pairing shown")
        self.assertEqual(words.count(5), "5 pairings shown")
        self.assertEqual(words.empty, "No pairing has been approved yet.")

    def test_the_card_option_names_the_unit_card_and_moves_the_path(self):
        unit = wording.card_unit()
        self.assertEqual((unit.singular, unit.plural, unit.path), ("card", "cards", "cards"))
        words = wording.Words(unit, wording.outside_spending_term())
        self.assertEqual((words.Unit, words.Units), ("Card", "Cards"))
        self.assertEqual(words.url("a-b"), "/cards/a-b")
        self.assertEqual(words.count(1), "1 card shown")
        self.assertEqual(words.count(5), "5 cards shown")
        self.assertEqual(words.empty, "No card has been approved yet.")
        self.assertEqual(words.framing, "A card sets an official's exact words, the donor's stated priority and the "
                                        "money given side by side. It is a reading, not a finding.")
        self.assertNotIn("pairing", " ".join([words.framing, words.empty, words.no_match, words.count(2)]).lower())

    def test_the_comparison_option_names_the_unit_comparison_and_says_it_in_the_lede(self):
        unit = wording.comparison_unit()
        self.assertEqual((unit.singular, unit.plural, unit.path), ("comparison", "comparisons", "comparisons"))
        words = wording.Words(unit, wording.outside_spending_term())
        self.assertEqual((words.Unit, words.Units), ("Comparison", "Comparisons"))
        self.assertEqual(words.url("a-b"), "/comparisons/a-b")
        self.assertEqual(words.count(1), "1 comparison shown")
        self.assertEqual(words.count(5), "5 comparisons shown")
        self.assertEqual(words.framing, "Each comparison sets an official's exact words, a donor's stated priority "
                                        "and the money given side by side. It is a reading, not a finding.")
        self.assertNotIn("pairing", " ".join([words.framing, words.empty, words.no_match]).lower())

    def test_the_quote_money_correlation_option_names_the_unit_and_keeps_the_framing_free_of_cause(self):
        unit = wording.quote_money_correlation_unit()
        self.assertEqual((unit.singular, unit.plural, unit.path),
                         ("Quote/Money Correlation", "Quote/Money Correlations", "quote-money-correlations"))
        words = wording.Words(unit, wording.outside_spending_term())
        self.assertEqual((words.Unit, words.Units), ("Quote/Money Correlation", "Quote/Money Correlations"))
        self.assertEqual(words.url("a-b"), "/quote-money-correlations/a-b")
        self.assertEqual(words.count(1), "1 Quote/Money Correlation shown")
        self.assertEqual(words.count(5), "5 Quote/Money Correlations shown")
        self.assertEqual(words.framing, "A Quote/Money Correlation sets an official's exact words, the donor's stated "
                                        "priority and the money given side by side. It is a reading, not a finding.")
        text = " ".join([words.framing, words.empty, words.no_match, words.count(2)]).lower()
        for word in ("pairing", "potential influence", "alignment", "because", "caus", "led to", "bought"):
            self.assertNotIn(word, text)

    def test_every_unit_option_is_reachable_by_its_path_and_the_others_redirect(self):
        self.assertEqual({make().path for make in wording.UNIT_OPTIONS.values()},
                         {"pairings", "cards", "comparisons", "quote-money-correlations"})

    def test_the_outside_spending_option_gives_the_plain_term_and_the_filing_name(self):
        term = wording.outside_spending_term()
        self.assertEqual(term.term, "outside spending")
        words = wording.Words(wording.pairing_unit(), term)
        self.assertEqual((words.outside, words.Outside), ("outside spending", "Outside spending"))
        self.assertEqual(words.outside_filing, "independent expenditure, Form 496")

    def test_the_third_party_spending_option_uses_the_commissions_term_and_the_filing_name(self):
        term = wording.third_party_spending_term()
        words = wording.Words(wording.pairing_unit(), term)
        self.assertEqual((words.outside, words.Outside), ("third-party spending", "Third-party spending"))
        self.assertEqual(words.outside_filing, "independent expenditure, Form 496")
        self.assertEqual(pipeline.glance(card_with_outside_spending(), False, words)["outside"][0]["label"],
                         "Third-party spending")

    def test_the_independent_expenditure_option_uses_the_filing_term_with_a_gloss_in_the_glance(self):
        term = wording.independent_expenditure_term()
        words = wording.Words(wording.pairing_unit(), term)
        self.assertEqual((words.outside, words.Outside), ("independent expenditure", "Independent expenditure"))
        self.assertEqual(words.outside_filing, "Form 496")
        self.assertEqual(pipeline.glance(card_with_outside_spending(), False, words)["outside"],
                         [{"label": "Independent expenditure (spending by others)", "amount": "$5,000",
                           "note": "Example PAC, supporting; apart from the committee lines"}])

    def test_every_outside_option_is_one_function_and_none_carries_a_banned_word(self):
        self.assertEqual(set(wording.OUTSIDE_OPTIONS),
                         {"outside-spending", "third-party-spending", "independent-expenditure"})
        for make in wording.OUTSIDE_OPTIONS.values():
            words = wording.Words(wording.pairing_unit(), make())
            self.assertFalse([b for b in BANNED if b in " ".join((words.outside_label, words.outside_filing)).lower()])

    def test_the_framing_line_says_what_is_set_side_by_side_and_that_it_is_a_reading(self):
        line = wording.Words(wording.pairing_unit(), wording.outside_spending_term()).framing
        self.assertEqual(line, "A pairing sets an official's exact words, the donor's stated priority and the money "
                               "given side by side. It is a reading, not a finding.")

    def test_the_glance_names_outside_spending_with_the_site_term(self):
        words = wording.Words(wording.pairing_unit(), wording.outside_spending_term())
        self.assertEqual(pipeline.glance(card_with_outside_spending(), False, words)["outside"],
                         [{"label": "Outside spending", "amount": "$5,000",
                           "note": "Example PAC, supporting; apart from the committee lines"}])

    def test_no_option_word_or_label_carries_a_banned_word(self):
        for words in all_words():
            for text in (words.framing, words.money, words.money_by_committee, words.reading_label, words.empty,
                         words.no_match, words.outside_filing):
                self.assertFalse([b for b in BANNED if b in text.lower()], text)


class Dispatch(unittest.TestCase):
    """The two dispatches of the words take the option from the request's mark, through the Trait Reader."""

    def test_each_option_is_reached_through_its_dispatch_with_the_request(self):
        header = "X-Options"
        with mock.patch.dict(os.environ, {traits.HEADER_ENV: header}):
            for option, make in wording.UNIT_OPTIONS.items():
                request = mock.Mock(headers={header: "what-a-card-is-called=%s" % option})
                self.assertEqual(wording.unit_option(request), make())
            for option, make in wording.OUTSIDE_OPTIONS.items():
                request = mock.Mock(headers={header: "term-for-outside-spending=%s" % option})
                self.assertEqual(wording.outside_option(request), make())


class Pages(test_site.SiteCase):
    def assert_clean(self, page_text, where):
        text = visible(page_text)
        low = text.lower()
        self.assertFalse([b for b in BANNED if b in low], "%s: a banned word in %r" % (where, text[:200]))
        found = {w.lower() for w in re.findall(r"[A-Za-z]+", text) if w.lower() in PUBLIC_NAME_WORDS}
        names = [{u().singular, u().plural} for u in wording.UNIT_OPTIONS.values()]
        self.assertTrue(any(found <= n for n in names), "%s: mixed names %s" % (where, sorted(found)))
        return text

    def test_front_page_uses_one_name_and_the_framing_line_twice(self):
        page = self.client.get("/").text
        text = self.assert_clean(page, "front page")
        self.assertTrue(any(text.count(w.framing) == 2 for w in all_words()), text[:300])
        before_cards = visible(page[:page.index('<article class="card"')])
        self.assertTrue(any(w.framing in before_cards for w in all_words()))
        self.assertNotIn(">Money in", page)

    def test_a_card_page_uses_one_name(self):
        res = self.client.get(self.card_url("lurie-chamber-muni"))
        self.assertEqual(res.status_code, 200)
        self.assert_clean(res.text, "card page")
        self.assertIn("Money given, by committee", res.text)

    def test_the_other_names_paths_redirect_to_the_one_in_force(self):
        current = self.card_url("lurie-chamber-muni")
        for path in wording.current().paths:
            old = "/%s/lurie-chamber-muni" % path
            res = self.client.get(old)
            if old == current:
                self.assertEqual(res.status_code, 200)
            else:
                self.assertEqual((res.status_code, res.headers["location"]), (301, current))

    def test_the_review_screen_uses_one_name_and_the_dropped_list_follows_it(self):
        self.sign_in()
        review = self.client.get("/review")
        self.assertEqual(review.status_code, 200)
        self.assert_clean(review.text, "review screen")
        dropped = visible(self.client.get("/review/dropped").text)
        self.assertTrue(any("Dropped %s" % w.units in dropped for w in all_words()))

    def test_the_status_summary_uses_the_name(self):
        body = self.client.get("/status").json()
        self.assertTrue(any(body["service"] == "%s worker" % w.unit for w in all_words()))
        self.assertIn("pairings_approved", body["counts"])  # an internal key, unchanged

    def test_a_card_with_outside_spending_shows_the_filing_name_in_its_detail(self):
        with db.session() as conn:
            rows = conn.execute("SELECT slug, card FROM pairings WHERE status = 'approved'").fetchall()
        for slug in [r["slug"] for r in rows if r["card"]["money"].get("outside_spending")]:
            text = visible(self.client.get(self.card_url(slug)).text)
            words = wording.current()
            self.assertIn("%s, kept apart (%s;" % (words.Outside, words.outside_filing), text)


if __name__ == "__main__":
    unittest.main()
