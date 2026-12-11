# San José's campaign filings: where the rows come from, how much a program can read, and how the gifts were counted

**Kind of hop: a survey** of San José's filing sources, read on 2026-12-11. The filing source named on every card is the City of San José Electronic Filing System (`efile.sanjoseca.gov`), which the city runs for Form 460 and 497 filings.

## What a program could read without a person

| Source | What a script got | Share a program read without a person |
|---|---|---|
| `efile.sanjoseca.gov` public API, `GET /api/v1/public/campaign-bulk-export-url?year=Y&most_recent_only=false` (the page's own scripts call it; no login) | A link to `City_of_San_Jose_CAL_Y_all.xlsx` for each year; one sheet per CAL record type (F460-A Schedule A, F460-C, F460-E, F496-P3, S497 late reports and others) with the giver as filed, amount, receipt date, filing id, amendment number, committee id | All of it, for 2025 and 2026: 26,427 Schedule A rows before amendments are resolved, 24,657 after, in 25 committees. The 2018 to 2024 files are header-only, so earlier years are not in this route |
| SouthTech CampaignDocs eRetrieval (`southtechhosting.com/SanJoseCity/CampaignDocsWebRetrieval/`), the portal the city's older pages link | The search pages load; scripted searches by filer name, candidate name and advanced search (with and without "show transactions") returned "No data to display", including a blank search, over both a plain form post and the page's asynchronous post | None: no PDF and no row came back by script. The page says filings after 1 January 2018 are held and offers an Excel export of advanced-search results, which was not reached |
| Transparent Cities (`transparentcities.org/san-jose/elections/`), an aggregator that says it compiles the city candidates' Form 460 statements | One HTML page: per-candidate totals and latest filing date for 2026 candidates in Districts 1, 3, 5, 7 and 9, and a table of 50 itemised gifts since 2025-11-06 | The page's 50 rows and totals: read in full by script, but only the largest recent rows, not a committee's gifts |

The maintainer's answer to the question whether the money rows may come from an aggregator when the city's PDFs cannot be read by script was "Yes, with both named". No aggregator is the reader of any figure on the cards, because the city's own export was readable; the aggregator was used once, as a cross-read (below), and is named here.

## How the gifts are counted (and why)

1. **Amended filings replace their originals.** Each row carries `orig_e_filing_id` and `Report_Num`. For each committee and original filing only the latest amendment is kept (`sj_lib.latest_filings`). Without this step the five officials' committees would be overcounted: Kamei's filing 21156 (33 rows) was amended by 24674 (39 rows); Tordillos's 24679 and 24850 repeat the same 16 rows; Doan's 24690 and 24692 repeat 129 rows; Cohen's committee has five versions of two filings (originals 24688 and 24899 with their amendments).
2. **The city's own "most recent only" export still double counts when two amendments share a number.** Cohen's committee shows 519 Schedule A rows in `most_recent` against 310 after the rule above, because filings 24891 and 25443, both amendment 001 of original 24688, are both kept. For Kamei, Tordillos, Ortiz and Doan the two routes give the same rows and totals.
3. **A late-contribution report that repeats a Schedule A row is counted once.** The 2026 export holds 22 late-report rows (`data/late-contributions.csv`). One concerns a pairing: the San Jose Police Officers' Association PAC's F497P2 (filing 24646, filed 2026-04-20) reports $1,000 to Cohen's committee dated 2026-04-20, and Cohen's committee's Schedule A (filing 25444, an amendment of 24899, filed 2026-07-07) lists $1,000 from the same PAC received 2026-04-24. They are treated as one gift (my reading: same giver, recipient and amount; the dates differ by four days), so $1,000 is shown, not $2,000.
4. **Totals are per receiving committee and are never summed across committees.** Outside spending is kept apart: Ortiz's own committee is not combined with "South Bay Working Families Supporting Ortiz for City Council 2026" (committee 1487316, $205,000 over four rows, including $50,000 from SEIU Local 1021's candidate PAC reported by late report on 2026-10-07).
5. **Filing date is the report date of the filing that carries the row** (`Rpt_Date`); the gift's own date is the receipt date. Both are on each card. A filing covers a period (`From_Date` to `Thru_Date`), kept in `data/gifts.csv`.

## The five officials' committees in the export (Schedule A only, 2025 and 2026 filings)

| Official | Receiving committee (filer id) | Kind | Rows | Total | Filings |
|---|---|---|---|---|---|
| Peter Ortiz, D5 | Peter Ortiz for San Jose City Council District 5 2026 (1480385) | own | 819 | $272,701.32 | 8 |
| Bien Doan, D7 | Bien Doan for San José City Council D7 2026 (1484291) | own | 342 | $200,443.40 | 7 |
| David Cohen, D4 | David Cohen for California Senate District 10 2026 (1487288) | own, for State Senate; on San José's system | 310 | $170,693.00 | 3 |
| Anthony Tordillos, D3 | Anthony Tordillos for San Jose City Council District 3 2026 (1484878) | own | 93 | $42,874.00 | 3 |
| Rosemary Kamei, D1 | Rosemary Kamei for San Jose City Council District 1 2026 (1484661) | own | 53 | $24,498.00 | 4 |

All 25 committees with their rows, totals and receipt ranges are in `data/committees.csv`. The Mayor (Matt Mahan) and the other incumbents (Campos D2, Mulcahy D6, Candelas D8, Foley D9, Casey D10) have no committee in the export, so none of them can be paired from it. The export has 2025 and 2026 only, so gifts to these committees before 2025 are not in it.

## Cross-read against the aggregator

Transparent Cities' table lists "Build Jobs PAC … Committee ID # 761102 … Rosemary Kamei … $800 … 05/14/2026", the same gift as the city's row (Tran id 9400270c15fb49eda650, filing 24860). The aggregator's totals ($24,697 raised by Kamei, $43,029 by Tordillos) are within $200 of the city rows' totals for the 2025 and 2026 filings ($24,498 and $42,874), consistent with unitemised receipts the aggregator counts and Schedule A rows do not (my reading).

## Files

`data/gifts.csv` (every counted Schedule A row of the five committees), `data/committees.csv`, `data/late-contributions.csv`, `data/export-info.json` (export links and retrieval date); `fetch.py` rebuilds them from the city's export.
