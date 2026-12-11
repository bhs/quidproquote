# Where pairings broke, and funded pairs with no fitting remark

**Kind of hop: a survey.** How many of the sources' legs a pairing could be completed from, and where it could not. Read as a sign of how much a site would have to show at each link. Dates are 2026 unless stated.

## Link by link, for the five pairings that completed

| Link | Result across the five |
|---|---|
| Words from the city's own transcript | 5 of 5 found as exact consecutive turns in the caption PDF, checked by `build.py`. A person chose them: the script lists leads, it does not decide what counts as a remark on a donor's subject |
| Place of the words | 5 of 5 by date, regular-session start from the minutes, agenda item and PDF page. None by a clock time in the transcript, which has none |
| Speaker credit | 4 low doubt, 1 medium (Kamei, 24 March: the cue is a thank-you). Captions name nobody; every credit rests on the chair's cue and the minutes |
| Donor's own words on the subject | 2 of 5 are an organisation's own text on its own site, press release or bargaining list (IFPTE Local 21; Build Jobs PAC, whose page is undated and general); 2 rest on an op-ed by the donor's own leaders dated 5 December, after the remarks (Building Trades Council, which also has an undated home page, and IAFF Local 230); 1 is the donor's spokesperson quoted by a newspaper (SJPOA) |
| Money | 5 of 5 from the city's own export. The donor is tied to a committee id for 3 (IFPTE, Trades Council, SJPOA) and to a committee id plus a name on the donor's page for Build Jobs PAC; the IAFF Local 230 gift is tied by name only |
| Timing of gift against words | 1 of the 5 has every gift before the remarks (Trades Council); 1 has one gift before and one after (IFPTE); 3 have the gift after the remarks (SJPOA 17 days, Doan 36 days, Build Jobs PAC 51 days) |

Points where a pairing weakened or nearly broke:

- **Donor's words dated after the remarks** (Trades Council 18 days, IAFF Local 230 about nine months, IFPTE proposal seven weeks): the cards say so in their "where they differ" line.
- **Same subject, different aspect.** IAFF Local 230's op-ed is about data-center standards and mentions fire cuts in a clause; Doan's remarks are about the emergency medical response programme.
- **The official's words do not endorse the donor's side** (Cohen on police housing: "I don't think this, this particular recommendation will do all that much to help our police department"). The pairing is kept because the same item and subject are in both; the card says it is not an endorsement.
- **Name-only tie** (IAFF Local 230) and an id-plus-name tie where the page prints no id (Build Jobs PAC).
- **A state-office committee** (Cohen's is for State Senate District 10 and files on San José's system).
- **The Kamei pairing's donor page** names no San José measure, and a business giver to the same committee ($500 from The Schoennauer Company, 2025-12-17) shares a surname with the only public commenter the minutes record on that item (Erik Schoennauer); the card notes it without pairing it, as no stated priority of that business was found.

## Funded pairs where no fitting remark and own-words priority were found together

Money found for each; nothing below is a card. Amounts are Schedule A rows to that official's own committee from `data/gifts.csv`.

| Official | Donor and gift | Remark looked for | What was missing |
|---|---|---|---|
| Tordillos (D3) | Plumbers, Steamfitters & Refrigeration Fitters Local 393 Small Contributor Committee $800 (2026-03-31); Silicon Valley MEPS PAC $800 (2026-06-02); Operating Engineers Local 3 District 90 PAC $500 (2026-03-31) | 21 April, item 3.4 (data centers), page 83 of the transcript, cue "Let's go to Council Member Tordillos.": "…generate some good paying union construction and maintenance jobs. As some of the members of the trades who came out to spoke, attested to." | No priority of these three donors in their own words on data centers or construction jobs: the Local 393 site says it supports "quality work and quality of life", the Operating Engineers' site was searched without a match, and no page for the MEPS PAC was found. The Trades Council's op-ed names its members, not the individual locals |
| Tordillos | UFCW Local 5 PAC $700 (2026-06-02); Equality California PAC $500 (2026-06-02) | LGBTQ and HIV remarks (none found after a call-on for Tordillos); grocery workers (none) | No remark |
| Kamei (D1) | California Apartment Association PAC $800 (2026-04-16); California Real Estate PAC $800 (2026-02-23); SEIU Local 1021 $700 (2026-05-22); UFCW Local 5 PAC $700 (2026-05-07); San Jose Water Company $500 (2026-02-05) | Rent, tenants, landlords, water rates: 19 May "what you've kind of come up with for the renters" and a 21 April farmworker-day resolution were the nearest | The renters remark names no rule or ordinance the Apartment Association's San José pages found (dated 2021 to 2023, on a rent-registry expansion, rent increases and a tenant purchase act) address; the resolution is ceremonial. No water-rate remark |
| Ortiz (D5) | SEIU Local 1021 Candidate PAC $1,400 in two rows (2026-05-21, 2026-10-07) to his own committee, and $50,000 (2026-10-07) to the committee supporting him, kept apart | His 7 April remarks on frontline workers | SEIU 1021's own text on that item was not read |
| Cohen (D4) | IBEW 332 Education Fund $2,500 (2026-04-20); Laborers Local Union No. 270 PAC $2,500 (2026-06-09) | 17 November, item 8.1 (data-center standards): "it wasn't good enough that we had to actually put in writing a set of robust standards" | IBEW 332's own post (23 October, jobs "building … data centers") speaks of jobs; the remark has none of that content. Laborers 270's own words were not found |
| Doan (D7) | California Apartment Association PAC $1,600 in two rows; Plumbers Local 393 $1,300 in two rows; Carpenters power PAC $800; Operating Engineers 3 District 90 PAC $500 | 8 December: "set the strongest labor standards in the country" (data-center standards; credit by the call-on only, not checked against the minutes) | No own-words priority from these donors on the subject |
| Mayor Mahan; Campos, Mulcahy, Candelas, Foley, Casey | none in the city's export | none | No committee in the export; money before 2025 is not in it |

Funded gifts from individuals and small businesses (the bulk of every committee's rows) were not paired: none has a stated priority to cite.

## What this says about what a site would have to show

- A card can be complete only where a person has read a donor's page: of the 22 official-and-donor combinations looked at (the five on the cards and the 17 listed above), 5 completed. The limiting links were the donor's own words (most unions' sites say little about a given item) and a remark on the same subject.
- The money leg was not the limit once the city's export was found; before it, San José's filings were unreadable by script.
- Wherever a fitting remark and an own-words priority exist, a site would also have to say when they were published, because the donor's text can postdate the remarks.
