"""How often each card's page is opened: one number per card and week.

The weekly tally adds one to the row of the card and the week (starting Monday, UTC) on each page view that is not
the maintainer's. It keeps no address, referrer, browser or visitor id, and no count finer than a week.
"""

import datetime

from . import db, traits

VIEWS = traits.Trait("how-card-views-are-counted", "HOW_CARD_VIEWS_ARE_COUNTED", "weekly-tally-per-card",
                     traits.EACH_REQUEST)


def week_start(day):
    """The Monday of the ISO week the date falls in."""
    return day - datetime.timedelta(days=day.weekday())


def record_view(request, pairing_id):
    """The dispatch: counts one view of the card, the way the chosen option does."""
    traits.dispatch(VIEWS, request, {"weekly-tally-per-card": weekly_tally_per_card}, pairing_id)


def weekly_tally_per_card(pairing_id, today=None):
    with db.session(write=True) as conn:
        conn.execute("INSERT INTO page_views (pairing_id, week_start, views) VALUES (?, ?, 1) "
                     "ON CONFLICT (pairing_id, week_start) DO UPDATE SET views = views + 1",
                     (pairing_id, week_start(today or db.today())))
