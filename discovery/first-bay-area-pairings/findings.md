# First Bay Area pairings: five complete San José pairings built from the city's own sources

**Kind of hop: a survey** (of San José's transcripts, minutes, filings and donor pages), ending in five assembled pairings. Read on 2026-12-11.

**Five real pairings were built for San José**, each joining a councilmember's exact words from the city's caption transcript (with date, start time from the minutes, agenda item and PDF page), the speaker's credit with its doubt, the donor's own stated priority with link and retrieval date, and the amount given by receiving committee and filing date. They are in [`pairings.md`](pairings.md), which `build.py` regenerates and checks. Each is a reading of two records side by side; none claims the money explains the words, and three of the five gifts came after the remarks.

| Official | Donor | Item and date | Gift to the official's committee | Credit doubt |
|---|---|---|---|---|
| Peter Ortiz (D5) | IFPTE Local 21 | 8.4, 2026-04-07 | $1,600 in two gifts | low |
| Peter Ortiz (D5) | Santa Clara & San Benito Counties Building and Construction Trades Council | 8.1, 2026-11-17 | $1,600 in three gifts | low |
| David Cohen (D4) | San Jose Police Officers' Association | 8.4, 2026-04-07 | $1,000 (one gift, late report counted once) | low |
| Bien Doan (D7) | San Jose Fire Fighters, IAFF Local 230 | 3.3, 2026-03-17 | $700 | low |
| Rosemary Kamei (D1) | Build Jobs PAC (Building Industry Association of the Bay Area) | 8.3, 2026-03-24 | $800 | medium |

## What was found

1. **San José's filings can be read by script after all.** The city's electronic filing system (`efile.sanjoseca.gov`) publishes a bulk export of its own Form 460 and 497 rows for 2025 and 2026 as xlsx, so the SouthTech PDFs were not needed. The SouthTech portal returned no rows to scripted searches, and the export holds nothing before 2025. [`money-and-filings.md`](money-and-filings.md)
2. **Amendments and late reports change the totals**, so the count is per committee after resolving them: the city's "most recent only" export still counts one committee's amendments twice (519 rows against 310 for Cohen's).
3. **Every 2026 council meeting has a full caption transcript** (49 PDFs), with no times and no names; the minutes supply start times, agenda items, movers and memo authors, which is how speakers are credited. Name spellings in the captions vary ("Councilor Duong", "Dewan" for Doan). [`quotes-and-speakers.md`](quotes-and-speakers.md)
4. **The limit is the donor's own words**: 5 of 22 official-and-donor combinations looked at completed. [`breaks-and-gaps.md`](breaks-and-gaps.md)

## What was not found

A clock time for any remark; San José money before 2025; committees for the Mayor and five councilmembers; own-words priorities for the other 17 funded combinations. See [`open-questions.md`](open-questions.md).

## Files

[`pairings.md`](pairings.md) (generated) and `pairings.json`; [`money-and-filings.md`](money-and-filings.md); [`quotes-and-speakers.md`](quotes-and-speakers.md); [`breaks-and-gaps.md`](breaks-and-gaps.md); [`jurisdiction-choice.md`](jurisdiction-choice.md); [`open-questions.md`](open-questions.md). Method: `fetch.py` (network step), `build.py` (offline check and writer, the results command), `sj_lib.py`, `find_remarks.py`, `make_picks.py` and `picks.json` (the hand-made inputs), `data/` (snapshots), `Dockerfile`.
