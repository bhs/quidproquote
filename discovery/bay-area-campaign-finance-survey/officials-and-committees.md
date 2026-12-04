# Sitting officials, filing completeness and how committees tie to an official

**Kind of hop: a survey.** This file answers charter question 2. San Francisco was profiled in full by an earlier survey (`../campaign-finance-survey/findings.md`); this survey adds what the other jurisdictions' sources allow. Oakland's open data is the only non-SF source found that lets the filings themselves be queried without a browser, so Oakland is the one other jurisdiction whose officials `survey.py` matches to committees (section 4 of `results.md`, written when the script runs).

## What was and was not profiled

| Jurisdiction | Officials profiled | Basis |
|---|---|---|
| San Francisco | Mayor and 11 supervisors | `../campaign-finance-survey/` (live DataSF queries) |
| Oakland | Mayor Barbara Lee; Councilmember At Large Rowena Brown; Councilmembers Zac Unger (D1), Charlene Wang (D2), Carroll Fife (D3), Janani Ramachandran (D4), Noel Gallo (D5), Kevin Jenkins (D6, Council President) and Ken Houston (D7) | Roster read from the City of Oakland's "City Council & Leadership" page (`oaklandca.gov/Government/City-Council-Leadership`, fetched), which says the council has seven district seats and one at-large seat. The page links the Public Ethics Commission's "Explore Campaign Finance Disclosures". The roster is what `survey.py` matches against the open-data Schedule A (`results.md` section 4); no match result is recorded in these files. |
| Every other county and city | None | No roster was collected; no official's filings were opened outside San Francisco |

The one-line summary for the other jurisdictions is therefore a statement about their sources (`jurisdiction-sources.md`), not about their officials' filings. Oakland is the only non-SF jurisdiction whose filings can be queried without a browser, so it is the one the script matches by committee name; a roster for each NetFile city would come from that city's own council page and the match from NetFile's per-candidate filing list (a Hayward example, `public.netfile.com/pub2/AllFilingsByCandidate.aspx`, was seen only as a search excerpt).

## How a committee ties to an official outside San Francisco

None of the sources read carries an official id, office or term field for the committee.

- **NetFile ties by the filer's name.** A filing in NetFile's public portal is listed under a filer whose name carries the candidate, office and year, for example a Hayward candidate's committee titled "... For Hayward City Council 2020" (excerpt of a portal page listing Form 460 filings by candidate). A committee that is not the candidate's own (a supporting or opposing committee, a measure committee) is named in its own words. NetFile's transaction schema has a `candidate` field; which row types fill it was not examined.
- **Oakland's Open Disclosure site adds candidate and committee pages.** It builds one page per candidate per election (for example a 2026-11-03 candidate page) and one per committee, keyed by the committee's state-style id (for example `/committee/1410279/`). Committees formed against a candidate are named so ("Oaklanders for Responsible Leadership, Opposing Desley Brooks for Oakland City Council 2018"), as are ballot-measure committees carrying an official's name ("Oaklanders Defending Democracy, Oppose the Recall of Mayor Thao"). The site's pages say the data are "based on the employer and occupation that individual contributors report", with different spellings of the same employer grouped.
- **One committee can serve several candidates.** A 2024 Oakland independent-expenditure committee was titled for two council candidates and against a third ("Committee to Elect Ken Houston & Len Raphael and oppose Zac Unger"; $178,801 reported, per a Citeline Substack analysis (unverified)). Any rule that assigns a committee's money to one official breaks here.
- **An official has several accounts.** Oaklandside (August 2025) describes councilmembers' officeholder funds as separate from their campaign accounts, and reports that Houston had not yet raised money for his officeholder account. Money "to" an official is split across a campaign committee, an officeholder committee and any outside committee that names them, as in San Francisco.
- **Money for another office is elsewhere.** The San Jose mayor's governor bid is funded through independent committees reported to the state: a San Francisco Chronicle tracker excerpt says the mayor "has attracted the most outside spending of any candidate", with Michael Moritz the largest contributor ($2 million) (unverified, excerpt). That money is on state filings, outside every local source in this survey.

## Completeness of the filings

- **Local sources hold e-filed filings only.** Santa Clara County's portal states that transactions from paper filings are not included; Alameda County's Elections Commission discussed "manual" campaign finance reports in 2025. A committee that files on paper has a PDF and no transaction rows.
- **How far back depends on the system.** Oakland's open data starts in 2011 ("from 2011 to the present", dataset description). San Francisco's DataSF starts in 1998 (earlier survey). Richmond began NetFile in January 2018; Newark lists its pre-NetFile filings separately (before 1 February 2021); Union City moves to NetFile from 1 October 2025. Before these dates, filings are separate files or other systems.
- **Data-entry defects are visible.** Open Disclosure flags a 2026 Oakland candidate's page with the note that the candidate filed contributions with employers and occupations switched; totals are right and the grouping of donors by employer is not.
- **Current activity is concentrated in incumbents.** Oaklandside (29 October 2026) headlines that incumbents dominate fundraising and reports, for Mayor Lee, more than $296,000 spent, $168,299 left and over $68,000 of campaign debt (excerpt) (unverified). A single "raised" figure beside an official depends on which date and which committees are used.
- **Reconciliation was done only for San Francisco** (itemized plus unitemized Schedule A equals the Form 460 summary total, exactly, for 54 matched committees). Whether Oakland's Schedule A reconciles to its Summary Totals dataset (`rsxe-vvuw`) was not computed.

## What it means for the next steps

- A supporting money line beside an official needs the committee, its kind (own, officeholder, measure, outside) and its period, in every jurisdiction. The kinds exist in all sources read, but only as names.
- Jurisdictions on SouthTech or on city-posted PDFs give no rows to sum, so any amount there would be read from a PDF by a person.
- Where an official's committee has ended or a new one was opened under a new name, the roster-and-name matching has to be repeated; this was the main gap found in San Francisco and nothing in the other sources removes it.
