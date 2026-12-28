"""The front page's Trait, front-page-layout: how each pairing appears there."""

from openfeature import api

FULL_CARDS = "front_page/full_cards.html"


def front_page_layout():
    """The template that lists the pairings on the front page, inside index.html's #cards. The only Variation is
    today's, full-cards, so it is what every value read gets."""
    api.get_client().get_string_value("front-page-layout", "full-cards")
    return FULL_CARDS
