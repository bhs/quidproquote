"""The summary that opens the weekly report: its newest week's visitors, top origins and daily strip.

It is worked out from what the report already has: the feedback and views report, the origins per card and week, and
the distinct visitors per day (origins.py). Nothing here reads or stores anything more than those counts: no address,
browser or referring page.
"""

import collections
import datetime

from . import origins
from .views import week_start

TOP_LIMIT = 5     # origins in the summary


def newest_week(report, origin_weeks, days):
    mondays = [w["week_start"] for w in report] + [w["week_start"] for w in origin_weeks] + \
              [week_start(d["day"]) for d in days]
    return max(mondays) if mondays else None


def newest_week_summary(report, origin_weeks, days):
    """The numbers _report_summary.html shows, or None when nothing has been counted."""
    monday = newest_week(report, origin_weeks, days)
    if monday is None:
        return None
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
    return {
        "label": origins.week_label(monday), "week_start": monday, "week_end": monday + datetime.timedelta(days=6),
        "visitors": sum(d["visitors"] for d in strip), "crawlers": sum(d["crawlers"] for d in strip),
        "top": [{"kind": kind, "name": name, "views": n} for (kind, name), n in top], "strip": strip}
