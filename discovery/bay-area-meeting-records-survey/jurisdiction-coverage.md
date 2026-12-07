# Bay Area jurisdiction coverage: side-by-side view of meeting records

**Kind of hop: a survey** of sources outside the project (city and county meeting video, captions, transcripts and the rules around fetching them). Evidence comes from pages and search extracts read in this research, which reflect early December 2026. San Francisco is the baseline from `discovery/speech-sources-survey/findings.md`: a Legistar transcript with an `HH:MM:SS` stamp on every caption line, speakers marked only by `>>`.

"Platform" below is the system that the jurisdiction's own meeting pages or search-result URLs showed. A cell that says "not seen" means this research did not find it, not that it does not exist.

## Column key

- **Video jump**: a link that starts the recording at a chosen item or second. "Item" = per-agenda-item Video links on Legistar meeting pages (the search extracts show an "Action details / Video" pair on each item). "Clip" = a Granicus clip player (the SF survey found `entrytime`/`stoptime` parameters on Granicus player links; not tested in any Bay Area jurisdiction other than as a URL pattern).
- **Official text**: caption or transcript text the jurisdiction itself publishes.
- **Stamps / names**: whether that text carries times, and whether speakers are named.
- **Third-party text**: transcripts made by someone else from the public recording.

## Table

| Jurisdiction | Platform seen | Video jump | Official text | Stamps / names in official text | Third-party text seen | Officials listed in `officials.md` |
|---|---|---|---|---|---|---|
| **San Francisco** (baseline) | Legistar + Granicus | Item + clip | Legistar Transcript per meeting | Stamps yes, names no (`>>`) | Machine transcripts (earlier survey) | Yes |
| **Mountain View** | Legistar + Granicus (`mountainview.granicus.com`) | Item + clip | Captions "unedited ... computer-generated", city says not a verbatim transcript | Not seen | **mvyimby.com**: `[HH:MM:SS]` stamps and named speakers ("Councilmember Chris Clark") | Full 7 |
| **Oakland** | Legistar + Granicus; KTOP channel 10 | Item + clip | All legislative meetings closed captioned (city page); no transcript file seen | Not seen | redtaperecordings.com (15 meetings, 2024-12 to 2026-09, `[mm:ss]` lines); public-meetings.burke.services (committee and Council transcripts, no stamps in extract) | Full 8 + Mayor |
| **San Jose** | Legistar + Granicus (`sanjose.granicus.com`) | Item + clip | **Granicus PDF per Council meeting**, auto speech-recognition from the closed-captioning system, marked "not the official record" | No stamps, `>>` turns only | Not seen | Full 10 + Mayor |
| **Berkeley** | Granicus (`berkeley.granicus.com`) + annotated agenda PDFs | Clip (Stream link per meeting) | "Closed captioning is provided on live and recorded videos"; no text file seen | Not seen | Not seen | Full 8 + Mayor |
| **Marin County** | Granicus (`marin.granicus.com`) | Clip | **`TranscriptViewer.php` caption transcript** and a "Captions" link per Board meeting, 2024 to 2026 | No stamps in the extract, `>>` turns, names not given | Not seen | Full 5 |
| **Alameda County** | Own agenda app (`acgov.org`) + Granicus | Clip | "Automated translated transcript" offered via the live broadcast page; agenda asks viewers to turn on CC | Not seen | Not seen | Full 5 |
| **Contra Costa County** | Granicus + Legistar | Item + clip | Board meetings "closed-captioned in real time" | Not seen | Not seen | Full 5 |
| **Santa Clara County** | `sccgov.iqm2.com` portal + official YouTube | YouTube | Not seen | Not seen | Not seen | Full 5 |
| **San Mateo County** | Legistar (with video) | Item | Closed captioning on the broadcast (CC button), Spanish CC instructions | Not seen | Not seen | Full 5 |
| **Sonoma County** | Granicus + Legistar | Item + clip | "Video Player and Subtitles" | Not seen | Not seen | 3 of 5 verified |
| **Napa County** | Granicus + Legistar | Item + clip | Not seen | Not seen | redtaperecordings.com lists Napa (state page) | 5 |
| **Solano County** | Granicus | Clip | Not seen | Not seen | Not seen | Full 5 |
| **Sunnyvale** | Legistar + Granicus | Item + audio/video | "Caption Notes" link on meeting pages (content not opened) | Not seen | Not seen | Full 7 |
| **Palo Alto** | PrimeGov portal | Not assessed | Verbatim PDF transcripts existed for 2015 to 2017; later minutes record that verbatim minutes were eliminated | Names yes (old), stamps no | Not seen | Full 7 |
| **Santa Clara (city)** | Granicus (`sccity.granicus.com`, `santaclara.granicus.com`) | Clip with `meta_id` | "Video Player and Subtitles" | Not seen | Not seen | Partial |
| **Cupertino** | Legistar | Item | Not seen | Not seen | mvyimby.com carries a Cupertino transcript (segment-based) | Full 5 |
| **Redwood City** | Granicus | Clip | Not seen | Not seen | redtaperecordings.com (`[mm:ss]`, no names) | Full 7 |
| **Hayward** | Legistar | Item | Not seen | Not seen | Not seen | Full 7 |
| **Richmond** | Granicus | Clip | Not seen | Not seen | Not seen | Full 7 |
| **Fremont** | `fremont.gov` agenda center, `fremontcityca.iqm2.com` | Not assessed | Not seen | Not seen | redtaperecordings.com lists a Fremont City Council meeting of 2026-09-15 | Mayor only |
| **Santa Rosa** | Legistar + Granicus | Item + clip | Not seen | Not seen | CivicSearch (Santa Rosa Design Review Board result) | Mayor only |
| **San Rafael** | Own site with YouTube links | YouTube | Not seen | Not seen | Not seen | Full 5 |
| **Concord** | OnBase agenda portal + YouTube / Telvue | YouTube | Not seen | Not seen | Not seen | Not listed |

