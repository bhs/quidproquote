"""pairing-order, newest-published: the most recently published pairing first, with no rule stated."""


def arrange(conn):
    rows = conn.execute("SELECT id, slug, official, donor_name, card, published_at, recording_checked, "
                        "recording_checked_at, person_reviewed_at FROM pairings WHERE status = 'approved' "
                        "ORDER BY published_at DESC, id").fetchall()
    return rows, ""
