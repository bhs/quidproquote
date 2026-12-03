"""How often each card's page is opened: one number per card and week.

The weekly tally adds one to the row of the card and the week (starting Monday, UTC) on each page view that is not
the maintainer's. It keeps no address, referrer, browser or visitor id, and no count finer than a week.
"""

import collections
import datetime

from . import db, traits
from .no_view_counts import no_view_counts

VIEWS = traits.Trait("how-card-views-are-counted", "HOW_CARD_VIEWS_ARE_COUNTED", "weekly-tally-per-card",
                     traits.EACH_REQUEST)


def week_start(day):
    """The Monday of the ISO week the date falls in."""
    return day - datetime.timedelta(days=day.weekday())


# record: called with the card's id on a reader's view of its page; recorded: whether the weekly report has views to show.
Counting = collections.namedtuple("Counting", "record recorded")


def view_counting(request):
    """The dispatch: how card views are counted now, as a Counting (what to call on a view, and whether views are
    recorded for the weekly report to show)."""
    return traits.dispatch(VIEWS, request, {"weekly-tally-per-card": lambda: WEEKLY_TALLY,
                                            "no-view-counts": lambda: NO_VIEW_COUNTS})


def weekly_tally_per_card(pairing_id, today=None):
    with db.session(write=True) as conn:
        conn.execute("INSERT INTO page_views (pairing_id, week_start, views) VALUES (?, ?, 1) "
                     "ON CONFLICT (pairing_id, week_start) DO UPDATE SET views = views + 1",
                     (pairing_id, week_start(today or db.today())))


WEEKLY_TALLY = Counting(record=weekly_tally_per_card, recorded=True)
NO_VIEW_COUNTS = Counting(record=no_view_counts, recorded=False)
