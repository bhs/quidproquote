"""The front page's Trait, front-page-layout: how each pairing appears there."""

from openfeature import api

FULL_CARDS = "front_page/full_cards.html"
REASON_FIRST_LIST = "front_page/reason_first_list.html"
WORDS_SIDE_BY_SIDE = "front_page/words_side_by_side.html"


def front_page_layout():
    """The template that lists the pairings on the front page, inside index.html's #cards. Today's Variation,
    full-cards, is what every value without a case of its own gets."""
    layout = api.get_client().get_string_value("front-page-layout", "full-cards")
    if layout == "reason-first-list":
        return REASON_FIRST_LIST
    if layout == "words-side-by-side":
        return WORDS_SIDE_BY_SIDE
    return FULL_CARDS