## Reading across the table

- **Only San Francisco publishes first-party text with a time on every line.** In the other jurisdictions the official text is either absent, a caption file without stamps (San Jose, Marin), or historic (Palo Alto).
- **Times can still be reached through the recording.** Legistar per-item Video links (Oakland, San Jose, Hayward, Sunnyvale, Mountain View, Contra Costa, San Mateo, Sonoma, Napa, Cupertino, Santa Rosa) and Granicus clip players give an agenda-item entry point. A second-level link is a Granicus `entrytime` or a YouTube `t=` parameter (YouTube's was recalled, not read).
- **Named speakers exist only in third-party text.** Mountain View's transcripts name Councilmembers; Redtape's lines carry no names. Chair cues ("Supervisor Lucan." in roll call, "Councilmember X, you have the floor") are visible in the San Jose and Marin caption text, so naming from cues is plausible there but was not tested.

## Ranking for first-version work

This is a reading of the evidence against five tests (current officials known, recording with a jump point, text with times, speakers nameable, fetchable money data route). It is a ranking in the sense the charter asks for; it is not a decision.

| Rank | Jurisdiction | Why it sits here | What holds it back |
|---|---|---|---|
| 1 | **Mountain View** | Seven members verified; Legistar and Granicus; the only Bay Area record seen with stamps and speaker names for each turn (third-party); NetFile campaign filings appear in search | Small council with little large-donor money to pair; the transcript source is a housing-advocacy chapter's site (see `open-questions.md`) |
| 2 | **Oakland** | Eight members and a Mayor verified; closed captions on every legislative meeting; item-level video; two third-party transcript sets; NetFile and an Open Disclosure site | No first-party text; third-party transcripts carry no speaker names in the extracts |
| 3 | **San Jose** | Largest city after SF; ten members and Mayor verified; official caption transcript PDFs for every Council meeting | No stamps, no names; ASR errors likely (the city says the text "may contain errors and gaps") |
| 4 | **Marin County** | Five supervisors verified; Granicus transcript viewer and Captions per meeting | Small board; stamps unconfirmed |
| 5 | **Berkeley** | Nine seats verified; video, MP3 and MP4 downloads and annotated agendas posted within days; NetFile | No text, and the city's policy reserves copyright on site content |
| 6 and after | Sunnyvale, Redwood City, Alameda County, Contra Costa County, San Mateo County, Palo Alto, Hayward, Richmond, Santa Clara County, Sonoma, Napa, Solano, Santa Clara (city), Cupertino | Rosters mostly known and recordings public; no text with stamps or names seen | Each needs a recording-to-text step |

The Silicon Valley cities rank by the same tests: Mountain View first, then San Jose, then Sunnyvale and Cupertino (Legistar item video, roster known), then Palo Alto and Santa Clara.
