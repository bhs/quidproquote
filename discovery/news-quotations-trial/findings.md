# News quotations trial: findings

**Kind of hop: a survey** of a source outside the project (the owner's Newsdata.io news service), with a script that runs the trial against it. The script runs the trial against the owner's Newsdata.io account with `NEWSDATA_API_KEY` and writes `results.md` and `rejected-articles.md`. **This file counts no instance itself**: the instances are the kept quotes in `results.md`, and nothing below claims one that file does not hold. What is written here is what the service's own documentation says, the method, and the script that produces the instances.

## What was found

1. **Instances: those in `results.md`.** `run.py` searches through the account, keeps only quotes passing the five tests, and writes the kept quotes, a per-jurisdiction coverage table and the rejection tally to `results.md`, and every article that fell short to `rejected-articles.md`. Those two files are the evidence for the Proof Point; if `results.md` lists fewer than 5 kept quotes, the Proof Point is not shown.
2. **Full text depends on the plan, per the documentation.** The `content` field is "full article text", and plans without full-content access get the notice "ONLY AVAILABLE IN PAID PLANS" in its place ([News endpoint docs](https://newsdata.io/documentation/latest-news-api)). On such a plan the service gives only a headline, a meta description and metadata, which cannot check a quote. The script therefore treats the service's text as checkable only when it is real content, and otherwise reads the article's own page at its URL and checks the quote there. Which case the owner's plan is shows in the "Service text" table of `results.md`.
3. **Limits that shape the search** (same page and the [advanced-search page](https://newsdata.io/documentation/advanced-search)): free plan 10 articles per request, a 100-character query, and 30 days of history per the documentation but past 48 hours of news, data delayed 12 hours and 200 API credits a day per the [pricing page](https://newsdata.io/pricing); exact phrases in quotes and AND/OR/NOT are supported; the `region` filter is Corporate-only. Queries are therefore short OR-lists of quoted full names, grouped by jurisdiction, followed by one query per official (60 requests by default, within the free plan's 200 credits a day), and no region filter is used.
4. **Two API versions are documented.** The current docs describe `https://newsdata.io/api/2/news` with fields `url`, `published_at`, `source.name`, `meta_description`; older pages and the blog describe `latest`/`archive` endpoints (version 1) with `link`, `pubDate`, `source_name`, `description`. The client defaults to version 2, accepts both field sets, and the base URL is a setting.

## The five tests each kept quote must pass

| Charter question | How `newsdata_lib.py` checks it |
|---|---|
| 1. Exact words in quotation marks | Only passages inside quotation marks of at least 5 words are taken; paraphrase is never extracted. Kept quotes keep the article's own apostrophes, dashes and quotation marks. |
| 2. Named speaker, sitting Bay Area official | The speaker must be on `data/roster.json` and the article itself must give the title next to the name ("Mayor Lurie", "Lurie, the mayor"), mention the jurisdiction, and not call them "former". Anyone else is recorded as `speaker_not_on_roster`. |
| 3. Date as the article gives it | The date declared by the article page (meta tag or `<time>`), read for every article with a kept quote as well as for those checked on the page; else the service's publication date, labelled as such. |
| 4. Outlet and link via Newsdata.io | Outlet name and URL come from the service's response for that article. |
| 5. Checked against the article's own text | The quote must occur in the service's full `content`, or else in the publisher's page text; a quote found only in a summary is rejected (`no_article_text_only_summary`). Each kept quote is then checked a second time on its own (`verify_against_full_text`): the exact words must stand between quotation marks in that full text, which must be longer than the service's summary. `results.md` shows, per kept quote, where the text came from, its length and the character position of the match; a quote that fails is moved to `rejected-articles.md` as `full_text_recheck_failed`. When the check used the service's text, the publisher's page is also read and `results.md` says whether it prints the same words in quotation marks. |

## Limits of the method

- The roster is a **starter list** (San Francisco Mayor and Board; Oakland and San Jose mayors; Alameda County board), not every Bay Area official. Coverage numbers describe those officials only. Other Bay Area cities appear only as unlisted speakers in the rejection table. The San Francisco Mayor is taken from the city's [Office of the Mayor page](https://www.sf.gov/departments--office-mayor); the list of Bay Area cities is the 101 on the [Bay Area Census](https://census.bayareametro.gov/cities-counties) site (ABAG and MTC), which agrees with ABAG's [member directory](https://abag.ca.gov/about-abag/what-we-do/our-members) apart from Corte Madera.
- A speaker is attributed by a name or title near the quotation on the same line plus a speech verb; pronoun-only attributions ("she said") are rejected, which loses some real quotes.
- Whether a person is "sitting" is the roster as of November 2026 plus the article's wording; it is not checked against a seating date.

## Files

- `run.py`, `newsdata_lib.py`, `report_lib.py`: the script and its checks; `tests/test_newsdata_lib.py`: unit tests (`python -m unittest discover -s discovery/news-quotations-trial/tests`).
- `data/roster.json`, `data/jurisdictions.json`: officials and Bay Area places. Written by a run: `results.md`, `rejected-articles.md`, `data/queries.json`, `data/judged.json`.
- `Dockerfile`: the application image plus this directory, used by the test stack.
- [`open-questions.md`](open-questions.md): what is unanswered.
