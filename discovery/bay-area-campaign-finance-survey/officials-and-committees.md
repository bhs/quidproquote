# Sitting officials, filing completeness and how committees tie to an official

**Kind of hop: a survey.** This file answers charter question 2 for eight cities chosen to span sizes: two large (Oakland, San Jose), three medium (Berkeley, Hayward, Redwood City) and three small (Albany, Piedmont, Sausalito). San Francisco was profiled in full by an earlier survey (`../campaign-finance-survey/findings.md`). The size bands are approximate (recalled); the choice leaves out the 92 other Bay Area cities and eight counties, which this survey does not profile. Rosters and committee names below come from the pages named in each section; Oakland's officials are matched on the city's open-data portal (`results.md` section 4). For the other seven cities, committee names come from the portal pages, city pages and news excerpts named below, and `results.md` section 6 holds the Legistar rosters. `results.md` section 8 matches their officials on itemized NetFile rows; on 5 December 2026 the transaction export refused every request, so no itemized row was read for them and no official outside Oakland was matched on rows. The script requests NetFile's transaction search as well as the export, and section 8 shows what each returned.

## What was profiled

| City | Size | Filing source | Roster | Officials | Committees tied to them |
|---|---|---|---|---|---|
| Oakland | large | NetFile (COAK) plus open data (Socrata) | City Council & Leadership page: mayor, one at-large and seven district seats | 9 | All 9 matched to named committees with row counts and Schedule A totals (below) |
| San Jose | large | SouthTech CampaignDocs (PDFs) | Mayor Matt Mahan, Vice Mayor Pam Foley (Wikipedia), Districts 1 to 5 from the county registrar's page; Districts 6 to 10 come from the Legistar roster (`results.md` section 6) | 11 seats | No filing rows exist to match; committees are found by filer in PDFs |
| Berkeley | medium | NetFile (BRK) plus city-posted PDFs | Council agendas of 20 January and 1 December 2026: mayor and Districts 1 to 8 | 9 | Committee names seen for the mayor; the city's public-financing sheets list committees by candidate |
| Hayward | medium | NetFile (HWD) | City Council page: mayor and six councilmembers (at-large; first district-based election was 3 November 2026) | 7 | Per-candidate NetFile page for the mayor; 2026 committee totals for two officials |
| Redwood City | medium | NetFile (RWC) plus city candidate pages | City members page and county LAFCO table: Districts 1 to 7 | 7 | City page links each candidate's Form 460; measure committees seen on the NetFile portal (excerpt) |
| Albany | small | NetFile (ALB) | City Council page: mayor, vice mayor and three members, at large | 5 | Measure committee seen; no sitting official's committee name read |
| Piedmont | small | NetFile (PMT), with county log entries | Council minutes of June and August 2026: mayor, vice mayor, three members | 5 | Measure committees seen; no sitting official's committee name read |
| Sausalito | small | NetFile (SAU) | City Council page: mayor, vice mayor, three members | 5 | Mayor's committee and its rows seen in the portal; three Measure X committees listed by the city |

