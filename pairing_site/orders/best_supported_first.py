"""pairing-order, best-supported-first: ordered by what each card already records. More shared words first, then
verified by a human, then less doubt about the speaker, then a firmer money tie, then newest. Each row gets
"placed_by", the facts that placed it. No score is made and no dollar amount is read."""

from .. import pipeline

RULE = ("Order: more words shared by the official's quote and the donor's words first, then pairings verified by a "
        "human, then less doubt about who is speaking, then a firmer money tie, then the newest. Dollar amounts do "
        "not affect the order.")
TIE_RANK = {"high": 0, "med": 1, "low": 2}
TIE_WORDS = {"high": "high", "med": "medium", "low": "low"}


def _facts(row):
    """What the rule reads from one pairing."""
    card = row["card"]
    return (len(card["highlight"]), bool(row["recording_checked"]), card["speaker_credit"]["doubt"],
            pipeline.tie_level(card["donor"]["tie"]["text"]))


def _support(row):
    shared, verified, doubt, tie = _facts(row)
    return -shared, not verified, pipeline.DOUBT_ORDER.get(doubt, len(pipeline.DOUBT_ORDER)), TIE_RANK[tie]


def _placed_by(row):
    shared, verified, doubt, tie = _facts(row)
    return ("Placed by: %d shared word%s; %s; doubt about the speaker: %s; money tie: %s; published %s." % (
        shared, "" if shared == 1 else "s", "verified by a human" if verified else "not verified by a human", doubt,
        TIE_WORDS[tie], row["published_at"] or "on an unrecorded date"))


def arrange(conn):
    rows = conn.execute("SELECT id, slug, official, donor_name, card, published_at, recording_checked, "
                        "recording_checked_at, person_reviewed_at FROM pairings WHERE status = 'approved' "
                        "ORDER BY published_at DESC, id").fetchall()
    rows.sort(key=_support)  # stable: equals stay newest first
    for row in rows:
        row["placed_by"] = _placed_by(row)
    return rows, RULE
