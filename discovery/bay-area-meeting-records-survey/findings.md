# Bay Area meeting records survey: findings

**Kind of hop: a survey** of public meeting records outside the project (video, captions, transcripts, rosters and the rules around fetching them) for Bay Area cities and counties. It records what exists and makes no decisions. **Where the evidence comes from:** search-result extracts of the pages named in each file (early December 2026), plus four pages opened in full (Oakland's home page, the Legistar Web API help page, a Legistar Web API response for Oakland, and one third-party GitHub issue). Whole meeting transcripts were not read: speaker cues were tried on extracts of three Santa Clara city transcripts, seven San Jose PDFs and three Marin transcripts, so accuracy over a full meeting is not measured.

## What was found

1. **Two first-party sources carry a time on each line of caption text.** Santa Clara city (Legistar `Transcript.aspx`, `HH:MM:SS` stamps that look like offsets from the start, `>>` for a change of speaker) and Santa Clara County (IQM2 meeting portal, a Transcript link on each meeting, wall-clock times, no speaker labels). What the Santa Clara city stamps count from was not checked against a video. Everything else has video only, captions with no time seen, or text only from third parties. [coverage-table.md](coverage-table.md)
2. **Most other places publish video and some captions, not a transcript a reader can quote.** San Jose posts a speech-recognition transcript PDF per meeting (`>>`, "not the official record"); Marin County has a Captions link and transcript viewer on Granicus; Berkeley's Zoom captions (timestamped) appear to come by email from the City Clerk; Mountain View says its captions are not a verbatim transcript. Six of the eight counties and about half the cities show video on Granicus, Legistar, YouTube or a portal with no first-party text seen. [coverage-table.md](coverage-table.md)
3. **Speaker credit works in places and fails in others.** Santa Clara city transcript `ID1=1641` labels each roll-call vote reply with the member's name (nine of nine lines) and labels the chair's prompts "GILLMOR: COUNCIL MEMBER JAIN?"; two other Santa Clara transcripts and the 2026 San Jose council PDFs have `>>` only. A name in the vocative ("Mayor Gillmor, could you restate that?") is the person addressed, not the speaker, and one San Jose PDF has "Council Member Schmidt", a name on no seat. Marin transcripts have no labels; the roll call is spoken. [speaker-credit.md](speaker-credit.md)
4. **Third parties fill gaps with named speakers and jump links**: `mvyimby.com` (Mountain View), `fremont-transcripts.com`, `openpublica.com` (Oakland, Redwood City), `redtaperecordings.com` (Mountain View, San Mateo). Their operators, accuracy and reuse terms were not read. [speaker-credit.md](speaker-credit.md)
5. **Rosters**: named for Oakland (city home page opened), Berkeley, San Jose (city council page and 2026 minutes, Casey is George Casey, D10), and eight counties, with the 2026 chairs fixed from first-party pages (Marin: Eric Lucan; Contra Costa: Diane Burgis; San Mateo: Noelia Corzo). Partly named for 16 more cities. January 2027 changes (San Jose D9 Genny Altwer leading, Richmond mayor Claudia Jimenez, three Mountain View seats) rest on unofficial counts; certified tallies were not read. [rosters.md](rosters.md)
6. **Timing and limits**: bodies meet about twice a month; the one measured gap is Berkeley's captions arriving the day after a meeting by email. **No lag was measured elsewhere.** The Legistar Web API was called directly for Oakland and answered without a token; California Government Code 54953.5 lets an agency erase a meeting recording 30 days after it is made. No Bay Area `robots.txt` was opened; a third party reports disallow-all files on the Granicus hosts it surveyed (none Bay Area). [timing-and-terms.md](timing-and-terms.md)

## What was not found

Per-meeting publication lag for any Bay Area jurisdiction; the `robots.txt` and terms of the Bay Area Granicus, Legistar and IQM2 hosts; what the Santa Clara city time stamps count from; first-party text for most counties and cities; the full current roster of about a third of the cities; certified November 2026 tallies; any of the roughly 90 other Bay Area cities. Details, and what would settle each, are in [open-questions.md](open-questions.md).

## How this serves the objectives

- *Everything shown is current and correct*: only first-party text with times (the two T1 places) can be quoted with a time without a third party; every caption text still needs a check against the recording, as in San Francisco, and a credited speaker must be a name that is on a seat.
- *A reporter understands pay-to-play speech quickly*: the order in which jurisdictions could be added follows from how close each is to a time-stamped first-party text (the tiers in the coverage table); the key result's timing of reporters can only be run where a pairing exists, and the maintainer has no reporter to ask.
- The Vision's non-goal on expanding beyond San Francisco before it delivers value is untouched: this survey builds nothing; see the first question in [open-questions.md](open-questions.md).

## Files

- [coverage-table.md](coverage-table.md): side-by-side table of 8 counties and 19 cities, evidence tiers, platform families.
- [rosters.md](rosters.md): sitting officials, the kind of source for each, and January 2027 changes.
- [speaker-credit.md](speaker-credit.md): whether speakers are named, which cues credit a passage, and what each did on the extracts.
- [timing-and-terms.md](timing-and-terms.md): cadence, posting lag, the recording-retention law, the Legistar Web API, robots and terms.
- [open-questions.md](open-questions.md): not found, unverified claims and questions for people.

Earlier work on San Francisco, whose method this extends: [../speech-sources-survey/findings.md](../speech-sources-survey/findings.md).
