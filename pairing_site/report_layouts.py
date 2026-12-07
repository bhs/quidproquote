"""How the weekly report lays out the origin and daily visitor counts (see the switch in feedback.py).

A layout says which templates put the counts on the page, whether the per-card weekly table gets origin columns, and
how to work out the numbers its templates need from what the report already has: the feedback and views report, the
origins per card and week, and the distinct visitors per day (origins.py). Nothing here reads or stores anything
more than those counts: no address, browser or referring page.
"""

import collections
import datetime

from . import origins
from .views import week_start

WHERE_BELOW = "Origins and daily visitors follow the tables."
STRIP_DAYS = 14   # days in the small strip above the per-card table
LINE_LIMIT = 3    # origins (and tags) a card shows in its row
TOP_LIMIT = 5     # origins in the week summary

# template: included after the weekly tables ("" for none); before: included above them; columns: the per-card
# table gets origin columns; context: (report, origin_weeks, days) -> what the templates above need; where: the
# sentence of the page's introduction that says where the counts are.
Layout = collections.namedtuple("Layout", "template before columns context where",
                                defaults=("", False, None, WHERE_BELOW))


def newest_first_to_strip(days, limit=STRIP_DAYS):
    """The last `limit` counted days, oldest first, for a strip read from left to right."""
    return list(reversed(days[:limit]))


# --------------------------------------------------------------------------- origin columns per card

def origin_columns_per_card():
    """The per-card weekly table gains the top origins, the tags and (when kept) the crawlers' count as columns, and
    the daily visitors go in a small strip above it; no section follows the tables."""
    return Layout("", before="_report_strip.html", columns=True, context=origin_columns_context,
                  where="Each card's top origins and tags are columns of its row, and the visitors of the last days are in the strip above.")


def origin_columns_context(report, origin_weeks, days):
    """For each (week, card slug): the top origins (with the 'none sent' line, when counted), the top tags and the
    crawlers' count; and the strip of days. A week that has origins but no row in the weekly table is not shown."""
    index = {}
    for w in origin_weeks:
        for c in w["cards"]:
            lines = c["lines"]
            named = [(l["name"], l["views"]) for l in lines if l["kind"] == origins.ORIGIN][:LINE_LIMIT]
            none = [(l["name"], l["views"]) for l in lines if l["kind"] == origins.NONE]
            index[(w["week_start"], c["slug"])] = {
                "origins": named + none,
                "tags": [(l["name"], l["views"]) for l in lines if l["kind"] == origins.TAG][:LINE_LIMIT],
                "crawlers": sum(l["views"] for l in lines if l["kind"] == origins.CRAWLER),
            }
    return {"origin_index": index, "strip": newest_first_to_strip(days)}


# --------------------------------------------------------------------------- summary then detail

def summary_then_detail():
    """The report opens with a summary of its newest week (total visitors, top origins, the daily strip); the
    per-card detail follows as it is."""
    return Layout("_report_sections.html", before="_report_summary.html", context=summary_context,
                  where="A summary of the newest week opens the report; the per-card tables and the daily counts follow.")


def newest_week(report, origin_weeks, days):
    mondays = [w["week_start"] for w in report] + [w["week_start"] for w in origin_weeks] + \
              [week_start(d["day"]) for d in days]
    return max(mondays) if mondays else None


def summary_context(report, origin_weeks, days):
    monday = newest_week(report, origin_weeks, days)
    if monday is None:
        return {"summary": None}
    by_day = {d["day"]: d for d in days}
    strip = []
    for offset in range(7):
        day = monday + datetime.timedelta(days=offset)
        d = by_day.get(day, {})
        strip.append({"day": day, "visitors": d.get("visitors", 0), "crawlers": d.get("crawlers", 0)})
    totals = collections.Counter()
    for w in origin_weeks:
        if w["week_start"] != monday:
            continue
        for c in w["cards"]:
            for l in c["lines"]:
                if l["kind"] != origins.CRAWLER:
                    totals[(l["kind"], l["name"])] += l["views"]
    top = sorted(totals.items(), key=lambda kv: (-kv[1], origins.KIND_ORDER[kv[0][0]], kv[0][1]))[:TOP_LIMIT]
    return {"summary": {
        "label": origins.week_label(monday), "week_start": monday, "week_end": monday + datetime.timedelta(days=6),
        "visitors": sum(d["visitors"] for d in strip), "crawlers": sum(d["crawlers"] for d in strip),
        "top": [{"kind": kind, "name": name, "views": n} for (kind, name), n in top], "strip": strip}}
