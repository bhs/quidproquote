"""The site's words for what a card shows, in one place.

A card is called a pairing, and spending by others is called outside spending, with the filing's own name
(independent expenditure, Form 496) beside it in the detail. pairing_unit() and outside_spending_term() hold those
words; current() puts them, and the sentences built from them, in one Words object that the templates (as `W` and
the `words` global) and the Python labels in pipeline.glance(), worker.py, status.py, spotcheck.py and app.py read.
To rename the unit, change it here; nothing else holds the name as a literal. Internal keys (the pairings table,
pairings_pending in the status counts) are not public words and stay as they are.

'card' names only the visual container (the CSS class, the element ids); no public sentence uses it for the unit.
"""

import collections

Unit = collections.namedtuple("Unit", "singular plural path")
Outside = collections.namedtuple("Outside", "term filing form")


# --------------------------------------------------------------------------- what a card is called

def pairing_unit():
    """Pairing. The public path is /pairings/<slug>."""
    return Unit(singular="pairing", plural="pairings", path="pairings")


# --------------------------------------------------------------------------- the term for outside spending

def outside_spending_term():
    """Outside spending, with the filing's own name (independent expenditure, Form 496) beside it in the detail."""
    return Outside(term="outside spending", filing="independent expenditure", form="Form 496")


# --------------------------------------------------------------------------- everything built from the choices

def upper_first(text):
    return text[:1].upper() + text[1:]


class Words:
    """The chosen words and the shared sentences built from them."""

    def __init__(self, unit, outside):
        self.unit, self.units, self.path = unit.singular, unit.plural, unit.path
        self.Unit, self.Units = upper_first(unit.singular), upper_first(unit.plural)
        self.outside, self.Outside = outside.term, upper_first(outside.term)
        self.outside_filing = ", ".join(part for part in (outside.filing, outside.form) if part)
        # what a first-time reader meets near the top of the front page, and again in the footer
        self.framing = ("A %s sets an official's exact words, the donor's stated priority and the "
                        "money given side by side. It is a reading, not a finding." % self.unit)
        self.reading_label = "Reading, not a finding."
        self.money = "Money given"
        self.money_by_committee = "Money given, by committee"
        self.title_tail = "San Francisco officials, donors' priorities and money"
        self.empty = "No %s has been approved yet." % self.unit
        self.no_match = "No %s matches this official and donor." % self.unit

    def count(self, n):
        return "%d %s shown" % (n, self.unit if n == 1 else self.units)

    def url(self, slug):
        return "/%s/%s" % (self.path, slug)


def current():
    """The words in force."""
    return Words(pairing_unit(), outside_spending_term())
