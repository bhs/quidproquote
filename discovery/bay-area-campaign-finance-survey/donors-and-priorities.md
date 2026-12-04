# Recognising the same donor, and which large donors state a priority in their own words

**Kind of hop: a survey.** This file answers charter questions 3 and 4 for the jurisdictions outside San Francisco. San Francisco's answers are in `../campaign-finance-survey/findings.md` section 5 and `../donor-priorities-survey/findings.md`; the rubric below is that survey's. Readings are for later Steps to weigh, not decisions.

## 3. Recognising the same donor across filings and jurisdictions

**There is no donor identifier shared across jurisdictions, and none inside a jurisdiction except for committees.**

- **What a NetFile transaction carries about the giver** (from NetFile's Connect2 transaction schema): a name, the donor's own FPPC id (meaningful only when the giver is a committee), occupation, employer and two address lines. Individuals and businesses have no id.
- **Committee donors carry a state-style id**, the same number in every jurisdiction that records it. In San Francisco 1,034 of 1,156 state-style ids resolved to California's own committee records (earlier survey). Open Disclosure keys Oakland committee pages by such an id (for example `/committee/1410279/`).
- **Everyone else is matched by name**, with the problems the San Francisco survey measured: one company under up to ten spellings; a company, its political committee and a committee "sponsored by" it as three different filers. Oakland's Open Disclosure groups different spellings of an *employer or occupation* and says so on its pages, which helps group individuals by workplace but is not an identity for the giver.
- **Money passes through committees.** Oaklandside reported in 2024 that one donor's committee ("Foundational") transferred $185,000 to another committee formed to back two council candidates (unverified, excerpt). The giver that appears in the second committee's filing is the first committee, so the original donor has to be followed back by hand.
- **Same people do appear in several jurisdictions, found by name only:**
  - John Pritzker: listed among the Measures D, E and F donors in San Francisco (`../donor-priorities-survey/findings.md`) and described by the San Francisco Chronicle as one of the largest contributors to the 2024 recall of Oakland's mayor (unverified, excerpt).
  - Michael Moritz: San Francisco measure donor (same file) and the largest contributor, at $2 million, to committees backing the San Jose mayor's governor bid, per a Chronicle tracker excerpt (unverified); the second is state money, not San Jose's.
  - SEIU Local 1021: a San Francisco committee funder (same file) that also publishes endorsements for San Jose City Council on its own site.
- **Whether a donor tracked in San Francisco is recognised elsewhere** is tested by `survey.py` for Oakland: it takes Oakland's 25 largest itemized givers since 2022 and looks for the same name as filed in San Francisco's Schedule A (`results.md`, section 5). The result is an exact-spelling overlap, which undercounts (spelling differences) and can overcount (two people with one name).

Readings: an identity for individuals across cities would have to be a name plus employer plus zip, shown as "same name", never as "same person", as the San Francisco survey concluded; committees can be joined by id; sponsors and transfer chains need a person.

## 4. Which large donors state a priority in their own words at a citable link

Rubric (from the San Francisco donor survey): **A** = the donor's own statement of a priority about a local-government issue, at a stable URL; **B** = own statement not about local government, or an own source seen only through a third party's description; **C** = known only from news or other third-party material; **D** = nothing found (the search was shallow). The Project Memory entry that "credible news reports of large donors' priorities are fine as long as sources are tracked" means class C material is usable if tracked; the classes are kept apart here so a reader can see which is which.

The frame is the donors named in news reports on Oakland and San Jose money in October and December 2026. It is chosen by prominence, not by ranking filings, because ranking by dollars for a jurisdiction other than Oakland needs data these sources do not give (see `jurisdiction-sources.md`). "Seen" is a search-result excerpt; no donor page was opened in this survey, so every class below is provisional.

| Donor | Where it gave | Where its own words would be | What was seen | Class |
|---|---|---|---|---|
| Empower Oakland (advocacy group) | Oakland school board and council races | Its Substack, `empoweroakland.substack.com` | A post titled "What is Empower Oakland's plan for the next year?" saying it will cover the city budget, police commission, charter reform and school board | A (provisional) |
| SEIU Local 1021 | San Francisco committees (earlier survey); endorses San Jose council candidates | `seiu1021.org/post/election-endorsements-nov-3-2026` | A dated endorsement page listing San Jose council candidates | A (provisional) |
| Abundant Oakland (founded by Jesse Pollak) | Oakland races | His announcement on X | Oaklandside quotes the aim "structurally fix the city's biggest challenges"; the Chronicle calls it a think tank focused mostly on housing and effective governance | B (own words seen only through news) |
| Oakland Education Association PAC | Oakland school board races | Its own site | An endorsement list on a third-party voter-guide site and a statement of priorities in a California Teachers Association article | B |
| Foundational (committee funded by a hedge-fund executive) | Oakland 2024 recall and council races | Not found | News coverage only | C |
| Individual givers named in Oakland news: Gagan Biyani, Ryan Graciano, Jesse Pollak | Empower Oakland and Abundant Oakland | Not found beyond the groups above | News coverage only | C |
| California Association of Realtors' independent expenditure committee | Oakland council race ($146,795 per Citeline) | Its own site (not looked up) | Nothing read | D |
| South Bay Labor Council's committee | San Jose council race (more than $143,000 per San José Spotlight) | Its own site (not looked up) | Nothing read | D |
| The 49ers' independent expenditures | San Jose 2026 (largest spender per Silicon Valley Voice) | Not looked up | Nothing read | D |

Readings:

- Outside San Francisco the pattern the earlier survey measured seems to repeat: organisations that campaign (unions, issue groups) publish agendas and endorsement lists; individuals and funds behind committees mostly appear only in news. No share is computed here, because the frame is nine table rows chosen by prominence, not a ranked list per jurisdiction. The earlier survey's quantified figures (organisations about 39% class A, individuals about 6%) are San Francisco's.
- A donor's own words can cover several cities at once (SEIU 1021's endorsement page names San Jose council candidates), which lets one citation serve pairings in more than one jurisdiction. Whether a quote from an official in that city matches is a separate question this survey did not touch.
- Counting donors with a citable priority per jurisdiction needs a ranked donor list per jurisdiction. That exists as data for San Francisco and Oakland only; for the NetFile-only jurisdictions it needs the browser-gated portal's export or a person.

## What would let a measurable result be written for this objective

The pending result concerns timing local reporters as they verify pairings, and the maintainer reports no reporter to ask. The sources give three things a result could be written on without one: (1) the share of each jurisdiction's largest donors that reach class A, countable from the lists above once a ranked donor list exists (Oakland's can come from `survey.py`); (2) the time one person takes to source and verify a handful of pairings from the filing sources in `jurisdiction-sources.md`, which the maintainer or a volunteer can time; (3) the share of cards whose money comes from a source that returns transaction rows (San Francisco, Oakland, NetFile) rather than PDFs. A reporter-timed result needs at least two or three reporters willing to be timed, found through the feedback route the maintainer wants on the cards; this survey did not identify any.
