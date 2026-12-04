# How often each source updates and how amended filings appear

**Kind of hop: a survey.** This file answers charter question 5 for the sources found outside San Francisco; San Francisco's answers (nightly refresh; an amendment replaces the earlier rows) are in `../campaign-finance-survey/findings.md` section 4. Statements about what a later Step could do with these facts are readings for that Step to weigh, not decisions.

## NetFile jurisdictions (47 of 109)

| Question | What the sources say | Source |
|---|---|---|
| Refresh | Oakland's public portal page says its reports "are updated overnight". Whether every NetFile agency's portal says the same was not checked. | `public.netfile.com/pub2/?aid=COAK` (page text in a search excerpt) |
| Amended filings, in the export | The portal offers two exports of e-filed Form 460, 496, 497, 461 and 465 transactions by year: "Export Amended" (the most recently amended version of the transactions only) and "Export All" (the original and all amended versions). Unlike DataSF, which keeps only the latest version, the "All" export keeps the history. | Wording on the portal pages of Oakland, Contra Costa, San Mateo, Richmond, Hayward, Berkeley and others |
| Amended filings, as filings | Each filing has its own record with a date and an amendment sequence number; the filing log carries no per-item date, so the record has to be read for each filing. | openoakland/disclosure-alert pull request 181 (21 October 2026) |
| New filings | Each agency has a real-time filing log (an RSS feed) covering "15 days or 1000 items", paper-only filings included. | NetFile's "Public Site RSS Feed" document and the same pull request |
| How many filings arrive | For Oakland, a developer parsed 132 filings from the feed window on 21 October 2026 (an election-season fortnight). Volumes in quiet months were not measured. | pull request 181 (unverified) |
| Access for programs | Since about 21 October 2026, NetFile's newer portal API (`/api/public/sites/api/*`) answers 401 "A valid session is required" unless a browser has passed a Cloudflare Turnstile check. The older Connect2 endpoints (the filing log, a filing's record, a filing's PDF image) still answered for two independent projects at that date. Connect2 is described in the pull request as the older generation that "could be withdrawn". One third-party repository (21 counties' configuration, September 2026) reports an older Connect2 address pattern now returns 404 and that the portal landing address `netfile.com/public/landing/<AID>/campaign` replaced it. | pull requests openoakland/disclosure-alert #181 and nikolai-laba/votestack #16; issue OpusPopuli/opuspopuli-regions #80 |

Readings for a later Step:

- Polling the filing log catches new and amended filings only if it runs at least once inside the 15-day window; a gap longer than that loses filings from the feed (one developer's code raises an error in that case rather than reporting a quiet day). Catching up after a gap needs the browser-gated portal or a person.
- An amendment should be treated as replacing a filing's rows, as in San Francisco; unlike San Francisco, the full history is available from the "All" export, so a changed amount can be explained.
- The one documented, unauthenticated route for programs is the older Connect2 family. Its continued availability is a risk the survey cannot size (see `open-questions.md`).

## Oakland's open-data copy

- Oakland's Public Ethics Commission page says the raw data "is also synced daily" to OakData. A 2024 staff report to the Commission says a data-sync job runs daily and loads 17 schedules into 17 Socrata datasets, and that the Open Disclosure site downloads them through the Socrata API daily.
- The dataset pages list "Frequency: Daily" and show last-updated dates that depend on the schedule: the Schedule B2 dataset was last updated on 1 November 2026 and the Form 496 late independent expenditure dataset on 7 October 2026 (pages seen in search excerpts). Schedule A's description says the data is "current as of the last modified date on this dataset". A dataset with no new rows keeps an old date.
- One Oakland dataset is stale by design: "Filers with Delinquent Campaign Filings" was last updated on 25 January 2024.
- Whether the Oakland datasets keep amended filings as extra rows or replace them was not read from a page. `survey.py` lists the amendment-related columns of Schedule A in `results.md` section 4.

## SouthTech sites and city-posted files

- No refresh schedule was found for Solano County's, San Jose's or Walnut Creek's CampaignDocs sites, for Cupertino's own pages or for any city that posts PDFs. A PDF list changes when a clerk posts a file; amended filings appear as another file for the same period, if posted.
- Daly City's council list includes a Form 460 for the period 20 September to 17 October 2026, so that list had been updated after that period closed.

## What was not found

- A refresh schedule or change log for any source other than NetFile and Oakland's open data.
- The reporting calendar for local committees is set by state law (semi-annual statements, pre-election statements and 24-hour reports) (recalled); the lag between a transaction and its filing was measured for San Francisco only and was not measured elsewhere.
