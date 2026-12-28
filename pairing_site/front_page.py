"""The front page's Trait, front-page-layout: how each pairing appears there."""

from openfeature import api

FULL_CARDS = "front_page/full_cards.html"
REASON_FIRST_LIST = "front_page/reason_first_list.html"


def front_page_layout():
    """The template that lists the pairings on the front page, inside index.html's #cards. Today's Variation,
    full-cards, is what every value without a case of its own gets."""
    layout = api.get_client().get_string_value("front-page-layout", "full-cards")
    if layout == "reason-first-list":
        return REASON_FIRST_LIST
    return FULL_CARDS
