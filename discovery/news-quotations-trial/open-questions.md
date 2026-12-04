# News quotations trial: open questions

## Not found

- **Any counted instance.** The trial needs the owner's Newsdata.io key (`NEWSDATA_API_KEY`) and has not been run, so no quote has been taken from a Newsdata.io article. No other source stands in, because the Proof Point requires articles reached through that account.
- **Whether the owner's plan returns full article text.** The documentation says paid plans do; the owner's plan is not on record. `results.md` will show it.
- **Per-jurisdiction local news coverage.** The coverage table exists in the script's output only.

## To ask

- The maintainer: which Newsdata.io plan the key belongs to, and whether the 200-credit-a-day free limit (recalled) or a paid plan applies, since it sets how many articles one run can read.
- The maintainer: whether an article whose quote is checked on the publisher's own page, rather than in the service's text, still counts as "reached through Newsdata.io" (my reading: yes, since the service supplies the article and link and the page is only the check).

## Claims not verified

- The roster beyond San Francisco: Oakland, San Jose and Alameda County names come from search extracts (unverified as to dates of seating); Lurie as Mayor of San Francisco is recalled.
- The list of Bay Area cities in `data/jurisdictions.json` is from memory (recalled).
- Version 1 endpoints are still served (unverified); the client falls back only by setting `NEWSDATA_BASE_URL`.
- Whether publisher pages permit automated reading was not checked (unverified); the script reads only the pages of articles the service returned, at a capped count.
