# Open questions

## Looked for and not found

- **A first-party transcript with a time on every line outside San Francisco.** Looked at Legistar meeting pages, Granicus listings and viewers, and city caption pages for Oakland, Berkeley, San Jose, Mountain View, Sunnyvale, Palo Alto, Marin, Alameda, Contra Costa, San Mateo, Sonoma, Napa, Solano, Santa Clara County, Hayward, Richmond, Redwood City, Santa Clara, Cupertino, Fremont, Santa Rosa, San Rafael and Concord. None was seen. A search extract cannot show whether a page has time anchors, so Marin's `TranscriptViewer` may carry some.
- **Time inside San Jose's and Marin's caption text.** The page text in the extracts (about a dozen Marin transcripts from 2020 to 2025, several San Jose PDFs) shows none. A Granicus page's HTML may link each line to a second; no Granicus-hosted page could be opened in full. Exact times are not needed for leads.
- **Where a Bay Area item or clip link starts playback.** The San Jose Legistar page read in full has no item links; Oakland and Sunnyvale item links, and Marin, Berkeley and Oakland Granicus clips, were seen only as search extracts, which show the share control and entry-time fields but not what a link does.
- **A caption track or recognised transcript actually pulled for a Bay Area meeting.** The caption-tool and recognition routes in `records-timing-and-terms.md` were not run on a Bay Area channel or file.
- **Any `robots.txt` or terms-of-service page of a Bay Area Granicus, Legistar, PrimeGov or IQM2 host.** None could be opened.
- **Publication lag measured per meeting.** Only Berkeley (six days or fewer) and Concord (one day) have a dated observation.
- **Rosters**: the certified Milpitas council result; recording sources for Morgan Hill's council beyond its calendar and portal pages; most of the 101 cities.
- **Campaign-finance routes per jurisdiction.** NetFile public portals appeared in search results for Oakland, Berkeley, Mountain View, Sunnyvale, Alameda County, Marin and Fremont; none was opened, and San Jose's and Palo Alto's route was not identified. A separate Bay Area campaign-finance survey is the place for this.

## Claims not verified

- (unverified) Granicus and Legistar PDF hosts disallow all crawlers in robots.txt: reported by a third-party project's issue tracker, not read here.
- (unverified) Granicus `entrytime` links start playback at that second in any Bay Area player; the pattern comes from the SF survey.
- (unverified) The caption-tool route for YouTube-hosted meetings (`yt-dlp --write-auto-subs`) works as third-party guides describe; it was not run on a Bay Area channel.
- (recalled) Speech-recognition models can transcribe a downloaded MP3 or MP4 well enough for leads; no accuracy test on Bay Area meeting audio was run.
- (unverified) A Granicus clip or Legistar item Video link in the Bay Area starts playback at that item or second: Oakland's and Berkeley's clip pages offer "Start From Current Item" and Entry/Stop Time fields, and Granicus's support pages describe clerks timestamping agenda items, but no Bay Area link was opened and Legistar's item-link target was not seen.
- (recalled) YouTube auto-captions exist for YouTube-hosted meetings and a `t=` offset links to a second.
- (unverified) The Mountain View YIMBY transcripts are machine-made with machine speaker naming; no method page was read.
- (unverified) Sonoma's 2026 Chair: one roster note names Hermosillo (Chair) and Coursey (Vice Chair), Wikipedia's undated page names Coursey (Chair) and Hopkins (Chair Pro Tem); the county Board page read does not say.
- (unverified) Vice Mayor Yajing Zhang in Fremont comes from the council's IQM2 page and Wikipedia; the fremont.gov council page found is two years old.
- (my reading) Palo Alto stopped producing verbatim transcripts around 2018 to 2020, inferred from minutes that discuss eliminating them.
- (my reading) The ranking in `jurisdiction-coverage.md` weighs five tests equally; a different weighting (for example donor money per official) could reorder ranks 1 and 2.

## Questions for people

- **Maintainer or site operator**: may the first version write to each clerk to ask for fetch limits, caption vendor and transcript feeds, as the SF survey also suggested?
- **A reporter or watchdog**: how long does it take to confirm one quote against the recording in a city with no stamped transcript, using the meeting date and the words alone?
- **Next survey**: open one Marin `TranscriptViewer` page and one Bay Area Granicus clip and Legistar item link from an environment that can open them, and record whether lines carry times and where playback starts; run a caption pull on one YouTube-hosted meeting (Milpitas or Morgan Hill) and a recognition pass on one Berkeley MP3, and compare each with a few minutes of the video; read `robots.txt` and the terms of Granicus, Legistar and YouTube from an environment that can open them; time the posting of five recent meetings in Oakland, San Jose and Berkeley.

## What the maintainer has said

- "we don't need exact timing on captions and videos; we just need some way to get a transcript from these meetings with "good enough" fidelity to analyze speech from local politicians. this is just looking for leads for reporters, not conclusive proof." The routes table in `records-timing-and-terms.md` is organised around this.
- "A simple web search for municipal city councils should be enough." Rosters in `officials.md` come from each body's own page or a results page, not one common source.
- "Do not rely on advocacy-group transcripts; rank without them." The ranking in `jurisdiction-coverage.md` leaves Mountain View YIMBY's transcripts out.
