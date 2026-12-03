"""The option of the card-views switch that keeps no count: a card's page being opened is not recorded anywhere, and
the weekly report says so. It reads and writes nothing, so it needs no table of its own."""


def no_view_counts(pairing_id, today=None):
    """Counts nothing."""
    return None
