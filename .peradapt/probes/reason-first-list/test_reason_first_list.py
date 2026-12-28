"""Probe of front-page-layout's reason-first-list: a reader opens the front page of the seeded site.

    python -m unittest discover -s .peradapt/probes/reason-first-list

The application sets the flag client up itself as it starts; the Variation is whatever its environment chooses."""

import os
import re
import sys
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]

from fastapi.testclient import TestClient  # noqa: E402

from pairing_site import app as app_module, db, seed, wording  # noqa: E402

from helpers import temp_database  # noqa: E402


class ReasonFirstList(unittest.TestCase):
    def test_each_pairing_is_a_compact_row_that_leads_with_the_reading(self):
        env = {"ADMIN_TOKEN": "tok-123", "FETCH_CONTACT_EMAIL": "maintainer@example.org"}
        words = wording.current()
        with mock.patch.dict(os.environ, env), temp_database():
            self.assertEqual(seed.run(reset=True), 0)
            with TestClient(app_module.create_app()) as client:
                page = client.get("/").text
                with db.session() as conn:
                    rows = conn.execute("SELECT slug, card FROM pairings WHERE status = 'approved'").fetchall()
                entries = dict((re.search(r'id="card-([^"]*)"', a).group(1), a)
                               for a in re.findall(r"<article\b.*?</article>", page, re.S))
                self.assertEqual(set(entries), {r["slug"] for r in rows})
                for row in rows:
                    entry, card = entries[row["slug"]], row["card"]
                    link = 'href="%s"' % words.url(row["slug"])
                    self.assertIn(link, entry)
                    self.assertEqual(client.get(words.url(row["slug"])).status_code, 200)
                    # the reading comes first, labelled and with its writer, before the names
                    lead = entry[:entry.index(link)]
                    self.assertIn(words.reading_label, lead)
                    self.assertIn("Written by a person.", lead)
                    self.assertIn("Same ", lead)
                    self.assertIn("Not yet reviewed by a person", entry)
                    if not card["highlight"]:
                        self.assertIn("Nothing shared", entry)
                    self.assertEqual(entry.count('<span class="amt">'), len(card["money"]["committees"])
                                     + len(card["money"].get("outside_spending") or []))
                    # quotes and chips are left to the pairing's page
                    self.assertNotIn("<blockquote", entry)
                    self.assertNotIn('class="chip ', entry)
                    self.assertNotIn("<details", entry)


if __name__ == "__main__":
    unittest.main()
