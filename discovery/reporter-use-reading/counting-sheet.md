# Counting sheet: four complete weeks of views, origins, tags, daily visitors and feedback

**Kind of document: the counting sheet, with nothing read into it.** The maintainer has not read the weekly report: "I haven't been reading these carefully because there aren't enough pairings." The deployed site's database and the admin report are not in the repository and no deployed address is given there, so no figure below is a count. Every cell is *not read*, which is not a zero. Counting rules are those of `../early-reader-value-reading/first-reading-sheet.md`.

## When each measure started

| Measure | Where the site counts it | Counted from |
|---|---|---|
| Views per card, per week | `pairing_site/views.py`, table `page_views` | 3 December 2026 (merge of the feedback route) |
| Feedback entries, kind, area, outlet, reply method | `pairing_site/feedback.py`, table `feedback` | 3 December 2026 |
| Arrival sites (host only) per card per week | `pairing_site/origins.py`, table `origin_counts`, kind `origin` | 8 December 2026 (merge), deployment date not stated (unverified) |
| Link tags (`?from=`) per card per week | same table, kind `tag` | as above |
| Arrivals sending neither, and crawlers/link previews, per card per week | same table, kinds `none` and `crawler` | as above |
| Distinct visitors per day, and crawler requests per day | table `daily_counts`; the day's hashes and salt are deleted at day's end | as above |

Cards the seed wrote and the maintainer's own visits are left out of the per-card counts, and demo feedback is left out of the report's counts. Returning visitors across days cannot be counted: the daily value is thrown away (my reading).

## Weekly sheet

| Week (Mon to Sun) | State on 8 Dec 2026 | Views per card | Arrival sites per card | Link tags per card | Distinct visitors per day | Feedback entries (corrections / requests / other) | Entries naming an outlet or leaving a reply method |
|---|---|---|---|---|---|---|---|
| 2026-W49 (30 Nov to 6 Dec) | Complete; feedback and views from 3 Dec only | not read | no counting | no counting | no counting | not read | not read |
| 2026-W50 (7 to 13 Dec) | Open; origins and daily counts began part-way | not read | not read | not read | not read | not read | not read |
| 2026-W51 (14 to 20 Dec) | Not started; first full week of all five | not read | not read | not read | not read | not read | not read |
| 2026-W52 (21 to 27 Dec) | Not started; holiday week | not read | not read | not read | not read | not read | not read |
| 2026-W53 (28 Dec to 3 Jan) | Not started; holiday week | not read | not read | not read | not read | not read | not read |
| 2027-W01 (4 to 10 Jan) | Not started; fourth full week of all five | not read | not read | not read | not read | not read | not read |

W49 has no origin or daily counting at all, and cannot be filled afterwards. Copy each week as the report shows it; do not add weeks together, and note the number of cards live that week, since the card set is about to change when the site covers the Bay Area.

## Reporters

| Signal | Count | Source |
|---|---|---|
| Reporters who wrote in | 0 | Maintainer: "No, none of these has happened" |
| Corrections from a reporter | 0 | same |
| Stories citing the site | 0 known | same; no web or news search was possible without a deployed address |
| Outreach channels used | none | Maintainer: "None: I have not reached out to any reporter" |
| Arrivals under a handed-out tag | none expected (not read) | no link has been handed out (my reading) |
| What reporters asked for or said they miss | none | nobody has said anything |

The maintainer's answers are statements, not figures read from the report; entries in the admin queue that the maintainer has not looked at would not be covered by them (my reading).

## Story log

| Date | Outlet | Reporter | Link | Card(s) used | How the site was named | How found |
|---|---|---|---|---|---|---|
| (no piece known) | | | | | | |

## How to take the reading

1. On Monday 11 January 2027, open `/review/feedback/weekly` and copy W50 to 2027-W01 as shown, one row each, into the table above.
2. Mark each feedback entry that names an outlet or leaves a way to reply (the form's optional fields; each can be switched off by a Trait, so check which were offered that week).
3. Copy any reporter's words into `../reporter-needs-reading/reporter-interview-record.md`, in their own words.
4. Search the web and news for the site's card addresses and enter any piece above.
5. Before reading arrival sites, list the hosts and mark which are news sites; no such list exists yet.
