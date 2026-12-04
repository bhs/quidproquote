# Open questions

What was looked for and not found, what would be worth asking and of whom, and which claims could not be verified. Markers: "(recalled)" = from memory, not from a page read; "(unverified)" = read but not checked.

## Looked for and not found

- **A filing source for 54 of 109 jurisdictions** (listed as `unknown` in `jurisdiction-sources.md`, including Napa County and all five Napa cities). Looked in: web searches by city name with "campaign finance disclosure Form 460 NetFile"; city clerk and election pages that came up. A page that came up but did not name a system is recorded as "found, system not read". Nothing says these are on paper; nothing says they are not.
- **Napa County's portal.** A Napa Valley Register article (date not read) says the Board of Supervisors endorsed electronic statements; no portal or later page was found.
- **NetFile's public list of agencies and codes.** A third-party repository says the code is read from "NetFile's public agency list"; the address of that list was not found, so codes were collected one portal page at a time.
- **A refresh schedule or change log for SouthTech sites, Cupertino's pages and city-posted PDFs.**
- **Whether Oakland's open-data datasets keep amended filings as extra rows.** The Schedule A column list in `results.md` section 4 is meant to settle it.
- **Rosters of sitting officials** for every jurisdiction except San Francisco and five Oakland seats. Oakland's District 1, 3, 5 and at-large seats were not confirmed from a page.
- **Any official's actual filings outside San Francisco** other than Oakland's through `survey.py`; no portal's per-candidate filing list was opened.
- **Any donor's own page.** No donor page in `donors-and-priorities.md` was opened; classes are provisional.

## Claims not verified

- Everything said of a page as "excerpt" was read in a search-result excerpt, not a fetched page. Where a number or a quotation comes from such an excerpt it is marked (unverified) in the file or listed here: Oaklandside's figures for Mayor Lee's campaign balance and debt; Citeline's $178,801 and $146,795; San José Spotlight's $143,000; the Chronicle tracker's $2 million; the $185,000 transfer; the 132 filings parsed on 21 October 2026.
- **NetFile's access change.** Two code repositories (openoakland/disclosure-alert #181 and nikolai-laba/votestack #16) report the portal API's 401 and Turnstile requirement from about 21 October 2026, and a third (OpusPopuli/opuspopuli-regions #80) reports the older address pattern returning 404. No request to NetFile was made while writing these files; `results.md` section 2 records what the filing logs answer when the script runs (unverified until then).
- **San Jose and Palo Alto leaving NetFile.** Rests on a third-party repository's statement of "no NetFile transactions since 2025" (unverified) and on San Jose's own page linking a SouthTech address; Palo Alto's new vendor is not identified.
- **NetFile codes marked `excerpt-third-party`** (Santa Clara, Sunnyvale, Mountain View, Milpitas, Gilroy, Morgan Hill, Los Gatos, Saratoga) come from one repository's list (unverified); a code that is wrong would show as an unanswered portal in `results.md`.
- **Sonoma County's system.** One county page says NetFile; an older county page says SouthTech eRetrieval. Both were seen as excerpts; which is current was not checked.
- **Reporting calendar for local committees** (semi-annual, pre-election and 24-hour reports) (recalled).
- **Roster:** that Barbara Lee is Oakland's mayor and that Wang, Ramachandran, Jenkins and Houston hold their seats rests on a KALW report (4 November 2026), Wikipedia pages and Oaklandside articles seen as excerpts (unverified).
- `results.md` was not available when these files were written, so no statement here depends on it.

## Questions

For the maintainer (nothing here changes what this survey found):

- The Vision lists "expanding beyond San Francisco before it delivers value there" as a non-goal. This survey only records sources and builds nothing for other cities. Should the Steps that follow treat Oakland (the only other source with open, daily-synced data) as a candidate second city, or keep the focus on San Francisco until the first readers have used it?
- If a city's filings exist only as PDFs, would a card show an amount a person has read from the PDF, with the PDF linked, or should such cities show no money at all?
- NetFile's newest interface needs a browser check. Would the maintainer be willing to ask NetFile or a city's filing officer for supported access, or should the plan assume only the older, unauthenticated endpoints and the cities' own open data?

For others:

- Oakland's Public Ethics Commission could say whether its open-data datasets keep amended and original filings.
- NetFile could say how long the older Connect2 endpoints will stay available to programs.
- Filing officers in the 54 jurisdictions with no confirmed source could say what system they use; a short email or a read of each clerk's page would settle most of them.

## Where the evidence came from

NetFile and agency pages: `public.netfile.com/pub2/?aid=<code>`, `netfile.com/public/<code>/campaign`, `ssl.netfile.com/static/agency/<code>/`, `netfile.com/public/Public_Site_RSS_Feed.pdf`, `netfile.com/Connect2/api/*/metadata` (Connect2 service descriptions). County and city pages: smcacre.gov, marincounty.gov, sonomacounty.ca.gov, solanocounty.gov, campaign.solanocounty.com, contracostavote.gov, alamedacountyca.gov, files.santaclaracounty.gov, napacounty.gov, sanjoseca.gov, paloalto.gov, oaklandca.gov, berkeleyca.gov, ci.richmond.ca.us, dalycity.org, cityofsanmateo.org, apps.cupertino.org and the city pages linked in the table. Oakland open data: `data.oaklandca.gov` dataset pages (3xq4-ermg, rsxe-vvuw, 4fu2-d832, jkj3-8yq3, 4qra-2jsu, iwe7-af4m, bvfu-nq99) and the Public Ethics Commission's Open Disclosure launch report on oakland.granicus.com. Developer reports: github.com/openoakland/disclosure-alert/pull/181, github.com/nikolai-laba/votestack/pull/16, github.com/OpusPopuli/opuspopuli-regions/issues/80, github.com/ThePillory/thepillory-web/pull/139. News and analysis: oaklandside.org (2024-08-06, 2024-10-21, 2024-11-01, 2025-08-14, 2026-10-27, 2026-10-29, 2026-12-03), kalw.org (2026-11-04), citeline.substack.com, sanjosespotlight.com, svvoice.com, sfchronicle.com, opendisclosure.io.
