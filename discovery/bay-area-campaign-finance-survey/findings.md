# Bay Area campaign finance survey: where each county and city publishes filings and how money ties to its officials

**Kind of hop: a survey** of sources outside the project (nine counties' and 100 cities' campaign filing systems). These are findings, not a design. The research used web pages and developer reports; `survey.py` (the results command) probes every address and queries Oakland's open data, writing `results.md`. Nothing in these files depends on `results.md`.

## What was found, strongest first

1. **64 of 109 jurisdictions have a confirmed filing source: 47 NetFile, 9 SouthTech, 8 city-hosted. All nine counties have one; 45 cities do not.** Of the 47 NetFile jurisdictions, 43 are confirmed by a portal, agency or city page of their own. Seven of the nine counties are NetFile agencies, and San Mateo County's guide says local candidates may, but need not, use its NetFile. Since about 21 October 2026, NetFile's newer portal API requires a browser check according to two code projects; only the older filing-log, filing-record and PDF endpoints still answered. `jurisdiction-sources.md`, `updates-and-amendments.md`.
2. **Only San Francisco and Oakland publish rows as open data.** Oakland's Public Ethics Commission syncs 17 Form 460 schedule datasets daily to data.oaklandca.gov (itemized e-filed rows from 2011). Everywhere else the filings are a NetFile portal with an Excel export by year, redacted PDFs (SouthTech: Napa County, Solano County, Napa, American Canyon, Campbell, Cotati, San Jose, San Ramon, Walnut Creek) or PDFs the city posts (Brentwood, Daly City, Healdsburg, Menlo Park, Mill Valley, Vallejo; Cupertino and Palo Alto run city-hosted search pages).
3. **45 cities have no confirmed source**: 3 with a page whose system could not be determined (Martinez, Belmont, Burlingame) and 42 with none found. That is a gap in what was found, not evidence of paper.
4. **Systems change and histories split.** San Jose and Palo Alto left NetFile (Palo Alto now runs a city-domain eFile portal); Union City joined in October 2025, Newark in 2021, Richmond in 2018. Local portals hold e-filed filings only; paper filings are PDFs with no rows.
5. **Committees tie to officials by name only.** No source carries an official id, office or term. NetFile filers are named for the candidate, office and year; one outside committee can serve two candidates; officials have campaign, officeholder, measure and outside committees; money for another office sits in state filings. Oakland's mayor and eight council seats are listed from the city's council page; they are the only non-SF officials whose committees the script matches (`results.md` section 4). `officials-and-committees.md`.
6. **Amendments are recoverable in NetFile and not in DataSF.** NetFile's export offers "Export All" (original and every amended version) beside "Export Amended" (latest only); its filing log covers 15 days or 1,000 items, so polling must run at least that often. NetFile portal pages say "These reports are updated overnight" (seen for Oakland, Novato, Riverside County and Santa Monica); Oakland's open data syncs daily. Vallejo's clerk library shows amendments as separate files. Whether Oakland's datasets keep amended rows is not known.
7. **No donor id exists across jurisdictions.** Committees share a state-style id; everyone else is matched by name, and committee-to-committee transfers hide the original giver. Donors seen in more than one place (Pritzker, Moritz, SEIU 1021) were found by name. `donors-and-priorities.md`.
8. **Citable priorities follow the San Francisco pattern, provisionally.** Of nine Oakland and San Jose donors read about, two (Empower Oakland, SEIU 1021) have a page of their own whose text was seen with stated priorities or endorsements; individuals and funds behind committees appear only in news. No share is computed.

## Not found

- A source for 45 cities; rosters for every jurisdiction but San Francisco and Oakland; any official's filings outside those two; a refresh schedule for SouthTech or city-posted files; whether Oakland's datasets keep amended rows; a ranked donor list outside San Francisco (Oakland's comes from the script); any reporter who could be timed. `open-questions.md`.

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
