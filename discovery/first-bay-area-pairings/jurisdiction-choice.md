# Why the first Bay Area pairings are built in San José, and what each leg is read from

**Kind of hop: a survey** of San José's sources for one pairing's four legs. The maintainer chose the city: "San Jose, as I said before", with "San Jose first: the city's own transcripts matter most" on record. Oakland (first-party money rows on its open-data portal, third-party stamped transcripts) was the alternative and was not built.

| Leg | Source | What it gave | Limit |
|---|---|---|---|
| Official's words | Council caption transcripts on `sanjose.granicus.com` (49 meetings in 2026, one PDF each, all read) | Whole transcripts as `>>` turns with PDF page numbers; "not the official record", machine captions | No clock times, no speaker names; January 27 runs words together. `quotes-and-speakers.md` |
| Meeting time | Legistar minutes PDFs linked from each meeting page | Regular-session start (1:30 to 1:34 p.m. on the four meetings used), members present, agenda item numbers, movers, seconders, memo authors and votes | The Legistar API shows no minutes file for these meetings; no time for any single remark. Maintainer's answer: "Meeting date, the meeting's start time from the minutes, and the agenda item number" |
| Money | `efile.sanjoseca.gov` bulk export (the city's own Form 460 and 497 rows for 2025 and 2026) | Every Schedule A row of the officials' committees, amendments and late reports resolved by script. `money-and-filings.md` | 2025 and 2026 only; five of the eleven seats have a committee in it; SouthTech's PDF portal could not be read by script. The aggregator route the maintainer allowed ("Yes, with both named") was needed only as a cross-read |
| Donor's priority | The donor's own pages, press releases and op-eds; a spokesperson's quote in a newspaper for one | Found for 5 of 22 official-and-donor combinations looked at | A person reads each page. `breaks-and-gaps.md` |

San José's filings and recordings were reachable, so no switch of city was needed.
