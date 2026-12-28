"""Probe of front-page-layout's words-side-by-side: a reader opens the front page of the seeded site.

    python -m unittest discover -s .peradapt/probes/words-side-by-side

The application sets the flag client up itself as it starts; the Variation is whatever its environment chooses."""

import html
import os
import re
import sys
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]

from fastapi.testclient import TestClient  # noqa: E402

from pairing_site import app as app_module, db, pipeline, seed, wording  # noqa: E402

from helpers import temp_database  # noqa: E402


def plain(markup):
    """The words a reader sees in a piece of the page."""
    return " ".join(html.unescape(re.sub(r"<[^>]*>", "", markup)).split())


def excerpt(cut):
    """A best sentence as the page quotes it, with a mark on each side where words were left out."""
    return " ".join(("\u201c%s%s%s\u201d" % ("\u2026 " if cut["before"] else "", cut["text"],
                                             " \u2026" if cut["after"] else "")).split())


class WordsSideBySide(unittest.TestCase):
    def test_each_pairing_shows_the_two_best_sentences_side_by_side(self):
        env = {"ADMIN_TOKEN": "tok-123", "FETCH_CONTACT_EMAIL": "maintainer@example.org"}
        words = wording.current()
        with mock.patch.dict(os.environ, env), temp_database():
            self.assertEqual(seed.run(reset=True), 0)
            with TestClient(app_module.create_app()) as client:
                page = client.get("/").text
                with db.session() as conn:
                    rows = conn.execute("SELECT slug, card FROM pairings WHERE status = 'approved'").fetchall()

        entries = {re.search(r'id="card-([^"]*)"', a).group(1): a
                   for a in re.findall(r"<article\b.*?</article>", page, re.S)}
        self.assertEqual(set(entries), {r["slug"] for r in rows})
        for row in rows:
            entry, card = entries[row["slug"]], row["card"]
            short = pipeline.front_entry(card, False, words)
            self.assertIn('href="%s"' % words.url(row["slug"]), entry)
            self.assertIn("Not yet reviewed by a person", entry)
            # the official's sentence, then the donor's, in the one two-column block
            sides = entry[entry.index('class="sides"'):]
            quotes = re.findall(r"<blockquote\b[^>]*>(.*?)</blockquote>", sides, re.S)
            self.assertEqual([plain(q) for q in quotes], [excerpt(short["quote"]), excerpt(short["stance"])])
            if short["quote"]["found"]:
                self.assertIn("<mark>", quotes[0])
            if not card["highlight"]:
                self.assertIn("Nothing shared", entry)
            self.assertEqual(entry.count('<ul class="lines"'), 1)
            self.assertEqual(entry.count('<span class="amt">'), len(card["money"]["committees"])
                             + len(card["money"].get("outside_spending") or []))
            # no summary sentence, chips or detail on the front page
            self.assertNotIn(" ".join(card["reading"]["in_common"].split()), plain(entry))
            self.assertNotIn('class="chip ', entry)
            self.assertNotIn("<details", entry)


if __name__ == "__main__":
    unittest.main()
