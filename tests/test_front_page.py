"""The front page under each declared Variation of front-page-layout, and the short front-page entry."""

import json
import os
import re
import tempfile
import unittest
from unittest import mock

from openfeature import api
from openfeature.provider.no_op_provider import NoOpProvider

from pairing_site import db, flags, pipeline, wording

import test_site
import test_wording

TRAIT = "front-page-layout"
DECLARATION = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".peradapt", "traits.json")


def declared_variations():
    with open(DECLARATION, encoding="utf-8") as file:
        trait = next(t for t in json.load(file)["traits"] if t["name"] == TRAIT)
    return [v["value"] for v in trait["variations"]]


class Layouts(test_site.SiteCase):
    def render(self, variation):
        """The front page with the Variation chosen by a flag definition file."""
        definitions = {"flags": {TRAIT: {"state": "ENABLED", "variants": {variation: variation},
                                         "defaultVariant": variation}}}
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "flags.json")
            with open(path, "w", encoding="utf-8") as file:
                json.dump(definitions, file)
            with mock.patch.dict(os.environ, {"FLAGD_OFFLINE_FLAG_SOURCE_PATH": path}), \
                    mock.patch.object(flags.logs, "emit"):
                end = flags.start()
            try:
                return self.client.get("/").text
            finally:
                end()
                api.set_provider(NoOpProvider())

    def approved_rows(self):
        with db.session() as conn:
            return conn.execute("SELECT slug, card FROM pairings WHERE status = 'approved'").fetchall()

    def test_every_variation_keeps_the_constraints(self):
        rows = self.approved_rows()
        words = wording.current()
        for variation in declared_variations():
            with self.subTest(variation=variation):
                page = self.render(variation)
                text = test_wording.visible(page)
                self.assertIn(words.framing, text)
                self.assertIn(words.reading_label, text)
                entries = {re.search(r'id="card-([^"]*)"', a).group(1): a
                           for a in re.findall(r"<article\b.*?</article>", page, re.S)}
                self.assertEqual(set(entries), {r["slug"] for r in rows})
                for row in rows:
                    card, entry = row["card"], entries[row["slug"]]
                    self.assertIn('class="card"', entry)
                    self.assertIn('data-official="%s"' % card["official"]["name"], entry)
                    self.assertIn('data-donor="%s"' % card["donor"]["name"], entry)
                    # no sums: each amount shown large is a committee's own total or an outside spending entry's
                    stored = {m["schedule_a_total_text"] for m in card["money"]["committees"]}
                    stored |= {o["amount_text"] for o in card["money"].get("outside_spending") or []}
                    shown = set(re.findall(r'<span class="amt">([^<]*)</span>', entry))
                    self.assertTrue(shown)
                    self.assertLessEqual(shown, stored)


class Entry(unittest.TestCase):
    def test_a_short_entry_holds_the_stored_reading_and_keeps_money_lines_apart(self):
        card = test_wording.card_with_outside_spending()
        card["official"] = {"name": "A"}
        card["reading"] = {"in_common": "Both name Prop H."}
        card["money"]["committees"].append({"kind": "ballot-measure committee", "committee": "Yes on H",
                                            "schedule_a_total_text": "$2,500"})
        entry = pipeline.front_entry(card)
        self.assertEqual((entry["official"], entry["donor"], entry["recording_checked"], entry["in_common"]),
                         ("A", "Chamber", False, "Both name Prop H."))
        self.assertEqual(entry["quote"]["text"], "I support Prop H.")
        self.assertEqual(entry["stance"]["text"], "The Chamber backs Prop H.")
        self.assertEqual([m["amount"] for m in entry["money"]], ["$10,000", "$2,500"])
        self.assertEqual([o["amount"] for o in entry["outside"]], ["$5,000"])


if __name__ == "__main__":
    unittest.main()
