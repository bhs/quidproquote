# News quotations trial: open questions

## Not found

- **Any counted instance.** The trial needs the owner's Newsdata.io key (`NEWSDATA_API_KEY`) and has not been run, so no quote has been taken from a Newsdata.io article. No other source stands in, because the Proof Point requires articles reached through that account.
- **Whether the owner's plan returns full article text.** The documentation says paid plans do; the owner's plan is not on record. `results.md` will show it.
- **Per-jurisdiction local news coverage.** The coverage table exists in the script's output only.

## To ask

- The maintainer: which Newsdata.io plan the key belongs to, and whether the free plan (200 API credits a day, 1 to 10 articles per credit, past 48 hours of news, data delayed 12 hours, per the [Newsdata.io pricing page](https://newsdata.io/pricing)) or a paid plan applies, since it sets how many articles one run can read and how far back it can look.
- The maintainer: whether an article whose quote is checked on the publisher's own page, rather than in the service's text, still counts as "reached through Newsdata.io" (my reading: yes, since the service supplies the article and link and the page is only the check).

## Claims not verified

- The roster beyond San Francisco: Oakland, San Jose and Alameda County names come from search extracts (unverified as to dates of seating). The San Francisco Mayor comes from the city's own [Office of the Mayor page](https://www.sf.gov/departments--office-mayor); the Board names come from the roster recorded in `discovery/quote-attribution-check/findings.md` and were not checked against the city's Board page (unverified).
- The list of Bay Area cities in `data/jurisdictions.json` is the 101 cities and towns on the [Bay Area Census](https://census.bayareametro.gov/cities-counties) site; ABAG's [member directory](https://abag.ca.gov/about-abag/what-we-do/our-members) lists the same places except Corte Madera, and why is not stated on the page (unverified).
- The documentation says the free plan reaches back 30 days, while the pricing page says past 48 hours; which holds for the owner's account is not known (unverified). The pricing page lists full article content only under its custom-solution block, not under the Free, Basic, Professional or Corporate columns, so which plans return full text is not settled by it (unverified).
- Version 1 endpoints are still served (unverified); the client falls back only by setting `NEWSDATA_BASE_URL`.
- Whether publisher pages permit automated reading was not checked (unverified); the script reads only the pages of articles the service returned, at a capped count.
