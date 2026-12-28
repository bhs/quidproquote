"""The front page's Trait, pairing-order: which pairing a reader meets first."""

from openfeature import api

from .orders import best_supported_first, newest_published


def pairing_order(conn):
    """The approved pairings in the order the front page lists them, and the sentence that states the rule (empty
    when none is stated). Today's Variation, newest-published, is what every value without a case of its own gets."""
    order = api.get_client().get_string_value("pairing-order", "newest-published")
    if order == "best-supported-first":
        return best_supported_first.arrange(conn)
    return newest_published.arrange(conn)
