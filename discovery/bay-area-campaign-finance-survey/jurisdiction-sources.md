# Where each Bay Area county and city publishes campaign filings

**Kind of hop: a survey** of sources outside the project (the filing systems of nine counties and 100 cities). This file answers charter question 1. The table is the hand-made record in `registry.py` (counts below are computed from it); `results.md` (written by `survey.py`) probes every address below, requests the filing log of every NetFile code, matches NetFile's own agency list by name to each jurisdiction with no code, and probes a SouthTech address for each jurisdiction still marked unknown.

## Summary

- **83 of 109 jurisdictions have a filing source; 26 cities do not.** All nine counties have one. Of the 83: 56 NetFile, 18 SouthTech, 9 hosted by the city.
- **NetFile carries most of the region.** 56 jurisdictions: 52 on a NetFile portal or agency page for that jurisdiction (or the city's own page naming NetFile), 4 only indirectly (Alameda and Emeryville through NetFile footers and image addresses on city files; Morgan Hill and Saratoga through one code repository's list, ThePillory/thepillory-web pull request 139). Seven of the nine counties (Alameda, Contra Costa, Marin, San Francisco, San Mateo, Santa Clara, Sonoma) are NetFile agencies. Eight cities that The Ballot Book's list names were placed by their NetFile portal pages seen in search excerpts (Hercules HCS, Larkspur LARK, Yountville TOY, Calistoga CAL, Burlingame CBG, Millbrae MLBR, Half Moon Bay HMB, Sonoma SMA), and Martinez by its own city pages (its code was not seen). San Mateo County's 2026 candidate guide says NetFile is offered to local candidates but they "may (but are not required to)" use it, and that city candidates file with their City Clerk, so a NetFile agency page does not mean every filing in that county is in it.
- **SouthTech's CampaignDocs eRetrieval is the second system: 18 jurisdictions.** Napa County, Solano County, Napa, American Canyon, Campbell, Cotati, San Jose, San Ramon and Walnut Creek each have a `southtechhosting.com/<Name>City|County/CampaignDocsWebRetrieval/` site (the Solano County site is on `campaign.solanocounty.com`). Nine more cities have a site at that address pattern that answered a script with a CampaignDocs eRetrieval page on 5 December 2026 (`results.md` section 1b): Clayton, Lafayette, Orinda, San Pablo, St. Helena, Belmont, South San Francisco, Rohnert Park and Sebastopol. The other 36 guessed addresses answered 404, so the pattern does not answer for every name. For the nine, the site exists; no page of the site or of the city was read, so whether the city still files there is not known (basis `probe`). These sites return redacted PDFs found by filer or form, not transaction rows. Campbell's page says its portal was implemented in January 2022 and that earlier filings are PDFs on the city site.
- **City-hosted: 9 jurisdictions.** Brentwood, Daly City, Fairfax, Healdsburg, Menlo Park, Mill Valley and Vallejo post Form 460 PDFs on the city site (Vallejo's clerk library includes files named "Amendment", and Vallejo's 2026 handbook says filings reach the clerk on paper with a wet signature; Fairfax's page lists Form 460 and Form 410 PDFs by period, while Marin County ordinance 3805 sends local committees' e-filing to the county's NetFile agency). Cupertino hosts a CampaignDocs search of its own. Palo Alto runs a city-domain portal called eFile (Form 460 PDFs for 2022 and 2024 candidates were seen); the page does not name the vendor.
- **26 cities have no confirmed filing source.** Counted from `registry.py`: one, Oakley, has a page found whose system could not be determined (its city page links a "Public Portal for Campaign Finance Disclosure", the title NetFile portals carry; the link target was not seen) and 25 have no page found; a news article says Danville has its own public portal, with no address. They are not shown as paper: no evidence was found either way.
- **Searchable data exists in three tiers.** (1) Open data with an API: San Francisco (DataSF, daily) and Oakland (data.oaklandca.gov, 17 datasets synced daily from NetFile). (2) NetFile's public portal with an Excel export of e-filed transactions per year: every NetFile agency. (3) PDF-only: SouthTech sites and city-posted files, searchable by filer or form at best, with no transaction rows.
- **E-filed only.** NetFile's Santa Clara County portal says its transaction results are from electronic filings only and exclude paper filings. Alameda County's Elections Commission (April 2025) asked for a report on "manual" campaign finance reports, so paper filings still exist there. Paper filings show as scanned images or nothing in transaction search.
- **Systems change.** San Jose and Palo Alto left NetFile (a third-party repository reports no NetFile transactions for either since 2025; San Jose's own page links a SouthTech address and Palo Alto's page names the city-domain eFile portal). Union City joins NetFile from 1 October 2025, Newark's NetFile history starts in 2021 and Richmond's in January 2018, so history for a city splits across systems.
- **NetFile's newest public interface is closed to scripts; its older Connect2 interface is not.** Two pull requests in other developers' public repositories (openoakland/disclosure-alert #181, 21 October 2026; nikolai-laba/votestack #16, 26 October 2026), both read in full, say that since about 21 October 2026 the portal API (`/api/public/sites/api/*`) answers 401 "A valid session is required" unless a browser has passed a Cloudflare Turnstile check. Both say Connect2's filing log, filing record and PDF image endpoints still answered. `survey.py` requests the newer API once and reads Connect2 itself (`results.md` sections 2 and 7); the filing logs of all 38 NetFile agency codes then in the registry answered from a script on 5 December 2026 (`updates-and-amendments.md`). This changes which NetFile interface a poller can use, and leaves the portal pages themselves (browser check, HTTP 403 to scripts) out of reach.

## Aggregators and uniform interfaces

No government publishes one interface across Bay Area cities. Four things stand in for one; none is a complete source.

| What | Covers | Form | Update | Read from |
|---|---|---|---|---|
| NetFile's Connect2 API | Every NetFile agency (56 of 109 jurisdictions) | Documented HTTP API: filing log RSS per agency, filing record, PDF image, and an itemized-transaction export (by year, by filer, first year) returning the same record shape for every agency | Filing log is real-time; see `updates-and-amendments.md` | The API's own metadata pages and two pull requests (read); a third-party site built on it (ThePillory/thepillory-web #139, 28 October 2026) reports reading itemized contributions for Santa Clara County and eight of its cities through it; the by-year transaction export itself answered HTTP 503 with "Moved Permanently to https://netfile.com/connect2/public/" for all seven profiled agencies on 5 December 2026, and one developer's pull request (JoshDrentlaw/ballotfix #33) says NetFile retired the CAL exports and that its client reads the public transaction search and committee list instead (unverified). `results.md` section 7b records what a plain request to the new address, to the agency list and to the transaction search returns |
| The Ballot Book (theballotbook.com) | 185 California jurisdictions, 25 counties and 160 cities, taken from NetFile; 53 of this survey's 109 (46 cities and 7 counties) are in its list | Web pages per jurisdiction, person and committee ("View campaign finance" on each official's page), CSV export, daily report; sold by geographic subscription | "Updated daily across the entire site" (its 7 October 2025 announcement); 9,467 committees and over $1.3 billion in contributions then | Its announcement and guide pages (read); its person and jurisdiction pages (seen only as search excerpts, not fetched); no public API was found |
| USC Center for Inclusive Democracy's California Campaign Finance Database | Selected cities and counties by year (Oakland 2017 to 2022 and San Francisco were listed) | Downloadable processed tables | "Check back weekly" for more cities; described as a beta | Its project page (read) |
| Legistar Web API (`webapi.legistar.com/v1/<client>/`) | Cities that run Legistar; not campaign finance | One JSON shape for bodies, people and office records with start and end dates; used here for council rosters | Live | Its documentation; `results.md` section 6 shows which of the eight profiled cities answer |

Also found: jeremiak/ca-muni-camp-fin, a 2020 project that scrapes municipal filings and publishes them as an API; whether it is still updated is unknown (unverified). Cal-Access, the state system, holds state filings only (CalMatters reported in April 2024 that its replacement, CARS, probably would not arrive until after the 2026 statewide election); local filings do not pass through it.

**The Ballot Book's list names 11 cities that the registry first had no filing source for** (Hercules, Martinez, Oakley, Fairfax, Larkspur, Calistoga, Yountville, Burlingame, Half Moon Bay, Millbrae, Sonoma). Checked against NetFile's own pages (search excerpts of each portal): eight have a NetFile public portal under their own name (Hercules HCS, Larkspur LARK, Yountville TOY, Calistoga CAL, Burlingame CBG, Millbrae MLBR, Half Moon Bay HMB, Sonoma SMA); Martinez's city pages offer a "Public Access Portal" and say the clerk helps candidates open a NetFile account, with no code seen; Fairfax posts PDFs on the town site (so its presence on a list of NetFile jurisdictions is probably through the County of Marin agency, my reading); Oakley's city page links a portal whose vendor it does not name. `results.md` section 2 requests the filing log of each of the eight codes beside a made-up code, and section 2b matches NetFile's own agency list by name to Martinez, Oakley and every other jurisdiction with no code. The list also names Menlo Park, which the table records as posting PDFs on the city site, and 34 registry cities already marked NetFile. It does not list San Jose or Palo Alto, consistent with their having left NetFile.

### Is there a paid central provider?

No provider was found that sells one interface over Bay Area municipal campaign filings regardless of the system the city uses. What exists:

- **The Ballot Book sells the closest thing, for NetFile cities only.** Campaign finance data is included in every subscription plan, its platform guide says its campaign finance data comes from NetFile and covers about 185 local jurisdictions, and a page offers "custom data extracts" of election results, voter data or campaign finance records "built to your specification" on request (its pages, seen as search excerpts). No public API, price or reuse terms for a public site were found, so what an extract would cost, and whether it could be shown beside quotes with attribution, is a question for the company (`open-questions.md`).
- **NetFile itself** is the only source for the 56 NetFile jurisdictions that does not depend on a second party; its public interfaces are the filing log, filing records and, if it answers, the transaction search (`updates-and-amendments.md`). Whether NetFile licenses bulk or supported API access was not found.
- **Nothing found covers the 18 SouthTech and 9 city-hosted jurisdictions** (PDF filings by filer or form, or PDFs by period). A news-data provider of the kind the maintainer named (NewsData.io sells news articles, not filings (recalled)) has no counterpart here.
- **Statewide systems do not carry local filings.** Cal-Access holds state filings only (CalMatters, above), and Big Local News hosts the California Civic Data Coalition's copy of that state data; the replacement system under construction is the Secretary of State's, and no page read says it takes local agencies' Form 460s. The open-source `ca-muni-camp-fin` project is a 2020 scrape of municipal filings.

## How the codes and addresses were found

NetFile agency codes (the `aid`) are NetFile's own and do not follow the city name (Novato is NVO, San Francisco SFO, Union City UNION). A code appears here only where a portal page or excerpt showed it; a search for one city returned another city's portal several times (for example Napa returned Novato's), so codes are listed against the page that named them. `basis` in the table is:

- `read`: a page for that jurisdiction (its own page, a NetFile or SouthTech portal or agency page) was fetched or seen as a search-result excerpt, and names or is the system;
- `excerpt-third-party`: only someone else's page names the system (five rows: Alameda, Emeryville, Menlo Park, Morgan Hill, Saratoga);
- `probe` (nine rows, all SouthTech): no page was read; a script's request to the guessed SouthTech address answered 200 with a CampaignDocs eRetrieval page (`results.md` section 1b);
- `none`: nothing confirming was found.

SouthTech addresses follow a pattern, `southtechhosting.com/<Name>City/CampaignDocsWebRetrieval/` (`County` for counties). `survey.py` probes that pattern for every jurisdiction marked unknown and records which answer with a CampaignDocs page; the nine that did are now rows of the table.

What a record holds, by system:

- **NetFile e-filed transaction.** Fields (from NetFile's Connect2 transaction schema): record id, filing id, agency, filer FPPC id and local id, filer name, date, amount and amount type, transaction type, donor or payee name, intermediary, candidate, the donor's own FPPC id (for committees), a code, description, occupation, employer and address lines. The public portal also lists each committee's filings with form, period and date; filings are PDFs with a "Form 460" image per filing.
- **Oakland open data.** One dataset per schedule (17), "itemized ($100 or more) e-filed" rows from 2011 to the present; the Schedule A dataset is titled "Monetary Contributions", and the dataset pages point to San Francisco's Campaign Finance Data Key (`data.sfgov.org/Ethics/Campaign-Finance-Data-Key/wygs-cc76`) for column definitions.
- **SouthTech CampaignDocs.** A search by filed form or filer returning redacted PDFs; no transaction table was seen.
- **City-posted PDFs.** One file per report period; nothing links filings to committees except file names and list headings.

## The table

Source for every row: the link in its row, plus the pages listed in `open-questions.md`. A blank NetFile code means the system is NetFile but the code was not shown.

### Alameda County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of Alameda** | netfile | COA | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?aid=COA) | Registrar of Voters is filing officer for county and school offices; an Elections Commission agenda (April 2025) asks the Registrar to report on manual (paper) campaign finance reports, so some filings are not e-filed. |
| Alameda | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://www.alamedaca.gov/) | Form 460 copies on the city's document system carry NetFile's form footer; no city portal page was read. |
| Albany | netfile | ALB | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=ALB) |  |
| Berkeley | netfile | BRK | Searchable portal; Excel export of e-filed transactions by year; PDF per filing; the city clerk also posts contribution reports and public-financing tracking sheets as PDFs | read | [link](https://public.netfile.com/pub2/?AID=BRK) | City page says anyone can view campaign reports on NetFile; portal pages titled City of Berkeley carry code BRK (legacy address) and `netfile.com/public/brk/campaign` (newer address). |
| Dublin | netfile | DUB | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=dub) |  |
| Emeryville | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://www.ci.emeryville.ca.us/) | Form 460 images served from NetFile's image endpoint; no city page was read. |
| Fremont | netfile | FRE | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://ssl.netfile.com/static/agency/fre/) |  |
| Hayward | netfile | HWD | Searchable portal; Excel export of e-filed transactions by year; PDF per filing; a per-candidate page lists filings by committee | read | [link](https://public.netfile.com/pub2/?AID=HWD) | The NetFile public portal titled City of Hayward carries code HWD; its per-candidate pages (`AllFilingsByCandidate.aspx`) list each filing with the committee that filed it, form, sequence and period. |
| Livermore | netfile | LIV | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?aid=liv) |  |
| Newark | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://www.newarkca.gov/departments/fppc) | City page lists filings from 1 February 2021 as 'pre-NetFile', so earlier filings are outside NetFile. |
| Oakland | netfile | COAK | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?aid=COAK) | Public Ethics Commission is filing officer. Raw data is also synced daily to the city's open-data site (data.oaklandca.gov, 17 datasets) and visualised on opendisclosure.io. |
| Piedmont | netfile | PMT | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=pmt) |  |
| Pleasanton | netfile | COP | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://ssl.netfile.com/static/agency/cop/) |  |
| San Leandro | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://www.sanleandro.org/207/Campaign-Finance-Disclosure-Portal) | City page titled Campaign Finance Disclosure Portal uses NetFile's standard wording; the agency code was not shown. |
| Union City | netfile | UNION | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/UNION/campaign) | City page says it moves to NetFile for filings from 1 October 2025; earlier filings are not in NetFile. |

