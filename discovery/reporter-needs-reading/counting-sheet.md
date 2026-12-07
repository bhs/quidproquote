# Counting sheet and story log: weeks since the feedback route opened (filled as far as the sources allow)

**Kind of document: the early reading's blank sheet, filled in as far as the evidence allows.** The blank tables and counting rules are in `../early-reader-value-reading/first-reading-sheet.md`; the rules below are the same, so rows stay comparable. Every cell says whether it is a count, a zero that was observed, or *not read*. A cell marked *not read* is not a zero.

## What the sheet can and cannot hold today (4 December 2026)

- The feedback form, the admin queue (`/review/feedback`) and the weekly report (`/review/feedback/weekly`) exist in the repository. The migration that adds the `feedback` and `page_views` tables, and the merge that brought the route into the main branch, are dated 3 and 4 December 2026 (`pairing_site/migrations/003_feedback.sql`, git history). The first weekly bucket the site counts into, ISO week 2026-W49 (Monday 30 November to Sunday 6 December), is therefore still open, and no complete week of readings can exist.
- The queue and the weekly tally live in the deployed site's SQLite file. The repository holds no copy of it, no export and no address of the deployed site, so even the partial week was not read. (The queue and report are behind the maintainer's admin token.)
- `pairing_site/seed.py` writes **fictional** feedback entries and page views for demos (`DEMO_FEEDBACK`, `add_demo_feedback`, with example.org reply addresses and the outlet "Hoodline"). They must never be entered in the sheet below.

## Columns the sheet cannot fill from the site's own records

The maintainer has allowed a count of distinct visitors per day (value thrown away at day's end) and a count of the origin site per card per week. The site records neither today (`referrers-and-visit-counts.md`), so the sheet has no column for them yet; add two columns, "Distinct visitors per day" and "Origin sites per card", once a build records them. They will be empty for the weeks before that, and cannot be filled back.

## Weekly sheet

Columns follow the first reading sheet. "Views per card" is the site's own weekly tally per card (the maintainer's visits are excluded; crawlers and link-preview fetches are not, see `referrers-and-visit-counts.md`).

| Week (Mon to Sun) | State | Views per card (all cards / most-viewed card) | Feedback entries (corrections / requests / other) | Of those, from a self-identified reporter | 1 Stories citing the site | Reporters who used it | Notes |
|---|---|---|---|---|---|---|---|
| 2026-W49 (30 Nov to 6 Dec) | Open; route merged 3 to 4 Dec | not read | not read | not read | not read | none known | Week not finished |
| 2026-W50 (7 to 13 Dec) | Not started | not read | not read | not read | not read | none known | First complete week; reading due on Mon 14 Dec |
| 2026-W51 (14 to 20 Dec) | Not started | not read | not read | not read | not read | none known | |
| 2026-W52 (21 to 27 Dec) | Not started | not read | not read | not read | not read | none known | Holiday week; expect low traffic and slow newsroom response (my reading) |
| 2026-W53 (28 Dec to 3 Jan) | Not started | not read | not read | not read | not read | none known | Holiday week |

"Reporters who used it: none known" is the maintainer's statement, not a count: "No reporter has used it and I have none to ask." It is unchanged by anything read since.

## Story log (one row per piece)

| Date | Outlet | Reporter | Link | Card(s) used | How the site was named | How found |
|---|---|---|---|---|---|---|
| (no piece known) | | | | | | |

No story citing the site is known, and none could be searched for from the repository: it holds no address of the deployed site, and the site's pages brand it only as "Pairings" (`pairing_site/templates/base.html`), a generic word that a web search will not isolate. The card addresses, `/pairings/{slug}` on the deployed host, are the searchable string once the host is known (my reading). The words used for the card and the site are still open (`../pairing-name-options/`).

## How to take the first reading

1. On Monday 14 December 2026, open `/review/feedback/weekly` and copy W49 and W50 as shown, one row per week, in the table above. Copy the numbers as the page gives them; do not add the page's counts for different weeks together.
2. Mark each feedback entry that names an outlet or a way to reply as "self-identified"; the others are counted but are not assumed to be reporters.
3. Enter the readers' words from any entry in `reporter-interview-record.md`, in their own words.
4. Search the web and news for the site's name and card addresses each Monday and enter any piece in the story log, with how it was found.
5. Treat the first reading as at least four complete weeks (to the week ending 3 January 2027) before asking what a measure or threshold should be. With one-person traffic and holiday weeks, fewer weeks will mostly show noise (my reading).
