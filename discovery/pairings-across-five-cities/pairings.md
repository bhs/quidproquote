# Five-city pairings: one instance per place

**Kind of hop: a survey** of what each place's meeting record, filing source and donor pages give. This file holds the five instances, one per place, each built from that place's own sources. A pairing is a reading of two public facts side by side; **nothing here says the money caused the words**, and each instance carries the points a reader needs to judge that: the exact words, who said them, where and when, the donor's priority in its own words or a news report, and the amount by receiving committee.

How to read the status line of each instance: **verified** means the author read the text on the page named; **from news** means a credible news report gives it and the transcript was not read for it; **run fills** means `build_pairings.py` (the results command) reads it from the live source into `results.md` and `cards.md`, and the author had no way to read it. The run also checks every quote in this file word for word against the live transcript and says so in `results.md` section 2. Amounts are never summed across committees; a late-contribution row that repeats a Schedule A row is counted once.

| # | Place | Official | Donor | Words | Credit | Priority | Money |
|---|---|---|---|---|---|---|---|
| 1 | Oakland | Janani Ramachandran, Councilmember D4 | IAFF Local 55 (Oakland firefighters) | verified, machine transcript | medium | from news (the president's own words) | run fills |
| 2 | Redwood City | Diane Howard, Councilmember D6 | California Apartment Association | from news; run checks the 7 July transcript | low (cue lines) | verified, the donor's own page | run fills |
| 3 | Marin County | the five supervisors | Our Kids Our Future PAC | route verified, no quote yet | medium | run reads the donor's page | run fills |
| 4 | Hayward | George Syrop, Councilmember D1 | SEIU Local 1021 | no text route found | none | verified, the donor's own page | run fills |
| 5 | Albany | Robin D. Lopez, Councilmember | SEIU Local 1021 | no text route found | none | verified, the donor's own page | run fills |

## Instance 1: Oakland, Janani Ramachandran and IAFF Local 55

**Jurisdiction.** City of Oakland (Alameda County). Council of eight district and at-large seats and a mayor; the budget meeting below is a special meeting of the council.

**Words.** Special concurrent meeting of the Oakland Redevelopment Successor Agency and the City Council (budget meeting), **12 June 2026**, 12:00 PM, agenda item 4, "FY 2026-27 Proposed Midcycle Budget". The page's item index starts the item at 00:12:56; the passage is in the opening remarks on the council's budget-team amendments. Route: a machine transcript of the city's own recording, made by a third party ([burke.services](https://public-meetings.burke.services/oakland/2026-06-12-special-concurrent-meeting-of-the-oakland-redevelopment-successor-agency-city-council-budget-meeting.html), which links the Granicus recording). The page warns that the text is machine-generated and may misattribute speakers.

> "we're adding 2.36 million to replace two fire engines and gross disrepair. This is addressing some of the concerns that has been talked about before with all of our fire stations are funded and open"

(Exactly as the transcript has it, including "gross disrepair". Status: verified in a search excerpt of the page; the run re-checks it word for word.)

**Speaker, and how the record supports the credit.** The transcript names no speaker. Just before, the speaker says the budget team is "myself, council president Jenkins, council member Brown and council member Unger"; the agenda lists the team's memo and amendments under "Brown, Ramachandran, Unger and Jenkins", which leaves **Janani Ramachandran, Councilmember, District 4**. ABC7 and Yahoo News of 15 June 2026 report her, as chair of the Finance Committee, presenting the amendments ([ABC7](https://abc7news.com/post/oakland-city-council-approves-mid-cycle-amendments-4-billion-budget-layoffs-measure-failure/19292791/), [Yahoo](https://www.yahoo.com/news/politics/articles/oakland-city-council-approves-mid-002125657.html)). In office on the meeting date: the 2 June 2026 roll call names "Councilmember Janani Ramachandran, District 4" ([page](https://public-meetings.burke.services/oakland/2026-06-02-concurrent-meeting-of-the-oakland-redevelopment-successor-agency-and-the-city-council.html)). **Credit doubt: medium** (a speaker read from a self-reference and the agenda, not from a name in the text).

**Donor's priority.** IAFF Local 55, the Oakland firefighters' union. In its president's words, reported by news:

- "This fire engine is 24 years old... and the national recommendation for frontline service is 10 years" — Seth Olyer, President of Oakland Firefighters Local 55, Yahoo News, [Oakland's Measure E parcel tax trailing in early election results](https://www.yahoo.com/news/politics/articles/oakland-measure-e-parcel-tax-141610958.html), June 2026. Retrieved December 2026.
- "Yes, we want to keep Oakland firehouses open, we want core city services to be maintained, and we believe in Oakland" — Seth Olyer, Local News Matters, [5 March 2026](https://localnewsmatters.org/2026/03/05/oakland-voters-will-decide-june-parcel-tax-measure-to-fund-police-fire-and-city-services/). Retrieved December 2026.
- The same words, in the council's own 3 March 2026 transcript, where Olyer speaks as president of Local 55: "Oakland firehouses open. Your Oakland firefighters believe in Oakland too." ([transcript](https://public-meetings.burke.services/oakland/2026-03-03-concurrent-meeting-of-the-oakland-redevelopment-successor-agency-and-the-city-council.html), search excerpt).

**Money.** Source: Oakland open data, FPPC Form 460 Schedule A (`3xq4-ermg`) and late contributions (`qact-u8hq`), the city's NetFile filings (agency COAK). **Run fills**: gifts from Local 55 to committees whose name carries Ramachandran, one line per receiving committee with its total, row count, gift dates and report dates, each gift counted once (`results.md` section 2, `cards.md`). Cross-checks that are news, not filings: the firefighters union backed three 2024 at-large candidates, among them two current members, each of whom "got a $1,200 check" (Oaklandside, [20 September 2024](https://oaklandside.org/2024/09/20/election-grab-bag-money-lawsuits-and-language/)); it gave $265,000 to the 2026 Measure E campaign (Oaklandside, [21 May 2026](https://oaklandside.org/2026/05/21/measure-e-parcel-tax-coakland-unions-realtors/)), a ballot-measure committee, not a committee of the official. Whether Local 55 gave to Ramachandran's committees is not known to the author; if the run finds no gift, no card is written.

**Reading, not a finding.** What the words and the priority have in common: both are about fire apparatus (literally shared: "fire"; the councilmember says "fire engines", the union president "fire engine"). Where they differ: the councilmember describes a budget amendment of $2.36 million after Measure E's defeat on 2 June 2026; the union president speaks of one engine's age and of keeping firehouses open; the transcript does not say what Local 55 asked of her. Ramachandran also co-introduced the Measure E parcel tax that Local 55 funded (per a May 2026 local ballot measure guide published at cbecal.org, read as a search excerpt), so the topic is one she has taken up for her own reasons on the record. No cause is claimed.

## Instance 2: Redwood City, Diane Howard and the California Apartment Association

**Jurisdiction.** City of Redwood City (San Mateo County), a seven-member council.

**Words.** Redwood City Council, **7 July 2026**, the item that placed the rent control and just-cause eviction initiative on the 3 November 2026 ballot (the council voted 7-0 to call the election). Route: a machine transcript of the city's own recording by a third party ([OpenPublica, "Transcript - Verbatim"](https://www.openpublica.com/meetings/redwoodcity-california-city-council-2026-07-07-6a52087427ff3f6fe67d8a7c), a 4 h 17 min recording; each turn follows a cue line such as "Council Member Howard."). **From news, not yet checked against the transcript**: CAA's report of a council meeting quotes Howard saying "It's already happening in San Francisco and New York" ([caanet.org](https://caanet.org/redwood-city-rent-measure-could-cost-millions-push-landlord-fees-near-756-a-unit/)), and OpenPublica's summary of 7 July says she "could not adopt the ordinance and would vote to place it on the ballot, opposing it personally" and stressed the 79% family-owned rental statistic. The run searches the live transcript for those words and prints the passages after Howard's cue that mention rent control, landlords or housing; until a person reads them, no quote is shown as verified.

**Speaker and credit.** Howard is named by cue line in the transcript and in the 27 July 2026 minutes' roll call ("Council Members Chu, Gee, Howard, Padilla, Sturken, Vice Mayor Eakin and Mayor ...", [Granicus](https://redwoodcity-ca.granicus.com/DocumentViewer.php?file=redwoodcity-ca_6b951459938011d9ac64aa0d95de30bd.pdf&view=1)). Her seat (District 6) comes from the earlier survey's roster. **Credit doubt: low.**

**Donor's priority.** California Apartment Association, in its own words: "Rent control is a proven failed policy that discourages the creation of new rental units, reduces housing availability, and drives up rents on unregulated housing." — Joshua Howard, CAA's executive vice president of local public affairs, [caanet.org](https://caanet.org/caa-urges-redwood-city-clerk-to-reject-rent-control-petitions/) (2026; the page's own date was not read). Retrieved December 2026. CAA led the campaign against Measure E and urged the council to oppose it ([CAA](https://caanet.org/redwood-city-voters-appear-to-reject-rent-control-after-caa-led-campaign/)). The councilmember Joshua Howard and Diane Howard share a surname; nothing read says they are related.

**Money.** Source: NetFile, City of Redwood City (agency RWC). **Run fills**: gifts from CAA committees to committees whose name carries Howard. The earlier survey saw 11 gift rows, $4,500, in a 2026 Howard committee (2026-07-12 to 2026-10-15); who gave is not known to the author.

**Reading, not a finding.** Both are about rent control and housing supply; the literal overlap is to be computed from the verified quote. They differ in standing: CAA is a trade group that campaigned for a defeat of the measure, Howard is a councilmember who, per the transcript summary, voted to place the measure on the ballot and opposed it personally. No cause is claimed.

## Instance 3: Marin County, the supervisors and Our Kids Our Future PAC

**Jurisdiction.** County of Marin, a five-member Board of Supervisors (Sackett, Colbert, Moulton-Peters, Rodoni, Lucan).

**Words.** Route (verified): the county's own caption transcripts on Granicus (`TranscriptViewer.php`), `>>` turn marks, roll calls and motions that name members, no times in the text; the 19 May 2026 text is in capitals and names Supervisors Colbert, Rodoni and Sackett in roll call ([BOS MEETING 260519](https://marin.granicus.com/TranscriptViewer.php?view_id=36&clip_id=13098)). The meeting that adopted Resolution 2026-072, calling the Measure P child-care parcel-tax election ([resolution](https://marin.granicus.com/MetaViewer.php?view_id=33&clip_id=13208&meta_id=1449291)), is clip 13208. **No quote yet**: the run prints passages after each supervisor's cue that mention child care, early childhood, Measure P or the initiative, and where in the text they sit; a person picks one.

**Speaker and credit.** From the chair's cue and the motion and second in the text. **Credit doubt: medium.**

**Donor's priority.** Our Kids Our Future PAC, the committee behind Measure P; its own page states the initiative's aim ([ourkidsmarin.org/about-us](https://ourkidsmarin.org/about-us/)). The sentences on the subject are read from the page by the run; none is quoted here because the author read only a search description of it. SEIU 1021 also endorsed Measure P (its list of 28 September 2026).

**Money.** Source: NetFile, County of Marin (agency CMAR). **Run fills.** Whether the PAC gave to a supervisor's committee is not known to the author; the PAC appeared among the agency's top givers in the earlier survey, most likely to the measure committee.

## Instance 4: Hayward, George Syrop and SEIU Local 1021

**Jurisdiction.** City of Hayward (Alameda County), a seven-member council.

**Words.** **No text route found.** Hayward posts council video and an archive.org copy of each meeting ([January 6, 2026](https://archive.org/details/haywca-Hayward_City_Council_Meeting_January_6_2026)); no caption or transcript file was seen. The untried routes are a caption pull from the city's video host and a speech-recognition run on the recording. Subject to look for: Measure CC, the business-license-tax measure SEIU 1021 endorsed.

**Official.** George Syrop, Councilmember, District 1; a 2026 committee "George Syrop for Hayward City Council 2026" ($32,526 over 81 gift rows in the earlier survey); named on SEIU 1021's endorsement list.

**Donor's priority (verified, the donor's own page).** SEIU 1021: "Each election, SEIU 1021 members endorse candidates who will stand with us as we fight to win strong contracts and protect working standards." and, for Hayward, "Measure CC - Business license tax modernization to raise $13-16 million/year - Vote YES" ([seiu1021.org, posted 28 September 2026](https://www.seiu1021.org/post/election-endorsements-nov-3-2026)). Retrieved December 2026.

**Money.** Source: NetFile, City of Hayward (agency HWD). **Run fills.** The earlier survey listed SEIU 1021 givers of $60,000 and $20,000 among Hayward's largest, to committees not identified.

## Instance 5: Albany, Robin D. Lopez and SEIU Local 1021

**Jurisdiction.** City of Albany (Alameda County), a five-member council.

**Words.** **No text route found for 2026.** Albany posts agendas and recordings of council meetings; copies are on archive.org ([6 July 2026](https://archive.org/details/Albany_City_Council_-_July_6_2026)); Redtape lists four Albany meetings, one a 2024 special council meeting with a transcript.

**Official.** Robin D. Lopez, Councilmember at large; the joint committee "Albany Forward, Lopez and Tiedemann for Council 2026" ($19,075 over 32 gift rows in the earlier survey, 2026-07-16 to 2026-10-16); named on SEIU 1021's endorsement list for the 2026 at-large race.

**Donor's priority (verified, the donor's own page).** The SEIU 1021 sentence quoted under instance 4, same page.

**Money.** Source: NetFile, City of Albany (agency ALB). **Run fills.** The earlier survey listed SEIU 1021 Issues PAC rows of $19,600 and SEIU 1021 rows of $9,800 among Albany's largest givers; which committees received them is not known to the author.
