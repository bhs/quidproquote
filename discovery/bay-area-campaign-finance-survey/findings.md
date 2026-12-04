# Bay Area campaign finance survey: where each county and city publishes filings and how money ties to its officials

**Kind of hop: a survey** of sources outside the project (nine counties' and 100 cities' campaign filing systems). These are findings, not a design. The research used web pages and developer reports; `survey.py` (run as the results command) probes every address and queries Oakland's open data, writing `results.md`. Nothing in these files depends on `results.md`, which did not exist when they were written.

## What was found, strongest first

1. **NetFile is the filing system for about half the region, and its programmatic access narrowed in October 2026.** 47 of 109 jurisdictions are recorded as NetFile (37 confirmed by their own pages), including seven of the nine counties. Two other code projects report that since about 21 October 2026 NetFile's newer portal API requires a browser check; only the older filing-log, filing-record and PDF endpoints still answered. See `updates-and-amendments.md`.
2. **Only San Francisco and Oakland publish rows as open data.** Oakland's Public Ethics Commission syncs 17 Form 460 schedule datasets daily to data.oaklandca.gov (itemized e-filed rows from 2011). Everywhere else the filings are a portal, an Excel export by year, redacted PDFs (SouthTech: Solano County, San Jose, Walnut Creek) or PDFs the city posts (Daly City, Healdsburg, Menlo Park, Mill Valley). `jurisdiction-sources.md`.
3. **54 jurisdictions have no confirmed source** (all five Napa cities and Napa County among them); that is a gap in what was found, not evidence of paper.
4. **Systems change and histories split.** San Jose and Palo Alto appear to have left NetFile in 2025; Union City joined in October 2025, Newark in 2021, Richmond in 2018. Local portals hold e-filed filings only; paper filings are PDFs with no rows.
5. **Committees tie to officials by name only.** No source carries an official id, office or term. NetFile filers are named for the candidate, office and year; one outside committee can serve two candidates; officials have campaign, officeholder, measure and outside committees; money for another office sits in state filings. Oakland's sitting mayor and four councilmembers are the only non-SF officials profiled, by script. `officials-and-committees.md`.
6. **Amendments are recoverable in NetFile and not in DataSF.** NetFile's export offers "Export All" (original and every amended version) beside "Export Amended" (latest only); its filing log covers 15 days or 1,000 items, so polling must run at least that often. Portals say they update overnight (Oakland) or daily (open data).
7. **No donor id exists across jurisdictions.** Committees share a state-style id; everyone else is matched by name, and committee-to-committee transfers hide the original giver. Donors seen in more than one place (Pritzker, Moritz, SEIU 1021) were found by name. `donors-and-priorities.md`.
8. **Citable priorities follow the San Francisco pattern, provisionally.** Of nine Oakland and San Jose donors read about, unions and issue groups have their own pages; individuals and funds behind committees appear only in news. No donor page was opened; no share is computed.

## Not found

- A source for 54 jurisdictions; rosters for all but San Francisco and part of Oakland; any official's filings outside those two; a refresh schedule for SouthTech or city-posted files; whether Oakland's datasets keep amended rows; any reporter who could be timed. `open-questions.md`.

## What a measurable result could be written on

With no reporter to ask, a result could use: the share of each jurisdiction's top donors with a class A priority; the time one person takes to source and verify a handful of pairings; or the share of cards backed by a source that returns rows. A reporter-timed result needs reporters found through the card feedback route. Detail at the end of `donors-and-priorities.md`.

## Files

- `jurisdiction-sources.md`: charter question 1; the table of 109 jurisdictions (from `registry.py`).
- `officials-and-committees.md`: charter question 2.
- `donors-and-priorities.md`: charter questions 3 and 4.
- `updates-and-amendments.md`: charter question 5.
- `open-questions.md`: what was not found, unverified claims, questions.
- `survey.py`, `survey_lib.py`, `registry.py`, `tests/`, `Dockerfile`: the probe (`python survey.py` writes `results.md`); `python -m unittest discover -s tests` tests the helpers.
- Earlier San Francisco work these build on: `../campaign-finance-survey/findings.md`, `../donor-priorities-survey/findings.md`.
