# Open questions: First Bay Area pairings (San José)

## Looked for and not found

- **A clock time for any remark.** The captions carry none and the Legistar items carry no video index; where the Granicus player can start at an agenda item was not tried. Looked in: 49 caption PDFs, the Legistar events API, the minutes of four meetings.
- **San José money before 2025.** The efile export's 2018 to 2024 files are empty; SouthTech's PDFs returned no rows to scripted searches. So the five officials' earlier gifts are not in the findings.
- **Committees for Mayor Mahan and councilmembers Campos, Mulcahy, Candelas, Foley and Casey** in the export; none has one.
- **Donor priorities in the donor's own words** for the funded pairs listed in `breaks-and-gaps.md` (Plumbers Local 393, Silicon Valley MEPS PAC, Operating Engineers Local 3, SEIU Local 1021 on the 7 April item, Laborers Local 270, the Apartment Association on a 2026 San José measure, San Jose Water Company, Equality California PAC, UFCW Local 5).
- **Terms or robots statements** for `efile.sanjoseca.gov`'s public API and the Granicus and Legistar hosts. None was read; the API is the page's own, undocumented public interface.

## What would be asked, and of whom

- Of the maintainer: does a donor's own text dated after the official's remarks count as the donor's priority for a pairing (three cards rest on texts of 7 weeks to 9 months later)? Does a state-office committee that carries the official's name (Cohen's) count as "tied to" the official? Does a name-only tie (IAFF Local 230) count?
- Of a reporter or the city clerk: whether the SJPOA gift (receipt 2026-04-24) and the late report (2026-04-20) are one gift; and whether the Council's video player can start at an agenda item.
- Of the people who run the city's filing system: whether the export will keep its link pattern and whether 2018 to 2024 filings will be loaded.

## Claims that could not be verified

- The SJPOA statement was read in the full text of the San José Spotlight article, where it is attributed to the association's spokesperson Tom Saggau. The IFPTE Local 21 "Contracting Out" proposal is known only by its title and dates, as listed on the city's CAMP bargaining page (text returned by search, so the title is (unverified) against the page itself; the proposal document was not read, so what it asks is not known); the press release was read as page text. The June 2026 San José Spotlight budget article about Fire Fighters Local 230 and a Digital Democracy listing tying Build Jobs PAC to the Building Industry Association of the Bay Area were read as search extracts (unverified).
- That the captions' "Councilor Duong" and "Council Member Dewan" on 7 April are Doan (my reading, supported by the minutes' motion by Doan that failed for lack of a seconder).
- That "IFP, T and MF" is IFPTE and MEF (my reading), and that MEF is AFSCME Local 101's unit (from a related-news line on IFPTE Local 21's press release page, read as page text).
- That the $1,000 late report and the $1,000 Schedule A row from the SJPOA PAC are one gift (my reading).
- That Transparent Cities' totals differ from the city rows' by unitemised receipts (my reading).
- The District assignments (Kamei D1, Cohen D4, Ortiz D5, Doan D7) are taken from `../bay-area-meeting-records-survey/officials.md`, which cites the Santa Clara County Registrar's page; the registrar's page was not re-read (unverified). The minutes confirm presence and, for Kamei's item, District 1.
- That the minutes PDFs linked from each meeting page are the adopted minutes: Legistar shows the minutes status "Draft" for these meetings.

## Ideas for the next hop, not decisions

- Keep the fetch for the city's export (a few seconds) and run the remark search across all 49 transcripts for every committee in `data/committees.csv`, then have a person read the donor pages for the combinations with both a gift and a remark.
- Use the Legistar minutes to credit speakers: movers, seconders and memo authors name members for each item.
