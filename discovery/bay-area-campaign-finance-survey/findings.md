# Bay Area campaign finance survey: where each county and city publishes filings and how money ties to its officials

**Kind of hop: a survey** of sources outside the project: nine counties' and 100 cities' campaign filing systems, eight cities' officials, Oakland's largest donors, and the aggregators that stand between them. These are findings, not a design. The research used web pages and developer reports; `survey.py` (the results command) probes every address, queries Oakland's open data and NetFile, and writes `results.md`.

## What was found, strongest first

1. **64 of 109 jurisdictions have a confirmed filing source: 47 NetFile, 9 SouthTech, 8 city-hosted. All nine counties have one; 45 cities do not.** An aggregator's list of NetFile jurisdictions names 11 of those 45, so about 58 are probably NetFile (unverified). `jurisdiction-sources.md`.
2. **There is a uniform interface for NetFile, not for the rest.** NetFile's Connect2 API returns the same filing log, filing record and itemized-transaction shapes for every NetFile agency; the filing logs of all 38 agency codes then in the registry answered a script on 5 December 2026. (Peradapt could not verify this: only the filing logs were shown to work) Its newer portal API reportedly needs a browser check since about 21 October 2026 (two developers' pull requests, read in full). The Ballot Book (185 California jurisdictions, updated daily, sold by subscription), a USC database and Legistar's Web API (council rosters) cover parts of the picture; nothing found covers SouthTech or city-posted PDFs. `jurisdiction-sources.md`, `updates-and-amendments.md`.
3. **Officials were profiled in eight cities** (two large, three medium, three small). Oakland's mayor and eight council seats are all matched to committees, 32 distinct committees with row counts and totals. Seven other cities have rosters and the committee names and filing pages seen for them; `survey.py` matches live NetFile rows for them. San Jose's filings are PDFs, so its officials' committees cannot be matched by script. `officials-and-committees.md`.
4. **Committees tie to officials by name, by a NetFile candidate entity, and by the office on the filing's cover, never by an official id.** Surname matching returns shared and false matches (Oakland: a committee for two candidates against a third; two committees for another person named Houston). One official has campaign, officeholder, outside and measure committees; a measure committee ties to an official only by endorsement. A city race's committee can sit in the county's filing log (Piedmont). `officials-and-committees.md`.
5. **Oakland's donors: a third have a citable priority of their own.** Of 18 donors behind the 25 largest lines since 2022, 3 have a page of their own with stated priorities (IFPTE Local 21, SEIU Local 1021, the Realtors; 36% of the dollars), 3 more are known from their own words on another page, 11 only from news (55% of the dollars) and 1 not at all. Bullets of likely priorities and links for all 18 are in `donors-and-priorities.md`; other cities' donors named in reporting are listed there, with no share computed.
6. **Amendments are recoverable in NetFile and Oakland's open data holds amended-version rows; DataSF does not.** NetFile's "Export All" and Connect2's `showSuperceded` keep every version; Oakland's Schedule A carries report versions 0 to 4 (37% of rows are version 1 or higher); the portal says "updated overnight", Oakland's open data syncs daily, The Ballot Book says daily. City-posted PDFs show an amendment as a new file. `updates-and-amendments.md`.
7. **No donor id exists across jurisdictions.** Committees share a state-style id; everyone else is matched by name. 8 of Oakland's 18 donors recur in San Francisco by exact name. `donors-and-priorities.md`.

## Not found

- A source for 34 to 45 cities; officials' committees in the 92 cities and eight counties not profiled; any way to read San Jose's filings by script; a refresh schedule for SouthTech or city-posted files; how any aggregator shows an amended filing; whether Oakland's Schedule A holds both original and amended rows of one transaction (the script prints the check); why Oakland's Schedule A has no transaction after 30 June 2026; any reporter who could be timed. `open-questions.md`.

## What a measurable result could be written on

With no reporter to ask, a result could use: the share of each jurisdiction's top donors at each class (Oakland: 17% class A, 33% A or B, 94% with any source); the time one person takes to source and verify a handful of pairings; or the share of cards backed by a source that returns rows. A reporter-timed result needs reporters found through the card feedback route. Detail at the end of `donors-and-priorities.md`.

## Files

- `jurisdiction-sources.md`: charter question 1; the table of 109 jurisdictions (from `registry.py`) and the aggregators.
- `officials-and-committees.md`: charter question 2.
- `donors-and-priorities.md`: charter questions 3 and 4.
- `updates-and-amendments.md`: charter question 5.
- `open-questions.md`: what was not found, unverified claims, questions.
- `results.md`: written by `survey.py`: portal probes, NetFile filing logs, the newer NetFile API, Connect2 transactions, Legistar rosters, Oakland open data, officials' committees, donor classes.
- `survey.py`, `survey_lib.py`, `registry.py`, `tests/`, `Dockerfile`: the probe (`python survey.py` writes `results.md`); `python -m unittest discover -s tests` tests the helpers.
- Earlier San Francisco work these build on: `../campaign-finance-survey/findings.md`, `../donor-priorities-survey/findings.md`.
