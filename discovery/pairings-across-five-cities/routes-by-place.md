# Routes by place: what worked for speech, money and priorities, and where a pairing broke

**Kind of hop: a survey.** One section per place, then what each kind of place needs. "Worked" means the author read a page or an excerpt that gave the thing; "run fills" means `build_pairings.py` reads it live into `results.md`; "not found" says where it was looked for. The five places were picked to span the region and to favour Oakland and NetFile places, whose gift rows the earlier campaign finance survey found a program can read: Oakland, Hayward and Albany (Alameda County), Redwood City (San Mateo County) and Marin County. The list is the author's proposal; the maintainer has not confirmed it (see `open-questions.md`).

## Oakland (large city, open data plus NetFile)

- **Speech: worked.** Machine transcripts of the council's and committees' own recordings on `public-meetings.burke.services/oakland/` (a third party), one page per meeting: agenda, a link to the Granicus recording, an item index with an `HH:MM:SS` start for each agenda item (for example "00:12:56" for item 4 of the 12 June 2026 budget meeting), then the transcript in turns without times or names. The page warns of misheard words and misattributed speakers. Names come from cues: the chair's "Thank you, Council Member Unger", the clerk's roll call, a speaker's own "On behalf of the budget team, which is myself, council president Jenkins, council member Brown and council member Unger". A second, verbatim sample of a named speaker: in the 2 June 2026 transcript the cue "Council member Unger." is followed by "So you know, it's no secret that I've been working on putting together a strong council manager ballot measure ..." and later "90% of the email that I get, is to perform constituent services, fix that pothole, get me a stop sign, make that dog stop barking", and the chair then says "Thank you, Council Member Unger" (this passage concerns charter reform, which no donor read here has a stated priority on, so it is not paired). The city also says all legislative meetings are closed captioned; no caption file was seen. OpenPublica and Redtape also list Oakland meetings.
- **Money: run fills.** The Schedule A dataset on the open-data portal answers a plain GET query (`3xq4-ermg`, 73,043 rows, transaction dates to 30 June 2026 in the earlier survey), and a late-contribution dataset (`qact-u8hq`) carries Form 497 rows, which can repeat Schedule A rows. Open Disclosure Oakland shows totals per candidate (Zac Unger's 2024 campaign page: contributions $193,447) and per committee, but its contributor tables are drawn by script and could not be read as text. The Ballot Book's Oakland receipts page masks amounts. Committee names carry the official's name, the donor's sponsor and the kind ("Oakland Citizens for Public Safety, Supporting Zac Unger for City Council 2024, Sponsored by International Association of Firefighters Local 55", committee 1465871), which ties outside spending to an official by name.
- **Priority: worked, from news.** The union's president is quoted by Local News Matters and Yahoo News; Oaklandside reports its giving ($265,000 to the Measure E campaign, May 2026). No page of Local 55's own was read.
- **Money read.** Local 55 ("IAFF, Local 55 Political Action Committee") gave $1,700 to Ramachandran's 2022 campaign committee, $1,000 to her officeholder committee and $1,800 to her 2026 campaign committee (`results.md` section 2); each committee's total is its own. The dataset's id column on these rows is the receiving committee's filer id, not a filing id. A fourth row, $500 from "International Assoc of Firefighters" to the 2026 committee, is listed apart and not counted: only the source row's own fields can say whether Local 55 or the international body gave.
- **Where the pairing broke.** It did not: words, credited speaker (a self-reference and the agenda, medium doubt), priority (news) and money are all in hand.

## Redwood City (mid-size city, NetFile)

- **Speech: worked in part.** OpenPublica publishes a "Transcript - Verbatim" per meeting: one timed, click-to-jump line per utterance with no speaker labels (members are named by the roll call and by the chair's call-ons, for example "Councilmember Howard, could you lead us on the pledge?"), plus an AI summary that attributes positions to members, for example the 7 July 2026 rent control meeting (4 h 17 min) and the 11 May 2026 housing night. The meeting page shows only the summary and the first lines as text (the 7 July page's text stops at 13:27); the full verbatim text is the transcript file named in the `transcript_url` field of the meeting's record in OpenPublica's free API (`api.openpublica.com/v1/meetings/<id>`, the id being the last part of the page address). The author read the summaries and CAA's and the Redwood City Pulse's reports of the council; `build_pairings.py` reads the transcript file and checks news-reported words against it, and no result of that search is recorded yet (unverified). Redtape lists Redwood City recordings.
- **Money: run fills.** NetFile's public portal (agency RWC) lists transactions, including late contributions of type F497P1 ("Protect Affordable Housing in Redwood City, a project of California Apartment Association", October 2026); the transaction search answers per agency.
- **Priority: worked.** CAA's own pages state its position on Measure E in its own words and say it led the campaign against it.
- **Where the pairing broke.** The large money in the filings (CAA $190,000, the National Association of Realtors $320,000 in the earlier survey) went to the ballot-measure committee opposing Measure E, which carries no official's name; a councilmember's own committee is small ($4,500 in rows read for Howard). CAA's political action committee gave Howard's 2026 committee $500 (gift 2026-10-05, NetFile transaction 217683633; the row carries no report date); that committee's total in the rows read is $4,500 in 11 rows.

## Marin County (county, NetFile, official captions)

- **Speech: worked.** The strongest route of the five: the county publishes caption transcripts of every Board meeting on Granicus (`TranscriptViewer.php`), mixed case in 2023 to 2025 and capitals in 2026, with `>>` turns, roll calls, motions and seconds that name members, and occasional speaker labels. No times; a quote is placed by the meeting, its date and the surrounding roll call or motion. The 19 May 2026 text shows an action "to place the measure on the ballot" with "motion by Supervisor Rodoni, second by Supervisor Colbert".
- **Money: run fills.** County of Marin NetFile agency CMAR; county ordinance 3805 requires local committees to file through the county.
- **Priority: worked.** The campaign's FAQ page ([ourkidsmarin.org/faqs](https://ourkidsmarin.org/faqs/), read as a search excerpt) describes Measure P as a voter-led measure to expand access to affordable, high-quality child care and early childhood education; its about-us address answers HTTP 404. KALW (13 October 2026) reports that the Marin Community Foundation and the PAC funded Measure P with nearly $1.5 million.
- **Where the pairing broke.** At money: the NetFile rows of the supervisors' committees hold no gift from the PAC (`results.md`), and the PAC itself is a measure committee that receives gifts. No supervisor's remark was picked either; the run lists leads.

## Hayward (mid-size city, NetFile)

- **Speech: not found as text.** Looked for: the city's meeting pages (agenda and "City Council Meeting: Jun. 16, 2026" event pages), burke.services, OpenPublica, Redtape, CivicSearch and a search for Measure CC remarks. Only video and archive.org copies turned up. The untried routes are a YouTube caption pull and a recognition run on the recording.
- **Money: run fills.** NetFile agency HWD; the per-candidate pages list filings by committee.
- **Priority: worked.** SEIU 1021's endorsement page, in its own words (class A in the earlier survey).
- **Money read.** Service Employees International Union Local 1021 Candidate PAC gave George Syrop's 2026 committee $1,500 (late-contribution row 217853907, gift 2026-10-29). Matching on "SEIU" alone also picks up SEIU United Healthcare Workers West ($500, a different union); the donor match is Local 1021's name only.
- **Where the pairing broke.** At speech.

## Albany (small city, NetFile)

- **Speech: not found as text for 2026.** Albany posts agendas and recordings (copies on archive.org); Redtape lists four Albany meetings, three with transcripts, none a 2026 council meeting.
- **Money: run fills.** NetFile agency ALB; Albany's joint committees ("Albany Forward, Lopez and Tiedemann for Council 2026") carry two names, so one committee ties to two officials. The ballot-measure committees "Yes on 2024 Measure V" and "Yes on 2024 Measure R, Controlled by Tiedemann & Jordan" tie to Councilmember Preston Jordan by control.
- **Priority: worked.** SEIU 1021's page, as in Hayward.
- **Money read.** The Local 1021 Candidate PAC gave "Albany Forward, Lopez and Tiedemann for Council 2026" $1,600 (gift 2026-10-06, NetFile transaction 217723119; that committee's total in the rows read is $15,425 in 28 rows). Committees without Lopez's name, such as the 2024 Tiedemann and Jordan committees and their Measure R and V committees, are not hers and are not counted.
- **Where the pairing broke.** At speech.

## Considered and not chosen

- **Berkeley.** Transcripts exist (burke.services, one page per council meeting, for example 12 May and 7 July 2026), but candidates in Berkeley's public financing program take contributions capped at $60 from individuals, matched six to one by the city (Berkeleyside; Wikipedia on Adena Ishii), so a large donor's gift does not appear in a candidate's committee; the large money sits with measure committees (American Heart Association, $360,849 in the earlier survey). A pairing breaks at money.
- **San Leandro.** burke.services carries its council meetings (for example 8 June 2026); its filing source was not looked up.
- **San Jose** is outside this hop's scope; **Mountain View and the other places** with third-party advocacy-group transcripts were not used.

## What each kind of place needs

| Kind | Speech | Money | What a pairing needs |
|---|---|---|---|
| Large city on Granicus or Legistar with machine transcripts (Oakland, Berkeley, San Leandro) | a third-party page per meeting with an item index; names from cues | open data (Oakland) or NetFile | a cue-based speaker credit; Berkeley needs measure committees, not candidates' |
| County with official captions (Marin) | the county's own text with roll calls and motions | NetFile | the county's captions are the best-supported words, but no times |
| Mid-size city with OpenPublica or Redtape coverage (Redwood City) | verbatim machine text, timed, no speaker labels, read from the transcript file in OpenPublica's API | NetFile | reading a long transcript for the passage and crediting the speaker from the chair's call-ons |
| Small or mid-size city with video only (Hayward, Albany) | none as text | NetFile | a recognition or caption step first |
