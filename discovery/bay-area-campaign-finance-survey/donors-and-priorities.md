# Recognising the same donor, and which large donors state a priority in their own words

**Kind of hop: a survey.** This file answers charter questions 3 and 4 for the jurisdictions outside San Francisco. San Francisco's answers are in `../campaign-finance-survey/findings.md` section 5 and `../donor-priorities-survey/findings.md`; the rubric below is that survey's. Readings are for later Steps to weigh, not decisions. Priorities below are summaries of search-result excerpts and news pages, each with its link: they are leads for a reporter to check, not verified statements.

## 3. Recognising the same donor across filings and jurisdictions

**There is no donor identifier shared across jurisdictions, and none inside a jurisdiction except for committees.**

- **What a NetFile transaction carries about the giver** (from NetFile's Connect2 transaction schema): a name, the donor's own FPPC id (meaningful only when the giver is a committee), occupation, employer and two address lines. Individuals and businesses have no id. The same record shape is returned for every NetFile agency, so one parser serves all NetFile cities (`results.md` section 7b lists the fields actually returned).
- **Committee donors carry a state-style id**, the same number in every jurisdiction that records it. In San Francisco 1,034 of 1,156 state-style ids resolved to California's own committee records (earlier survey). Open Disclosure keys Oakland committee pages by such an id (for example `/committee/1410279/`).
- **Everyone else is matched by name**, with the problems the San Francisco survey measured: one company under up to ten spellings; a company, its political committee and a committee "sponsored by" it as three different filers. Oakland's top 25 lines show the same pattern: IFPTE Local 21 appears under four spellings (the union, its "TJ Anthony PAC Fund", its "Issues PAC" and "Local 21, AFL-CIO"), SEIU Local 1021 under two PACs, the Realtors under two organisations and Revitalize East Bay Committee under two capitalisations. The 25 lines are 18 donors.
- **Money passes through committees.** Philip Dreyfuss gave through a committee he funded, "Foundational Oakland Unites", which appears as a separate Oakland giver ($195,000) beside his own $1,025,065 (KRON4, Oaklandside); Oaklandside reported in 2024 a $185,000 transfer between two such committees (unverified, excerpt). The giver in the second committee's filing is the first committee, so the original donor has to be followed back by hand.
- **The aggregator's grouping is by employer, not by person.** Oakland's Open Disclosure groups different spellings of an employer or occupation; The Ballot Book lists contributors with employer, occupation and "aggregated contributor totals" (its feature page, excerpt). Neither is an identity for the giver.
- **The same donors do appear in several jurisdictions.** `survey.py` takes Oakland's 25 largest itemized lines since 2022 and looks for the same name as filed in San Francisco's Schedule A (`results.md` section 5, run of 5 December 2026): 13 of the 24 lines it could check have a same-name giver in San Francisco (SEIU 1021's two PACs, IFPTE Local 21's four lines, the two Realtors organisations, PG&E Corporation, Arthur Rock, Philip Dreyfuss, Blue Shield of California, the Northern California Carpenters' small contributor committee), 11 have none, and one (Foundational Oakland Unites) was not checked because the request was refused (HTTP 403). In donor terms, 8 of the 18 Oakland donors recur in San Francisco by exact name. The test undercounts (a different spelling shows zero: Kaiser Permanente files under another name) and can overcount (two people with one name).
  - Other individuals found in more than one place by name: John Pritzker (San Francisco Measures D, E and F donor; named by the Chronicle as one of the largest contributors to the 2024 Oakland mayor recall) (unverified, excerpt); Michael Moritz (San Francisco measure donor; $2 million to committees behind the San Jose mayor's governor bid, state money) (unverified, excerpt).

Readings: an identity for individuals across cities would have to be a name plus employer plus zip, shown as "same name", never as "same person"; committees can be joined by id; sponsors and transfer chains need a person.

## 4. Which large donors state a priority in their own words at a citable link

Rubric (from the San Francisco donor survey): **A** = the donor's own statement of a priority about a local-government issue, at a stable URL; **B** = own words seen only through a third party's page, or not about local government; **C** = known only from news or other third-party material; **D** = nothing found. The Project Memory entries say credible news reports about large donors' priorities are enough when sources are tracked, and that none of this needs to be airtight; class C bullets are therefore usable as leads, and the classes are kept apart so a reader can see which is which.

### Oakland: the 25 largest lines, grouped into 18 donors

The frame is the ranked list `survey.py` produces (itemized receipts since 1 January 2022 across all Oakland committees, `results.md` section 4). `survey_lib.py` holds the grouping and the sources (`DONOR_GROUPS`), and `results.md` section 9 recomputes the shares below from the live list. Search-result excerpts were read for each source; no donor's own site was opened in full.

| Donor (lines in the top 25) | Dollars | Class | Likely priorities, from the sources | Where to check |
|---|---|---|---|---|
| IFPTE Local 21 (4) | $1,426,161 | A | City-employee union. Its endorsement criteria name respect for public service and maintaining or expanding public services and infrastructure; its press releases back Oakland's budget that protects services and endorse Oakland candidates and measures. | `ifpte21.org/endorsement-process/`; `ifpte21.org/2023/06/22/press-release-oakland-city-workers-applaud-adoption-of-budget-that-protects-public-services` |
| SEIU Local 1021 (2) | $1,003,500 | A | Public-sector and healthcare workers' union; publishes endorsement lists for council races and county measures (San Jose, Mountain View, Milpitas and a county transit measure in November 2026). | `seiu1021.org/post/election-endorsements-nov-3-2026` |
| Realtors: National Association and California Association (2) | $652,000 | A | Oppose local property-tax increases; a Realtors campaign-program page describes a local association's opposition to an Oakland property-tax increase, and the Chronicle names the California Association as leading the opposition to Oakland's 2026 parcel tax (Measure E). | `realtorparty.realtor/success-story/bar-issues0826` (measure and date not read); `sfchronicle.com/eastbay/article/oakland-cut-services-parcel-tax-22261107.php` |
| Philip Dreyfuss and his committee Foundational Oakland Unites (2) | $1,220,065 | C | Hedge-fund partner from Piedmont who paid for the 2024 recall campaigns against Oakland's mayor and the county district attorney; gave about half of Revitalize East Bay's 2024 money. | `oaklandside.org/2024/11/01/mayor-sheng-thao-recall-oakland-election-2024-dreyfuss-hedge-fund/`; `kron4.com/news/bay-area/who-is-funding-the-oakland-mayor-recall-campaign/` |
| Conservation Society of California, which runs the Oakland Zoo (1) | $1,054,163 | C | Put the 2022 zoo parcel tax (Measure Y) on the ballot and funded its campaign; priority is zoo funding. | `oaklandside.org/2022/10/21/election-2022-oakland-measure-y-zoo-parcel-tax/` |
| Jonathan Brooks (1) | $550,900 | C | Southern California financier tied to the proposed Oakland coal terminal; gave $550,000 to a committee backing a 2022 mayoral candidate. | `oaklandside.org/2022/10/26/oakland-election-big-spending-pacs-unions-coal-mayor-council-2022/`; `therealdeal.com/san-francisco/2022/10/31/oakland-mayoral-candidate-raises-550k-in-coal-cash/` |
| Revitalize East Bay Committee (2) | $461,261 | C | Started by a downtown Oakland real-estate investor; its own Form 460 names it the Oakland chapter of the Abundance Network; funded by a few wealthy individuals and companies; backed an Uptown project and mayoral and council candidates. | `oaklandside.org/2025/04/14/oakland-real-estate-investors-pour-money-into-uptown-project/`; the committee's February 2026 Form 460 on `oaklandside.org` |
| Oakland Education Association (1) | $258,807 | C | Teachers' union; endorses school-board slates; backed candidates favouring classroom investment and competitive teacher pay. | `oaklandside.org/2026/10/27/oakland-school-board-election-2026-endorsements-campaign-spending/` |
| Kaiser Permanente (1) | $250,000 | C | Oakland-headquartered health system; $100,000 to a 2024 Oakland committee; no stated Oakland priority read. | `oaklandside.org/2024/08/06/political-committees-are-raising-big-money-to-influence-oakland-voters/` |
| Oakland firefighters, IAFF Local 55 (1) | $230,000 | B | Funds and backs public-safety taxes (Measure E, 2026); a Local 55 board member is quoted "Yes on Measure E" to keep fire stations open, on another union's press release. | `ifpte21.org/2026/04/13/press-release-oakland-mayor-labor-unions-and-community-members-unite-to-launch-citywide-campaign-to-safeguard-services-and-keep-fire-stations-open/`; `kqed.org/news/12086350/...` |
| East Bay Community Foundation (1) | $225,000 | C | Philanthropy for Alameda and Contra Costa counties; funded all $37,000 of a 2026 committee supporting Oakland's Measure EE. | `oaklandside.org/2026/10/29/incumbents-dominate-fundraising-in-oakland-elections-this-year/` |
| Alameda Labor Council, AFL-CIO (1) | $209,000 | B | Union federation; a voter-guide listing describes its aim as improving working families' lives and lists its 2026 county-measure endorsements. | `bluevoterguide.org/endorser-org/Alameda_Labor_Council_AFL-CIO/CA/1349`; `californiachoices.org/alameda-ballot-endorsements-november-2026` |
| Blue Shield of California (1) | $203,000 | C | Health insurer; $100,000 to a 2024 Oakland committee; no stated Oakland priority read. | same Oaklandside article as Kaiser |
| Arthur Rock (1) | $200,800 | C | Retired venture capitalist who funds charter-school and school-board causes (Oakland's Power2Families in 2020; the San Francisco school-board recall). | `missionlocal.org/2022/01/who-is-funding-the-school-board-recall/` |
| California Teachers Association (1) | $186,300 | D | Nothing about Oakland read. | none |
| PG&E (1) | $155,200 | C | Utility; $50,000 to a 2024 Oakland committee; Oakland's council has urged it to underground lines in Montclair; no donor statement about the contribution read. | same Oaklandside article; `ktvu.com/news/oakland-city-council-wants-pge-bury-power-lines-in-montclair` |
| Farhad Ebrahimi (1) | $150,000 | C | Individual; Transparency USA lists $910,000 given in the 2024 cycle, mostly to progressive and environmental-justice committees. | `transparencyusa.org/ca/contributor/farhad-ebrahimi` |
| Northern California Carpenters Regional Council (1) | $150,000 | B | Construction-trades union backing housing production; its executive secretary is quoted saying the union will produce housing at all income levels. | `calmatters.org/housing/2023/04/california-housing-law-union-dispute-2/` |

Shares for Oakland (18 donors, $8,586,157 across the 25 lines):

| Class | Donors | Share of donors | Dollars | Share of dollars |
|---|---|---|---|---|
| A: own statement at a citable link | 3 | 17% | $3,081,661 | 36% |
| B: own words via another page | 3 | 17% | $589,000 | 7% |
| C: news or third-party only | 11 | 61% | $4,729,196 | 55% |
| D: nothing found | 1 | 6% | $186,300 | 2% |

So a donor with a link of its own can be shown for about one in six Oakland donors and a little over a third of the money; with news material allowed (the maintainer's standard), 17 of 18 donors and 98% of the money have some source. The A group is organised labour and the Realtors; the individuals and funds behind committees (Dreyfuss, Brooks, Rock, Ebrahimi) are class C, which matches the San Francisco pattern (organisations about 39% class A, individuals about 6%). Class A for the Realtors rests on a campaign-program page about a local association (measure and date not read), so it is the weakest of the three.

### Other cities: donors named in reporting, with no ranked list yet

Ranked donor lists for these cities come from NetFile's itemized rows, which `survey.py` reads for each profiled NetFile city and prints as the ten largest givers per city (`results.md` section 8); applying the rubric to those lists gives each city's share. (Peradapt could not verify this: those donor lists are empty) What reporting names so far:

| City | Donor named | Gave to | What was read | Class |
|---|---|---|---|---|
| San Jose | SEIU Local 1021 | Council candidates (endorsements) | Its endorsement page lists San Jose District 5 and District 9 candidates | A |
| San Jose | South Bay Labor Council's committee | A council race (more than $143,000, San José Spotlight excerpt) (unverified) | Nothing from its own site read | D |
| San Jose | The 49ers | 2026 independent spending (largest spender, Silicon Valley Voice excerpt) (unverified) | Nothing from the team's own site read | D |
| San Jose | Michael Moritz | Committees behind the mayor's governor bid ($2 million, state filings) (unverified) | Chronicle tracker excerpt | C |
| Redwood City | A real-estate association (name not read) | Committee opposing the 2026 Measure E ($160,000) | Redwood City Pulse headline and excerpt | C |
| Redwood City | California Apartment Association (as "Protect Affordable Housing in Redwood City, a project of ...") | Same measure fight | The committee's name states a priority; seen in NetFile rows (excerpt) | B |
| Sausalito | Sierra Club, Sausalito Chamber of Commerce, Heath Ceramics and others | Endorse Measure X (zoning); donors to the three committees not read | County measure page, with Mayor Woodside among endorsers | C |
| Oakland (not in the top 25 by name) | Empower Oakland | School board and council races | Its Substack says its top priorities will be public safety and public schools and that it will publish polls | A |
| Oakland (not in the top 25 by name) | Abundant Oakland | Oakland races | Oaklandside quotes its aim to "structurally fix the city's biggest challenges"; the Chronicle calls it a housing and governance think tank | B |
| Berkeley, Hayward, Albany, Piedmont | none read | | Berkeley's 2024 mayoral race was funded by many small contributions and public matching funds (Berkeleyside, Patch); Hayward's and Albany's reported money came from union and measure committees (excerpts); Piedmont's 2026 reports were not read | not classified |

No share is computed outside Oakland: the other frames are donors that reporting happened to name, not ranked lists. The San Francisco shares are in the earlier survey.

## What would let a measurable result be written for this objective

The pending result concerns timing local reporters as they verify pairings; the maintainer reports no reporter to ask. The sources give three things a result could be written on without one: (1) the share of each jurisdiction's largest donors at each class, countable once a ranked list exists (Oakland's is above: 17% class A, 33% A or B, 94% with any source; San Francisco's is in the earlier survey; the other cities' lists come from `results.md` section 8); (2) the time one person takes to source and verify a handful of pairings from the filing sources in `jurisdiction-sources.md`, which the maintainer or a volunteer can time; (3) the share of cards whose money comes from a source that returns transaction rows (San Francisco, Oakland, NetFile through Connect2) rather than PDFs (San Jose). A reporter-timed result needs two or three reporters willing to be timed, found through the feedback route the maintainer wants on the cards; none was identified.
