# Where each Bay Area county and city publishes campaign filings

**Kind of hop: a survey** of sources outside the project (the filing systems of nine counties and 100 cities). This file answers charter question 1. The table is the hand-made record in `registry.py`; `results.md` (written by `survey.py`) probes every address below and records what answers.

## Summary

- **One vendor carries most of the region: NetFile.** 47 of 109 jurisdictions are recorded as NetFile: 37 on a page for that jurisdiction naming it, 10 only through a third party (a code repository that reads their NetFile transactions, or a county guide). Seven of the nine counties (Alameda, Contra Costa, Marin, San Francisco, San Mateo, Santa Clara, Sonoma) are NetFile agencies.
- **Two other systems and hand-posted PDFs make up the rest of what was found.** SouthTech's CampaignDocs eRetrieval serves Solano County, San Jose and Walnut Creek (a Granicus case study describes San Jose's move from NetFile to its govService DisclosureDocs and CampaignDocs, and San Jose's own page links a SouthTech-hosted address). Cupertino hosts a CampaignDocs search of its own. Daly City, Healdsburg, Menlo Park and Mill Valley post Form 460 PDFs on the city site.
- **54 jurisdictions have no confirmed filing source** (52 with nothing found, two with only a page whose system was not read). Napa County and all five Napa cities are among them. These are not shown as paper: no evidence was found either way.
- **Searchable data exists in three tiers.** (1) Open data with an API: San Francisco (DataSF, daily) and Oakland (data.oaklandca.gov, 17 datasets synced daily from NetFile). (2) NetFile's public portal with an Excel export of e-filed transactions per year: every NetFile agency. (3) PDF-only: SouthTech sites and city-posted files, searchable by filer or form but with no transaction rows.
- **E-filed only.** NetFile's Santa Clara County portal says its transaction results are from electronic filings only and exclude paper filings. Alameda County's Elections Commission (April 2025) asked for a report on "manual" campaign finance reports, so paper filings still exist there. Paper filings show as scanned images or nothing in transaction search.
- **Systems change.** San Jose and Palo Alto left NetFile (a third-party repository reports no NetFile transactions for either since 2025); Union City joins NetFile from 1 October 2025 and Newark's NetFile history starts in 2021; Richmond's starts in January 2018. History for a city therefore splits across systems.
- **NetFile's newest public interface is closed to scripts.** Since about 21 October 2026, NetFile's portal API answers 401 unless a browser has passed a Cloudflare Turnstile check, according to two independent code repositories (see `updates-and-amendments.md`). The older Connect2 filing log, filing record and PDF image endpoints were still answering for those developers. This is the main obstacle to polling the NetFile jurisdictions.

## How the codes and addresses were found

