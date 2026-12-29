"""The reference data the pipeline starts from, loaded from the discovery survey's files: the roster of officials
and their committees, the donor families and each donor's own stated priorities (read from the donors' pages and
re-checked then). Safe to run again: it fills what is missing and never overwrites a priority added through the
site. The roster is the one thing it replaces: nothing on the site edits it, so the database follows the file."""

import datetime
import json
import os

from . import db, sources

import collect  # noqa: E402  (discovery/official-funding-map: the roster table of officials' committees)


def _load(name):
    with open(os.path.join(sources.OFM_DATA, name), encoding="utf-8") as f:
        return json.load(f)


def put_source(conn, name, payload, retrieved=None):
    conn.execute(
        "INSERT INTO source_data (name, retrieved, payload) VALUES (?, ?, ?) "
        "ON CONFLICT (name) DO UPDATE SET retrieved = EXCLUDED.retrieved, payload = EXCLUDED.payload",
        (name, retrieved or db.today(), db.json_value(payload)))


def get_sources(conn):
    return {r["name"]: r["payload"] for r in conn.execute("SELECT name, payload FROM source_data")}


def in_office(committee, day):
    """Whether the official of a roster row holds the office on a day (a date or its ISO text)."""
    return committee.get("from", "") <= str(day)[:10] <= committee.get("until", "9999")


def ensure(conn):
    """Loads the families and the donors' statements when absent, and the roster when it is absent or differs from
    the file. Returns what it loaded."""
    have = {r["name"]: r["payload"] for r in conn.execute(
        "SELECT name, payload FROM source_data WHERE name IN ('committees', 'families')")}
    loaded = []
    roster = collect.committees_table(_load("committees_seed.json"))
    if have.get("committees") != roster:
        put_source(conn, "committees", roster)
        loaded.append("committees")
    if "families" not in have:
        put_source(conn, "families", _load("families.json"))
        loaded.append("families")
    statements = _load("priorities.json")["statements"]
    fams = {f["key"]: f for f in _load("families.json")["families"]}
    n = 0
    for s in statements:
        cur = conn.execute(
            "INSERT INTO donor_priorities (key, family, donor, url, section, text, page_date, retrieved, kind, added_by) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'survey') ON CONFLICT (key) DO NOTHING",
            (s["id"], s["family"], fams[s["family"]]["name"], s["url"], s.get("section") or "", s["text"],
             s.get("page_date") or "", s["retrieved"], s["kind"]))
        n += cur.rowcount
    if n:
        loaded.append("%d donor statements" % n)
    return loaded
