# Open questions: Bay Area meeting records survey

## Looked for and not found

- **Publication lag for any Bay Area meeting.** No page gave the time a video, caption file or transcript appeared; only snapshot bounds (Berkeley's Zoom captions emailed the day after one meeting; San Jose, Contra Costa and Concord listing a November 2026 meeting by early December). Looked at archive lists, meeting pages, a third-party archive's record of receipt, and the Legistar Web API's field list (which could measure it by polling; see `timing-and-terms.md`).
- **The `robots.txt` files of the Bay Area hosts** (`oakland.legistar.com`, `sanjose.granicus.com`, `berkeley.granicus.com`, `marin.granicus.com`, `santaclara.legistar.com`, `sccgov.iqm2.com` and the other Granicus hosts), and platform terms of service for Granicus meeting archives, Legistar, IQM2 and YouTube. None was opened; only a third party's reports exist (see claims below).
- **A rate limit, or a statement of permitted pace,** for any Bay Area host or for the Legistar Web API.
- **A first-party transcript or caption text for Oakland, Alameda County, Contra Costa County, San Mateo County, Sonoma County, Napa County, Solano County, Hayward, Richmond, Redwood City, San Mateo (city), Novato, Vallejo and Napa (city).** Searches returned player and archive pages with "subtitles" or "Captions" labels but no transcript text for them.
- **A whole meeting transcript read from start to end.** Only extracts of Santa Clara city, San Jose and Marin transcripts were read, so the share of an official's turns that can be credited from cues over a full meeting is not known.
- **What the Santa Clara city time stamps count from** (the start of the Zoom or video recording, or the start of the caption file) and whether they equal the video's clock. The evidence says they are offsets, not times of day, but no transcript was compared with its video.
- **Palo Alto's current video platform and whether verbatim transcripts continue after 2017.** Only the 2015 to 2017 transcript PDFs were seen.
- **Fremont's own video and text** (only a third-party transcript site was seen).
- **Certified November 2026 results.** The Santa Clara County Registrar certified on 3 December 2026 (its certification page says so) and the Alameda County Registrar's "Certified Final Results" page was last updated 25 November 2026; the certified tallies for city council, mayor and supervisor races were not read, only election-night and later news counts and result-page extracts. Contra Costa County's and the other counties' certified results were not looked for.
- **Full, current council rosters** for Fremont, Santa Clara (city), Cupertino, Santa Rosa, Concord, Novato and parts of Hayward, Richmond, Palo Alto, Redwood City, San Mateo (city), Napa (city) and Vallejo.
- **The other Bay Area jurisdictions** (about 90 cities, transit and special districts). A third-party project's list of 33 bodies (`plan/channels.tsv` in `github.com/hotsoupisgood/baytransitanalysis`) was not read and could extend the table.

## Claims not verified

- That the Legistar Web API needs no token for San Jose and Santa Clara city (unverified; two third-party tool listings; only Oakland was called, and it answered without a token). The vendor says some clients do require a token.
- That the `robots.txt` of Bay Area Granicus hosts says `Disallow: /` for all crawlers (unverified; a third-party project reports it for the Granicus hosts it surveyed, none of them Bay Area, in issues of 18 Nov 2026).
- That Santa Clara County's IQM2 portal disallows crawlers (unverified; the same project recorded all 11 IQM2 portals it surveyed as disallowed on 28 Nov 2026, then opened an issue saying that was a timeout recorded as a disallow).
- That the Legistar PDF hosts (`*.legistar1.com`, `legistar*.granicus.com`) disallow all crawlers (unverified; same third-party report).
- That Sunnyvale's "Caption Notes" are the same kind of text as Santa Clara city's (my reading; the Sunnyvale page was seen only as a link column).
- That Santa Clara County's IQM2 transcript times are time of day and not offsets (my reading, from "9:31 AM" style stamps in 2021 extracts); the 2026 transcripts were not read.
- That Berkeley's Zoom caption files are produced by the city and emailed by the City Clerk on request or routinely (unverified; the evidence is a third-party archive's note of receipt).
- That a Granicus player link with `entrytime` starts playback at that second, for any Bay Area city (unverified; carried from the San Francisco survey, where it was also unobserved).
- That the third-party transcripts (`mvyimby.com`, `openpublica.com`, `redtaperecordings.com`, `fremont-transcripts.com`) are accurate or lawfully reusable (unverified; accuracy and terms not assessed).
- That Rebecca Hermosillo's Sonoma chair and the Napa, Solano and Alameda officers hold for the whole of 2026 (unverified; one page each, and an earlier Sonoma entry named another chair).
- That the Santa Clara city transcripts read (`ID1=1641`, `1565`, `1550`) are from meetings of the current council (unverified; their dates were not captured, and the extracts name Becker, Jain, Park and Watanabe, which may not be the 2026 members).
- That Measure EE changes Oakland's mayor and council roles (unverified; a newsletter headline only).

## Questions for people

- **Maintainer**: the Vision lists "expanding beyond San Francisco before it delivers value there" as a non-goal, and says reach comes after San Francisco. This survey was asked for by the brief and only maps sources; it builds nothing outside San Francisco. Should the coverage table be kept as a reference until San Francisco delivers value, or should the first non-San-Francisco jurisdiction be planned now?
- **Maintainer**: may text from third-party sites (volunteer or machine transcripts that name speakers) be used as a lead to find a passage, with the quote still taken from the city's own recording or caption?
- **Maintainer**: if Granicus hosts disallow crawlers in `robots.txt`, should the site skip them, ask each city's clerk for written permission, or use only the Legistar Web API and cities' own sites?
- **Maintainer or site operator**: may the site contact the City Clerks of Berkeley and San Jose, and the Santa Clara County Clerk of the Board, about posting their caption transcripts, permitted fetch rates and a caption feed? Berkeley's transcripts appear to be available only by request.
- **A reporter or watchdog (for the key result)**: how long does it take to confirm one quote from a Santa Clara city or Santa Clara County transcript line against its recording? These two have a time on each line, so they are the closest the Bay Area comes to the San Francisco case. The maintainer wrote "No reporter has used it and I have none to ask", so this timing still needs someone to ask.
- **A person with Legistar or Granicus access knowledge**: do the vendors publish limits on automated fetching of public pages and the Web API, and which clients (San Jose, Santa Clara city) require a token?
- **A person who can watch a Santa Clara city meeting with its transcript open**: do the `Transcript.aspx` times match the YouTube or Granicus video clock, and are the chair's prompts always followed by that member's turn?

## What would let the key result be written

The key result waits on timing two or three reporters as they verify a handful of real pairings. This survey shows where a pairing's quote could carry a time and a transcript: Santa Clara city (Legistar, offset-style times, unnamed speakers except on vote replies and chair prompts) and Santa Clara County (IQM2, wall-clock times, unnamed speakers) are the two first-party cases read. A key result could be written as "median minutes for a reporter to confirm a quote from a transcript time against the recording", measured in one jurisdiction of each kind (offset times, wall-clock times, no times). It needs reporters, and a real pairing from each kind of jurisdiction, and neither exists yet for the Bay Area.