Rosters describe the councils sitting on 5 December 2026. Members elected on 3 November 2026 take office in December 2026 or January 2027 in most of these cities (Piedmont's mayor is termed out; Redwood City's three incumbents on the ballot were unopposed; Hayward's mayor and two councilmembers were re-elected), so a roster can change within weeks, and a committee tied to an official today may be a former official's next month.

## Oakland: all nine officials matched

`results.md` section 4 (run of 5 December 2026) matches the mayor and eight council seats to committee names in the Schedule A open-data dataset (73,043 itemized rows, transaction dates 7 October 2010 to 30 June 2026). The match is the official's surname inside the recipient name. The totals add every row of a committee in the dataset, including rows from amended report versions; `results.md` section 4b gives each committee's total with one row per transaction, and the dollar figures below may be higher than that (unverified). It returned 33 committee lines for 32 distinct committees:

| Official | Committees whose name carries theirs | What they are |
|---|---|---|
| Barbara Lee (Mayor) | 3 | 2026 campaign ($450,028, 1,732 rows); officeholder account ($42,990); a "Citizens For A Brighter Oakland Future" committee naming her ($4,000) |
| Rowena Brown (At Large) | 2 | 2024 campaign ($81,336); officeholder account ($11,100) |
| Zac Unger (D1) | 4 | 2024 campaign ($180,707); officeholder ($5,200); a committee supporting him sponsored by Firefighters Local 55 ($30,700); a committee opposing him that also names two other candidates ($195,000) |
| Charlene Wang (D2) | 3 | 2026 district campaign ($203,620); 2024 at-large campaign ($84,558); a district committee ($33,422, December 2024 to June 2026) |
| Carroll Fife (D3) | 7 | 2020 and 2024 campaigns ($193,919; $100,862); officeholder ($43,236); two committees supporting her shared with other candidates ($490,000 and $215,000); two committees opposing her ($215,000; $46,261) |
| Janani Ramachandran (D4) | 3 | 2026 campaign ($153,954); 2022 campaign ($140,570); officeholder ($28,210) |
| Noel Gallo (D5) | 4 | Campaigns for 2012, 2016, 2020 and 2024 ($4,300 to $80,051) |
| Kevin Jenkins (D6) | 3 | 2026 campaign ($148,400); officeholder ($74,800); 2022 campaign ($66,125) |
| Ken Houston (D7) | 4 | 2024 district campaign ($83,340); the shared committee opposing Unger ($195,000); two committees for a different candidate with the same surname, Michael Houston for City Auditor ($12,595; $5,000) |

What this shows about the tie:

- **Surname matching yields false and shared matches.** Two of Houston's four committees are for Michael Houston, a different candidate (for City Auditor) (recalled). The committee titled for Houston, a second candidate and against Unger appears under both officials ($195,000 in Schedule A; a Citeline analysis put it at $178,801 (unverified)). Fife's list includes committees spent against her.
- **One official, several offices and accounts.** Wang's 2024 committee is for the at-large seat she ran for and her 2026 committee is for District 2. Six officials (Lee, Brown, Unger, Fife, Ramachandran, Jenkins) have a committee named as an officeholder account or committee beside the campaign committee; Gallo's and Houston's committees are named only by election year or seat.
- **The filing carries an office field.** The Schedule A dataset has `tblcover_office_cd` and `tblcover_offic_dscr` columns (the office on the Form 460 cover page) and `committee_type`; `results.md` section 4 prints the office text for each matched committee, so the office sought is a filing fact and the person is still a name.
- **Recent money is not complete in the open data.** The latest transaction date is 30 June 2026 although the dataset was refreshed on 4 December 2026, so the pre-election statements for periods after that date were not in Schedule A; Oaklandside (29 October 2026) reported later balances for Mayor Lee (more than $296,000 spent, $168,299 left, over $68,000 of debt) (unverified, excerpt). Transactions of late contributions (Form 497) sit in a separate dataset (`qact-u8hq`).
- **Reconciliation was done only for San Francisco** (itemized plus unitemized Schedule A equals the Form 460 summary total for 54 committees). Oakland's Schedule A against its Summary Totals dataset (`rsxe-vvuw`) was not computed.

## The other seven cities

No itemized NetFile row was read for any of them (see the top of this file), so the committees below are the ones named on portal pages, city pages and in news excerpts, and none is matched to an official on rows.

**San Jose (SouthTech, no rows).** The city links CampaignDocs eRetrieval, which returns redacted PDFs by filer or form. A script cannot sum or match rows there, so an official's committees are found by reading filer lists. News names San Jose money rather than committees: the mayor's governor bid is funded through independent committees reporting to the state, with Michael Moritz the largest contributor at $2 million (San Francisco Chronicle tracker excerpt) (unverified), which sits on state filings outside every local source; the 49ers were reported as the largest independent spender in 2026 (Silicon Valley Voice, excerpt) (unverified).

**Berkeley.** The city's public-financing tracking sheets (PDFs, numbered, 2024) list committees by candidate, with a "(PF)" flag for public-financing participants, for example "Adena Ishii for Mayor of Berkeley 2024"; the city's page says the total a candidate raised is read from Form 460 filings in NetFile and that matching funds appear on Schedule I (Miscellaneous Increases to Cash), so a "raised" figure and Schedule A differ by the public match. The City Clerk's 2024 campaign contribution report (a PDF through 19 October 2024) is another record by committee. NetFile's newer Berkeley address shows rows such as a 3 October 2026 late contribution to "Berkeley Arts Coalition ... Yes on Measure Y" (excerpt), a measure committee with no official's name.

**Hayward.** NetFile's per-candidate page for Mark Salinas lists each filing with the committee that filed it ("Mark Salinas For Mayor Of Hayward 2022"), form, sequence (Original) and period, for example a period from 1 January to 30 June 2023. That page is a candidate-level tie kept by NetFile, not just a name match. Reported 2026 figures: Salinas had raised about $12,000, spent about $21,000 and held about $40,000 as of 19 September 2026 plus about $9,000 in late contributions by 1 October (Local News Matters, citing his disclosures) (unverified); George Syrop's 2026 committee reported $20,362 in and $21,388 out (East Bay Insiders capsule, excerpt) (unverified).

**Redwood City.** The city's candidate pages link each candidate's Form 460 and campaign-finance page, so the city, not only NetFile, ties a candidate to filings. Redwood City Pulse reports individual council campaigns by contributor type (2024: Padilla $26,460). NetFile's Redwood City transactions page lists filers that are not candidates, including "Affordable Redwood City 2024" (independent expenditures) and "Protect Affordable Housing in Redwood City, a project of California Apartment Assoc..." (October 2026, excerpt); Pulse reports a real-estate association gave $160,000 to the committee opposing the 2026 Measure E.

**Albany.** The Ballot Book lists "Community Coalition of Albany Seniors and Small Businesses No on Measure R", a ballot-measure committee. A local volunteer's post on the 2022 council races says it takes campaign spending from line 11 of the final Form 460, which is how a resident reads a committee's total. No sitting council member's committee name was read.

**Piedmont.** The Ballot Book shows "James Green for Piedmont City Council 2024" and "Friends of Piedmont Schools in Support of Measure P"; Piedmont's committees also appear in NetFile filing logs of the county: "Nancy Beninati for Piedmont City Council 2026" is in Alameda County's log (`results.md` section 2), not in Piedmont's own (PMT, 0 items). A committee for a city race can therefore sit with the county filing officer, so matching a city's officials needs the county's agency as well as the city's. localiviewer.com offers a Piedmont overview built on NetFile's public data API. No sitting member's committee name was read.

**Sausalito.** NetFile's Sausalito portal has an entity list headed "Candidates & Officeholders" with "Woodside, Steven" in it and a transaction page whose rows name "Steven Woodside for Sausalito Council" (November and December 2024: Schedule A, E and F rows, one Schedule A row of -$200.00) (excerpts). The mayor endorses Measure X, a zoning measure, according to the county's measure page, while the three Measure X committees the city lists ("Sausalitans for a Thriving Waterfront", "No on Measure X, sponsored by Save Our Sausalito", "Sausalito Working Waterfront Coalition") are not his committees: an official's tie to a measure committee is an endorsement, not a filing field.

## How a committee ties to an official

- **By name, in every source.** The committee's filer name carries the candidate, office and year ("Re-Elect Noel Gallo for Oakland City Council 2024"); a supporting, opposing or measure committee is named in its own words. No source read carries an official id or term.
- **By a candidate entity, in NetFile.** Portals list "Candidates/Officeholders" as entities (Sausalito) and keep a per-candidate page of filings (Hayward). NetFile's Connect2 service has an entity record with candidate first name, last name, office and office description (from its published service description); whether the public read endpoints return those fields is not known: no row was read, and `results.md` section 7b lists the fields of any rows the transaction routes return.
- **By the office on the filing's cover.** Oakland's dataset carries the cover-page office; it identifies the seat, not the person.
- **By the county or the city.** A city race's committee can file with the county (Piedmont example), and one committee can serve several candidates (Oakland example).
- **Kinds of committee seen for officials:** campaign (one per election), officeholder, supporting or opposing independent committees (some shared between candidates), and ballot-measure committees (tied by endorsement only). Money for another office sits in state filings.

## Completeness of the filings

- **Local sources hold e-filed filings only.** Santa Clara County's portal says paper-filing transactions are not included; Alameda County's Elections Commission discussed "manual" reports in 2025. A committee that files on paper has a PDF and no rows.
- **How far back depends on the system.** Oakland's open data starts in 2011 (earliest transaction in the dataset: 7 October 2010). San Francisco's starts in 1998. Richmond began NetFile in January 2018, Newark in February 2021, Union City in October 2025. The first year of each profiled NetFile agency's transactions was requested from Connect2 and not returned (HTTP 400, `results.md` section 7b).
- **Data-entry defects are visible.** Open Disclosure flags a 2026 Oakland candidate's page where employers and occupations were switched; totals are right and the employer grouping is not.
- **A "raised" figure depends on the date, the committees and public matching** (Berkeley example), and incumbents' totals are spread across campaign and officeholder accounts.

## Pages the profiles rest on

Rosters: `oaklandca.gov/Government/City-Council-Leadership`; `albanyca.gov/Government/City-Council`; `sausalito.gov/city-government/city-council`; `hayward-ca.gov/your-government/city-council`; `redwoodcity.org/city-hall/city-council/members` and `smcgov.org/lafco/redwood-city-city`; `berkeleyca.gov/city-council-regular-meeting-eagenda-december-1-2026` and the 20 January 2026 council packet; `vote.santaclaracounty.gov/city-san-jose` and `en.wikipedia.org/wiki/San_Jose_City_Council`; Piedmont City Council minutes of 15 June and 17 August 2026 on `piedmont.ca.gov`.

Committees and filings: `public.netfile.com/pub2/AllFilingsByCandidate.aspx?id=171876130&candidate=Mark+Salinas` (Hayward); `netfile.com/public/sau/campaign/search-entities` and `.../transactions` (Sausalito); `netfile.com/public/RWC/campaign/transactions` (Redwood City); `berkeleyca.gov/your-government/elections/campaign-finance` and the 2024 public-financing tracking PDFs; `redwoodcity.org/departments/city-clerk/voter-and-election-information/2024-municipal-election-information/candidates`; The Ballot Book committee pages for Albany (`theballotbook.com/jurisdictions/539/...`) and Piedmont (`.../853/...`); `localiviewer.com/agency/pmt/transactions/overview`; `sausalito.gov/departments/administration/city_clerk/local_elections/measure_x_(2026).php`; the Marin County Measure X page.

News and local reporting (seen as search-result excerpts unless marked): Local News Matters, 13 October 2026 (Hayward mayor); East Bay Insiders (Substack) campaign-finance capsules; Redwood City Pulse, 1 November 2024 and 29 October 2026; Oaklandside, 29 October 2026; mb4albany.org post on the 2022 Albany campaigns; San Francisco Chronicle and Silicon Valley Voice (San Jose).