### Contra Costa County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of Contra Costa** | netfile | CCC | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?aid=CCC) | County candidate guides say Form 460 must be filed electronically with NetFile. |
| Antioch | netfile | ANT | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=ANT) |  |
| Brentwood | own-site | - | Documents or a page the jurisdiction hosts itself | read | [link](https://brentwoodca.gov/gov/council/statements.asp) | City page 'Campaign Finance Statements' lists Form 460 files by reporting period (entries from 2010 to 2018 were seen); the City Clerk page says copies of campaign statements are on the city's website. |
| Clayton | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | probe | [link](https://www.southtechhosting.com/ClaytonCity/CampaignDocsWebRetrieval/) | A script request to the address answered 200 with a CampaignDocs eRetrieval page (results.md section 1); the page's contents, and whether the city still files there, were not read. |
| Concord | netfile | CCD | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/CCD/campaign) |  |
| Danville | unknown | - | Not determined | none | - | A DanvilleSanRamon news article (2 October 2024) says Danville and San Ramon each have their own public portal for campaign finance information; Danville's address and vendor were not found. |
| El Cerrito | unknown | - | Not determined | none | - |  |
| Hercules | netfile | HCS | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?aid=hcs) | The city clerk's filings page redirects to the NetFile public portal for code HCS (page text seen as a search excerpt). |
| Lafayette | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | probe | [link](https://www.southtechhosting.com/LafayetteCity/CampaignDocsWebRetrieval/) | A script request to the address answered 200 with a CampaignDocs eRetrieval page (results.md section 1); the page's contents, and whether the city still files there, were not read. |
| Martinez | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://www.cityofmartinez.org/government/city-clerk/fppc-reporting) | The city's FPPC reporting page offers a 'Public Access Portal' (NetFile's own wording for its public portal) and its 2026 election page says the clerk helps candidates create a NetFile account; the portal's address and code were not seen. |
| Moraga | unknown | - | Not determined | none | - |  |
| Oakley | unknown | - | Not determined | none | [link](https://www.oakleyca.gov/189/Campaign-Finance-Disclosure-Documents) | The city page links a 'Public Portal for Campaign Finance Disclosure' (the title NetFile portals carry) for Campaign Statements; the link target was not seen, so the vendor is not confirmed. |
| Orinda | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | probe | [link](https://www.southtechhosting.com/OrindaCity/CampaignDocsWebRetrieval/) | A script request to the address answered 200 with a CampaignDocs eRetrieval page (results.md section 1); the page's contents, and whether the city still files there, were not read. |
| Pinole | unknown | - | Not determined | none | - |  |
| Pittsburg | netfile | PBG | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=PBG) |  |
| Pleasant Hill | unknown | - | Not determined | none | - |  |
| Richmond | netfile | RICH | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=RICH) | City began NetFile in January 2018; earlier reports are separate files on the city site. |
| San Pablo | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | probe | [link](https://www.southtechhosting.com/SanPabloCity/CampaignDocsWebRetrieval/) | A script request to the address answered 200 with a CampaignDocs eRetrieval page (results.md section 1); the page's contents, and whether the city still files there, were not read. |
| San Ramon | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://southtechhosting.com/SanRamonCity/CampaignDocsWebRetrieval/) | CampaignDocs eRetrieval site for the city; the city clerk also has a 'Campaign Finance Statements' page. |
| Walnut Creek | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://www.southtechhosting.com/WalnutCreekCity/eCampaign) | City FPPC page links the filer login on SouthTech's eCampaign. |

### Marin County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of Marin** | netfile | CMAR | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?aid=cmar) | County ordinance 3805 requires local committees to file through the county e-filing program; reports are posted online. |
| Belvedere | unknown | - | Not determined | none | - |  |
| Corte Madera | unknown | - | Not determined | none | - |  |
| Fairfax | own-site | - | Documents or a page the jurisdiction hosts itself | read | [link](https://townoffairfaxca.gov/campaign-statements/) | The town posts Form 460 and Form 410 PDFs by period on its own page (a 2025 termination filing is listed). County ordinance 3805 requires local committees to file through the county e-filing program, so the County of Marin portal (CMAR) may hold the same committees' e-filed rows; no Fairfax committee was looked up there. |
| Larkspur | netfile | LARK | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=LARK) | NetFile public portal titled City of Larkspur (search excerpt). |
| Mill Valley | own-site | - | Documents or a page the jurisdiction hosts itself | read | [link](https://cityofmillvalley.gov/DocumentCenter/View/4527/Form-460---Semi-Annual-Statement_FILED_Joachim_2023) | A filed 2023 Form 460 is a PDF in the city's document center. |
| Novato | netfile | NVO | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=NVO) |  |
| Ross | unknown | - | Not determined | none | - |  |
| San Anselmo | unknown | - | Not determined | none | - |  |
| San Rafael | netfile | RAF | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/raf/campaign) |  |
| Sausalito | netfile | SAU | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/sau/campaign/transactions) | The city's 2014 election page links Form 460 files directly. |
| Tiburon | unknown | - | Not determined | none | - |  |

