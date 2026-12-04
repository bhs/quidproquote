"""The site's words for what a card shows, in one place.

Two choices are open and each has its options built in:

    what a card is called   WHAT_A_CARD_IS_CALLED    pairing (default), card, comparison,
                                quote-money-correlation
    term for outside spending   TERM_FOR_OUTSIDE_SPENDING    outside-spending (default), third-party-spending,
                                independent-expenditure

Each option is one function that returns its words; unit_option() and outside_option() are the only places
that ask which option is in force (through traits.dispatch). current() puts the chosen words, and the sentences
built from them, in one Words object that the templates (as `W` and the `words` global) and the Python labels
in pipeline.glance(), worker.py, status.py, spotcheck.py and app.py read. To rename the unit, add an option
here; nothing else holds the name as a literal. Internal keys (the pairings table, pairings_pending in the
status counts) are not public words and stay as they are.

'card' names only the visual container (the CSS class, the element ids); no public sentence uses it for the unit.
"""

import collections

from . import traits

UNIT_TRAIT = traits.Trait("what-a-card-is-called", "WHAT_A_CARD_IS_CALLED", "pairing", traits.EACH_REQUEST)
OUTSIDE_TRAIT = traits.Trait("term-for-outside-spending", "TERM_FOR_OUTSIDE_SPENDING", "outside-spending",
                             traits.EACH_REQUEST)

Unit = collections.namedtuple("Unit", "singular plural path framing", defaults=(None,))  # framing: its own front-page line
Outside = collections.namedtuple("Outside", "term filing form gloss", defaults=("",))  # gloss: short words beside the term in the glance line; filing "" when the term is the filing's own name


# --------------------------------------------------------------------------- what a card is called

def pairing_unit():
    """Pairing. The public path stays /pairings/<slug>."""
    return Unit(singular="pairing", plural="pairings", path="pairings")


def card_unit():
    """Card. The public path moves to /cards/<slug>; /pairings/<slug> redirects to it."""
    return Unit(singular="card", plural="cards", path="cards")


def comparison_unit():
    """Comparison. The public path moves to /comparisons/<slug>; /pairings/<slug> redirects to it. Its front-page
    line says each comparison sets an official's words, a donor's priority and the money side by side."""
    return Unit(singular="comparison", plural="comparisons", path="comparisons",
                framing="Each comparison sets an official's exact words, a donor's stated priority and the money "
                        "given side by side. It is a reading, not a finding.")


def quote_money_correlation_unit():
    """Quote/Money Correlation. The public path moves to /quote-money-correlations/<slug>; the other paths redirect
    to it. The name is a proper noun, so it keeps its capitals mid-sentence; the front-page line is the shared one."""
    return Unit(singular="Quote/Money Correlation", plural="Quote/Money Correlations",
                path="quote-money-correlations")


UNIT_OPTIONS = {"pairing": pairing_unit, "card": card_unit, "comparison": comparison_unit,
                "quote-money-correlation": quote_money_correlation_unit}


def unit_option(request=None):
    """The unit's words in force. The choice is made per request, so a request's mark can give it another option."""
    return traits.dispatch(UNIT_TRAIT, request, UNIT_OPTIONS)


# --------------------------------------------------------------------------- the term for outside spending

def outside_spending_term():
    """Outside spending, with the filing's own name (independent expenditure, Form 496) beside it in the detail."""
    return Outside(term="outside spending", filing="independent expenditure", form="Form 496")


def third_party_spending_term():
    """Third-party spending, the Ethics Commission's term, with the filing's own name beside it in the detail."""
    return Outside(term="third-party spending", filing="independent expenditure", form="Form 496")


def independent_expenditure_term():
    """Independent expenditure, the filing's own term everywhere, with 'spending by others' as a short gloss
    beside it in the glance line. The detail box adds only the form, since the term already is the filing's name."""
    return Outside(term="independent expenditure", filing="", form="Form 496", gloss="spending by others")


OUTSIDE_OPTIONS = {"outside-spending": outside_spending_term, "third-party-spending": third_party_spending_term,
                   "independent-expenditure": independent_expenditure_term}


def outside_option(request=None):
    """The words for spending by others in force, chosen per request like the unit."""
    return traits.dispatch(OUTSIDE_TRAIT, request, OUTSIDE_OPTIONS)


# --------------------------------------------------------------------------- everything built from the choices

def upper_first(text):
    return text[:1].upper() + text[1:]


class Words:
    """The chosen words and the shared sentences built from them."""

    def __init__(self, unit, outside):
        self.unit, self.units, self.path = unit.singular, unit.plural, unit.path
        self.Unit, self.Units = upper_first(unit.singular), upper_first(unit.plural)
        self.paths = tuple(sorted({make().path for make in UNIT_OPTIONS.values()}))
        self.outside, self.Outside = outside.term, upper_first(outside.term)
        self.outside_filing = ", ".join(part for part in (outside.filing, outside.form) if part)
        self.outside_label = "%s (%s)" % (self.Outside, outside.gloss) if outside.gloss else self.Outside  # the glance line's label
        # what a first-time reader meets near the top of the front page, and again in the footer
        self.framing = unit.framing or ("A %s sets an official's exact words, the donor's stated priority and the "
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


def current(request=None):
    """The words in force for this request (or, with none, for the process)."""
    return Words(unit_option(request), outside_option(request))