NetFile agency codes (the `aid`) are NetFile's own and do not follow the city name (Novato is NVO, San Francisco SFO, Union City UNION). A code appears here only where a portal page or excerpt showed it; a search for one city returned another city's portal several times (for example Napa returned Novato's), so codes are listed against the page that named them. `basis` in the table is:

- `read`: a page for that jurisdiction (its own or its portal page) was seen, as a search-result excerpt or fetched page, and names the system;
- `excerpt-third-party`: only someone else's page names the system;
- `none`: nothing confirming was found.

What a record holds, by system:

- **NetFile e-filed transaction.** Fields (from NetFile's Connect2 transaction schema): record id, filing id, agency, filer FPPC id and local id, filer name, date, amount and amount type, transaction type, donor or payee name, intermediary, candidate, the donor's own FPPC id (for committees), a code, description, occupation, employer and address lines. The public portal also lists each committee's filings with form, period and date; filings are PDFs with a "Form 460" image per filing.
- **Oakland open data.** One dataset per schedule (17), "itemized ($100 or more) e-filed" rows from 2011 to the present; the Schedule A dataset is titled "Monetary Contributions" and a data key defines the columns.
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
| Berkeley | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://berkeleyca.gov/your-government/elections/campaign-finance) | City page says anyone can view campaign reports on NetFile; the agency code was not shown. |
| Dublin | netfile | DUB | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=dub) |  |
| Emeryville | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://www.ci.emeryville.ca.us/) | Form 460 images served from NetFile's image endpoint; no city page was read. |
| Fremont | netfile | FRE | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://ssl.netfile.com/static/agency/fre/) |  |
| Hayward | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/AllFilingsByCandidate.aspx?id=171876130&candidate=Mark+Salinas) | A NetFile public-portal page titled City of Hayward lists filings; the agency code was not shown. |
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
| Brentwood | unknown | - | Not determined | none | [link](https://brentwoodca.gov/gov/council/statements.asp) | City page 'statements' found; its system was not read. |
| Clayton | unknown | - | Not determined | none | - |  |
| Concord | netfile | CCD | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/CCD/campaign) |  |
| Danville | unknown | - | Not determined | none | - |  |
| El Cerrito | unknown | - | Not determined | none | - |  |
| Hercules | unknown | - | Not determined | none | - |  |
| Lafayette | unknown | - | Not determined | none | - |  |
| Martinez | unknown | - | Not determined | none | [link](https://www.cityofmartinez.org/government/city-clerk/fppc-reporting) | City FPPC reporting page found; its system was not read. |
| Moraga | unknown | - | Not determined | none | - |  |
| Oakley | unknown | - | Not determined | none | - |  |
| Orinda | unknown | - | Not determined | none | - |  |
| Pinole | unknown | - | Not determined | none | - |  |
| Pittsburg | netfile | PBG | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=PBG) |  |
| Pleasant Hill | unknown | - | Not determined | none | - |  |
| Richmond | netfile | RICH | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=RICH) | City began NetFile in January 2018; earlier reports are separate files on the city site. |
| San Pablo | unknown | - | Not determined | none | - |  |
| San Ramon | unknown | - | Not determined | none | [link](https://www.sanramon.ca.gov/) | City campaign finance statements page found; its system was not read. |
| Walnut Creek | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://www.southtechhosting.com/WalnutCreekCity/eCampaign) | City FPPC page links the filer login on SouthTech's eCampaign. |

### Marin County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of Marin** | netfile | CMAR | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?aid=cmar) | County ordinance 3805 requires local committees to file through the county e-filing program; reports are posted online. |
| Belvedere | unknown | - | Not determined | none | - |  |
| Corte Madera | unknown | - | Not determined | none | - |  |
| Fairfax | unknown | - | Not determined | none | - |  |
| Larkspur | unknown | - | Not determined | none | - |  |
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
| **County of Napa** | unknown | - | Not determined | none | [link](https://www.napacounty.gov/2184/Candidate-Guide-PDF) | A Napa Valley Register article (date not read) says the Board of Supervisors endorsed electronic campaign statements with online public access; the 2026 candidate guide was found but no portal was confirmed. |
| American Canyon | unknown | - | Not determined | none | [link](https://www.americancanyon.gov/Work/Elections-Central/Campaign-Filings-and-FPPC-Resources) | City page on campaign filings found; its system was not read. |
| Calistoga | unknown | - | Not determined | none | - |  |
| Napa | unknown | - | Not determined | none | - |  |
| St. Helena | unknown | - | Not determined | none | - |  |
| Yountville | unknown | - | Not determined | none | - |  |

### San Francisco

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **City and County of San Francisco** | netfile | SFO | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=sfo) | Ethics Commission is filing officer; the e-filed transactions are republished on DataSF (see ../campaign-finance-survey/). |

### San Mateo County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of San Mateo** | netfile | MAT | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=mat) | Registration and Elections Division provides NetFile; page says candidates and committees file electronically. |
| Atherton | unknown | - | Not determined | none | - |  |
| Belmont | unknown | - | Not determined | none | [link](https://www.belmont.gov/our-city/city-government/election-information/campaign-contributions) | City campaign contributions page found; its system was not read. |
| Brisbane | unknown | - | Not determined | none | - |  |
| Burlingame | unknown | - | Not determined | excerpt-third-party | [link](https://www.burlingame.org/DocumentCenter/View/9330/November-3-2026-Candidate-Guide) | The city hosts the county's candidate guide, which says the county Registration and Elections Division provides NetFile for local candidates; whether city filings sit under the county's code (MAT) was not checked. |
| Colma | unknown | - | Not determined | none | - |  |
| Daly City | own-site | - | Documents or a page the jurisdiction hosts itself | read | [link](https://www.dalycity.org/1107/City-Council-Campaign-Statements) | City pages list each Form 460 as a PDF by period, for council candidates and for committees. |
| East Palo Alto | netfile | EPA | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=EPA) |  |
| Foster City | netfile | FOS | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/FOS/campaign) |  |
| Half Moon Bay | unknown | - | Not determined | none | - |  |
| Hillsborough | unknown | - | Not determined | none | - |  |
| Menlo Park | own-site | - | Documents or a page the jurisdiction hosts itself | excerpt-third-party | [link](https://www.menlopark.gov/) | NetFile-generated Form 460 PDFs are posted on the city's site (a 2024 file); a NetFile public portal for the city was not found. |
| Millbrae | unknown | - | Not determined | none | - |  |
| Pacifica | netfile | PAC | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/PAC/campaign/transactions) | The city's forms page also lists older Form 460 PDFs (2019) by hand. |
| Portola Valley | unknown | - | Not determined | none | - |  |
| Redwood City | netfile | RWC | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/RWC/campaign) |  |
| San Bruno | netfile | BRU | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?AID=BRU) |  |
| San Carlos | netfile | SCS | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://public.netfile.com/pub2/?aid=scs) |  |
| San Mateo | netfile | - | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://www.cityofsanmateo.org/4664/Council-Campaign-Financing-Dashboard) | City runs a Council Campaign Financing Dashboard and points to the NetFile portal for direct filings. |
| South San Francisco | unknown | - | Not determined | none | - | Search returned only San Francisco's NetFile code (SFO), which is not this city. |
| Woodside | unknown | - | Not determined | none | - |  |

### Santa Clara County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of Santa Clara** | netfile | SCC | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/SCC/campaign/transactions) | Portal page says results are from electronic filings only and that paper-filing transactions are not included. County ordinance requires county candidates to e-file with the Registrar of Voters. |
| Campbell | unknown | - | Not determined | none | [link](https://www.campbellca.gov/1098/Campaign-Disclosure-Forms-and-Filings) | City page found; its system was not read. |
| Cupertino | own-site | - | Documents or a page the jurisdiction hosts itself | read | [link](https://apps.cupertino.org/campaignfinance/searchdata.aspx) | City-hosted search page for CampaignDocs reports: Forms 460, 496 and 497, with a list of open committees. |
| Gilroy | netfile | GIL | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://netfile.com/public/GIL/campaign) | Code taken from a third-party repository that reads NetFile transactions for it. |
| Los Altos | unknown | - | Not determined | none | - |  |
| Los Altos Hills | unknown | - | Not determined | none | - |  |
| Los Gatos | netfile | GAT | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://netfile.com/public/GAT/campaign) | Code taken from a third-party repository that reads NetFile transactions for it. |
| Milpitas | netfile | MIL | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://netfile.com/public/MIL/campaign) | Code taken from a third-party repository that reads NetFile transactions for it. |
| Monte Sereno | unknown | - | Not determined | none | - |  |
| Morgan Hill | netfile | MGH | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://netfile.com/public/MGH/campaign) | Code taken from a third-party repository that reads NetFile transactions for it. |
| Mountain View | netfile | MTV | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://netfile.com/public/MTV/campaign) | Code taken from a third-party repository that reads NetFile transactions for it. |
| Palo Alto | unknown | CPA | Not determined | read | [link](https://www.paloalto.gov/Departments/City-Clerk/Municipal-Elections) | City page names an 'eFile' public portal; a third-party repository reports no NetFile transactions for code CPA since 2025, so the city appears to have left NetFile (new vendor not confirmed). |
| San Jose | southtech | - | Searchable portal of redacted PDF filings (search by filer or form) | read | [link](https://www.southtechhosting.com/SanJoseCity/CampaignDocsWebRetrieval/) | City page links CampaignDocs eRetrieval; an earlier NetFile site exists (agency number 34 in a third-party repository) with no transactions since 2025. |
| Santa Clara | netfile | CSC | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://netfile.com/public/CSC/campaign) | Code taken from a third-party repository that reads NetFile transactions for it. |
| Saratoga | netfile | STG | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://netfile.com/public/STG/campaign) | Code taken from a third-party repository that reads NetFile transactions for it. |
| Sunnyvale | netfile | COS | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | excerpt-third-party | [link](https://netfile.com/public/COS/campaign) | Code taken from a third-party repository that reads NetFile transactions for it. |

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
| Vallejo | unknown | - | Not determined | none | - | City election page says Form 460s can be reviewed through a link whose system was not read. |

### Sonoma County and its cities

| Jurisdiction | System | NetFile code | What is published | Basis | Source | Note |
|---|---|---|---|---|---|---|
| **County of Sonoma** | netfile | SON | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://netfile.com/public/landing/SON/campaign) | County pages say NetFile; an older county page names SouthTech eRetrieval, so the system changed or two pages disagree. |
| Cloverdale | unknown | - | Not determined | none | - |  |
| Cotati | unknown | - | Not determined | none | - |  |
| Healdsburg | own-site | - | Documents or a page the jurisdiction hosts itself | read | [link](https://healdsburg.gov/DocumentCenter/View/18704/Kelley_Form-460_09262024_Redacted) | A 2024 Form 460 is posted as a redacted PDF on the city site. |
| Petaluma | netfile | PET | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://ssl.netfile.com/pub2/Default.aspx?aid=PET) | City page says all disclosures are filed electronically through NetFile. |
| Rohnert Park | unknown | - | Not determined | none | - |  |
| Santa Rosa | netfile | CSR | Searchable portal; Excel export of e-filed transactions by year; PDF per filing | read | [link](https://ssl.netfile.com/static/agency/csr/) |  |
| Sebastopol | unknown | - | Not determined | none | - |  |
| Sonoma | unknown | - | Not determined | none | - |  |
| Windsor | unknown | - | Not determined | none | - |  |