### Napa County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of Napa** | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://www.southtechhosting.com/NapaCounty/CampaignDocsWebRetrieval/) | CampaignDocs eRetrieval site for the county, with a filer site (eCampaign) beside it. A Napa Valley Register article (date not read) says county candidates would be required to file Form 460 electronically and that the Election Division offers a 'public access portal'. |
| American Canyon | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://www.southtechhosting.com/AmericanCanyonCity/CampaignDocsWebRetrieval/) | City page 'Campaign Filings and FPPC Resources' links 'View Campaign Finance Filings' to this CampaignDocs site (page fetched). |
| Calistoga | netfile | CAL | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/CAL/campaign/transactions) | NetFile transactions page titled City of Calistoga (search excerpt); it lists rows from December 2022. |
| Napa | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://www.southtechhosting.com/NapaCity/CampaignDocsWebRetrieval/) | CampaignDocs eRetrieval site for the city; the city's 2026 candidate handbook cites a southtechhosting.com address (seen in an excerpt). |
| St. Helena | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | probe | [link](https://www.southtechhosting.com/StHelenaCity/CampaignDocsWebRetrieval/) | A script request to the address answered 200 with a CampaignDocs eRetrieval page (results.md section 1); the page's contents, and whether the city still files there, were not read. A Napa Valley Register excerpt (undated) had said "Helena" had some filings online. |
| Yountville | netfile | TOY | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://ssl.netfile.com/static/agency/toy/) | NetFile public access portal titled Town of Yountville (search excerpt). |

### San Francisco

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **City and County of San Francisco** | netfile | SFO | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=sfo) | Ethics Commission is filing officer; the e-filed transactions are republished on DataSF (see ../campaign-finance-survey/). |

