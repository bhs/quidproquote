"""Probe of pairing-order's best-supported-first: a reader opens the front page of a site with six pairings, each
placed above the next by one step of the rule.

    python -m unittest discover -s .peradapt/probes/best-supported-first

The application sets the flag client up itself as it starts; the Variation is whatever its environment chooses."""

import os
import re
import sys
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]

from fastapi.testclient import TestClient  # noqa: E402

from pairing_site import app as app_module, db, seed  # noqa: E402

from helpers import temp_database  # noqa: E402

# (shared words, verified, doubt about the speaker, how the money tie reads, day published), in the order expected
SUPPORT = (
    (2, False, "medium", "by name only", 1),  # more shared words
    (1, True, "medium", "by name only", 2),   # then verified by a human
    (1, False, "low", "by name only", 3),     # then less doubt about the speaker
    (1, False, "medium", "by Filers id", 4),  # then a firmer money tie
    (1, False, "medium", "by name only", 6),  # then the newer of two equals
    (1, False, "medium", "by name only", 5),
)


class BestSupportedFirst(unittest.TestCase):
    def arrange_pairings(self):
        """Gives six pairings the facts in SUPPORT and returns their slugs in that order."""
        with db.session(write=True) as conn:
            rows = conn.execute("SELECT id, slug, card FROM pairings ORDER BY status <> 'approved', id LIMIT 6").fetchall()
            self.assertEqual(len(rows), 6)
            conn.execute("UPDATE pairings SET status = 'pending' WHERE status = 'approved'")
            for row, (shared, verified, doubt, tie, day) in zip(rows, SUPPORT):
                card = row["card"]
                card["highlight"] = ["transit", "housing"][:shared]
                card["speaker_credit"]["doubt"] = doubt
                card["donor"]["tie"]["text"] = "Givers recognised %s." % tie
                conn.execute("UPDATE pairings SET status = 'approved', card = ?, recording_checked = ?, "
                             "recording_checked_at = ?, published_at = ? WHERE id = ?",
                             (db.json_value(card), verified, db.now() if verified else None,
                              "2026-01-%02d" % day, row["id"]))
        return [row["slug"] for row in rows]

    def test_the_best_supported_pairing_comes_first_and_says_why(self):
        env = {"ADMIN_TOKEN": "tok-123", "FETCH_CONTACT_EMAIL": "maintainer@example.org"}
        with mock.patch.dict(os.environ, env), temp_database():
            self.assertEqual(seed.run(reset=True), 0)
            expected = self.arrange_pairings()
            with TestClient(app_module.create_app()) as client:
                page = client.get("/").text

        entries = re.findall(r"<article\b.*?</article>", page, re.S)
        self.assertEqual([re.search(r'id="card-([^"]*)"', a).group(1) for a in entries], expected)
        rule = re.search(r'id="order-rule">([^<]*)<', page)
        self.assertIsNotNone(rule)
        self.assertLess(rule.start(), page.index('id="cards"'))
        self.assertIn("Dollar amounts do not affect the order", rule.group(1))
        for entry, (shared, verified, doubt, tie, day) in zip(entries, SUPPORT):
            facts = re.search(r'class="small placed-by">([^<]*)<', entry).group(1)
            self.assertIn("%d shared word" % shared, facts)
            self.assertIn("verified by a human" if verified else "not verified by a human", facts)
            self.assertIn("doubt about the speaker: %s" % doubt, facts)
            self.assertIn("money tie: %s" % ("high" if tie == "by Filers id" else "low"), facts)
            self.assertIn("published 2026-01-%02d" % day, facts)


if __name__ == "__main__":
    unittest.main()