### San Mateo County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of San Mateo** | netfile | MAT | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=mat) | Registration and Elections Division provides NetFile; page says candidates and committees file electronically. |
| Atherton | unknown | - | Not determined | none | - |  |
| Belmont | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | probe | [link](https://www.southtechhosting.com/BelmontCity/CampaignDocsWebRetrieval/) | A script request to the address answered 200 with a CampaignDocs eRetrieval page (results.md section 1); the page's contents, and whether the city still files there, were not read. The city's election page says the City Clerk maintains the statements and links 'View Campaign Statements (Form 460)'; that link's target was not seen. |
| Brisbane | unknown | - | Not determined | none | - |  |
| Burlingame | netfile | CBG | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/CBG/campaign/search-entities) | NetFile public portal titled City of Burlingame lists the city's committees (search excerpt). The county's candidate guide says county NetFile is optional for city candidates, who file with the City Clerk. |
| Colma | unknown | - | Not determined | none | - |  |
| Daly City | own-site | - | Documents or a page the jurisdiction hosts itself | read | [link](https://www.dalycity.org/1107/City-Council-Campaign-Statements) | City pages list each Form 460 as a PDF by period, for council candidates and for committees. |
| East Palo Alto | netfile | EPA | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=EPA) |  |
| Foster City | netfile | FOS | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/FOS/campaign) |  |
| Half Moon Bay | netfile | HMB | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=HMB) | NetFile public portal titled City of Half Moon Bay (search excerpt). |
| Hillsborough | unknown | - | Not determined | none | - |  |
| Menlo Park | own-site | - | Documents or a page the jurisdiction hosts itself | excerpt-third-party | [link](https://www.menlopark.gov/) | NetFile-generated Form 460 PDFs are posted on the city's site (a 2024 file); a NetFile public portal for the city was not found. |
| Millbrae | netfile | MLBR | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/MLBR/campaign/search-entities) | NetFile public portal titled City of Millbrae lists 2026 candidate committees (search excerpt); the city's 2026 candidate information also names NetFile. |
| Pacifica | netfile | PAC | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/PAC/campaign/transactions) | The city's forms page also lists older Form 460 PDFs (2019) by hand. |
| Portola Valley | unknown | - | Not determined | none | - |  |
| Redwood City | netfile | RWC | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/RWC/campaign) |  |
| San Bruno | netfile | BRU | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=BRU) |  |
| San Carlos | netfile | SCS | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?aid=scs) |  |
| San Mateo | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://www.cityofsanmateo.org/4664/Council-Campaign-Financing-Dashboard) | City runs a Council Campaign Financing Dashboard and points to the NetFile portal for direct filings. |
| South San Francisco | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | probe | [link](https://www.southtechhosting.com/SouthSanFranciscoCity/CampaignDocsWebRetrieval/) | A script request to the address answered 200 with a CampaignDocs eRetrieval page (results.md section 1); the page's contents, and whether the city still files there, were not read. |
| Woodside | unknown | - | Not determined | none | - |  |

### Santa Clara County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of Santa Clara** | netfile | SCC | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/SCC/campaign/transactions) | Portal page says results are from electronic filings only and that paper-filing transactions are not included. County ordinance requires county candidates to e-file with the Registrar of Voters. |
| Campbell | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://www.southtechhosting.com/CampbellCity/CampaignDocsWebRetrieval/) | City page (fetched) links a 'Public Access Portal' implemented in January 2022 covering open committees, current officeholders and 2022 candidates; earlier filings are PDFs on the city site. |
| Cupertino | own-site | - | Documents or a page the jurisdiction hosts itself | read | [link](https://apps.cupertino.org/campaignfinance/searchdata.aspx) | City-hosted search page for CampaignDocs reports: Forms 460, 496 and 497, with a list of open committees. |
| Gilroy | netfile | GIL | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/GIL/campaign) | NetFile pages titled City of Gilroy (legacy portal, committee list and a filing page) answer for code GIL. |
| Los Altos | unknown | - | Not determined | none | - |  |
| Los Altos Hills | unknown | - | Not determined | none | - |  |
| Los Gatos | netfile | GAT | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/GAT/campaign) | A NetFile agency page for code GAT (Clerk Department) was seen. |
| Milpitas | netfile | MIL | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/MIL/campaign) | A NetFile portal page titled City of Milpitas Electronic Filing System answers for code MIL. |
| Monte Sereno | unknown | - | Not determined | none | - |  |
| Morgan Hill | netfile | MGH | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://netfile.com/public/MGH/campaign) | Code taken from one third-party repository's list (ThePillory/thepillory-web pull request 139); no NetFile page for this code was seen. |
| Mountain View | netfile | MTV | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/MTV/campaign) | NetFile pages titled City of Mountain View (portal and agency page) answer for code MTV. |
| Palo Alto | own-site | CPA | Documents or a page the jurisdiction hosts itself | read | [link](https://efile.cityofpaloalto.org/public/search/campaign) | City Clerk page (fetched) says the city uses an online system called eFile to display candidate and committee statements, at a city-domain address; Form 460 PDFs for 2022 and 2024 candidates were seen there. A NetFile page for code CPA also exists, and a third-party repository reports no NetFile transactions for it since 2025. The eFile vendor is not named on the page. |
| San Jose | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://www.southtechhosting.com/SanJoseCity/CampaignDocsWebRetrieval/) | City page links CampaignDocs eRetrieval; an earlier NetFile site exists (agency number 34 in a third-party repository) with no transactions since 2025. |
| Santa Clara | netfile | CSC | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/CSC/campaign) | NetFile pages titled City of Santa Clara - Electronic Filing System (portal and agency page) answer for code CSC. |
| Saratoga | netfile | STG | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://netfile.com/public/STG/campaign) | Code taken from one third-party repository's list (ThePillory/thepillory-web pull request 139); no NetFile page for this code was seen. |
| Sunnyvale | netfile | COS | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/COS/campaign) | NetFile pages titled City of Sunnyvale (landing and agency page) answer for code COS. |

### Solano County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of Solano** | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://campaign.solanocounty.com/CampaignDocsWebRetrieval/) | CampaignDocs eRetrieval: search of redacted forms (460, 410, 501, 470 and others) filed by local filers. |
| Benicia | unknown | - | Not determined | none | - | Local news posts committee Form 460 PDFs; no city portal was found. |
| Dixon | unknown | - | Not determined | none | - |  |
| Fairfield | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://www.fairfield.ca.gov/government/city-clerk/election-information/campaign-finance-disclosure) | City page says candidates get a NetFile user id; the agency code was not shown. |
| Rio Vista | unknown | - | Not determined | none | - |  |
| Suisun City | unknown | - | Not determined | none | - |  |
| Vacaville | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://www.cityofvacaville.gov/government/city-clerk/campaign-contributions) | City page names NetFile as the filings portal and lists 2020 and 2021 filings. |
| Vallejo | own-site | - | Documents or a page the jurisdiction hosts itself | read | [link](https://www.cityofvallejo.net/cms/DocContainerLinks.aspx?key=16925367-16925451-17988873-712676-17988878-7) | City Clerk's 'Campaign Statements Filed' document library lists redacted PDFs by filer and period, including files named 'Amendment' (2022 entries seen). The clerk's election page says unredacted forms can be reviewed at the clerk's office, and the 2026 candidate handbook says filings go to the clerk in hard copy with a wet signature (with a few exceptions). |

### Sonoma County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of Sonoma** | netfile | SON | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/landing/SON/campaign) | County pages say NetFile; an older county page names SouthTech eRetrieval, so the system changed or two pages disagree. |
| Cloverdale | unknown | - | Not determined | none | - |  |
| Cotati | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://www.southtechhosting.com/CotatiCity/CampaignDocsWebRetrieval/) | CampaignDocs eRetrieval site for the city. |
| Healdsburg | own-site | - | Documents or a page the jurisdiction hosts itself | read | [link](https://healdsburg.gov/DocumentCenter/View/18704/Kelley_Form-460_09262024_Redacted) | A 2024 Form 460 is posted as a redacted PDF on the city site. |
| Petaluma | netfile | PET | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://ssl.netfile.com/pub2/Default.aspx?aid=PET) | City page says all disclosures are filed electronically through NetFile. |
| Rohnert Park | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | probe | [link](https://www.southtechhosting.com/RohnertParkCity/CampaignDocsWebRetrieval/) | A script request to the address answered 200 with a CampaignDocs eRetrieval page (results.md section 1); the page's contents, and whether the city still files there, were not read. |
| Santa Rosa | netfile | CSR | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://ssl.netfile.com/static/agency/csr/) |  |
| Sebastopol | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | probe | [link](https://www.southtechhosting.com/SebastopolCity/CampaignDocsWebRetrieval/) | A script request to the address answered 200 with a CampaignDocs eRetrieval page (results.md section 1); the page's contents, and whether the city still files there, were not read. |
| Sonoma | netfile | SMA | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=SMA) | NetFile public portal titled City of Sonoma Electronic Filing System; the city's page says it has a public portal for all campaign and committee filings (search excerpts). |
| Windsor | unknown | - | Not determined | none | - |  |
