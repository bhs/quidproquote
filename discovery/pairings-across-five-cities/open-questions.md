# Open questions: five-city pairings

## What was looked for and not found

- **A gift from Our Kids Our Future PAC to a Marin supervisor's committee.** None is in the NetFile rows read (`results.md`). Open Disclosure's contributor tables are drawn by script and carry no text; Oakland's open-data API and NetFile's search are what `build_pairings.py` reads.
- **Which body filed the $500 "International Assoc of Firefighters" row** to Ramachandran's 2026 committee. The row is listed apart in `results.md` and not counted; the source row's address and transaction id in Oakland's dataset `3xq4-ermg` would say whether Local 55 or the international body gave.
- **A text route for Hayward and Albany** (searched: city pages, burke.services, OpenPublica, Redtape, CivicSearch, news). Not tried: a YouTube caption pull, a speech-recognition run on the archive.org recordings.
- **A verbatim quote for Redwood City and Marin.** The transcripts are long; the run lists leads. For Redwood City the verbatim text is the transcript file named in OpenPublica's meeting record (`api.openpublica.com/v1/meetings/6a52087427ff3f6fe67d8a7c`), and `results.md` records the search: the news-reported words are not in the 7 July transcript, and two passages after Howard cues mention landlords; in both the cue is followed at once by the chair naming other members, so whether Howard is the speaker is not settled by the text. A person has still to read those passages against the recording to see who speaks, and to find which meeting CAA's report quotes.
- **A full copy of the Our Kids Our Future FAQ page.** The run's fetch of the address answered HTTP 404 and no archived copy was read; its wording comes from web-search excerpts of the page and of the campaign's about-us page.
- **Any Local 55 page of its own** on fire engines or Measure E (only its president's words in news and in the council transcript).

## Questions for the maintainer

- Is this the list of five (Oakland, Redwood City, Marin County, Hayward, Albany)? The brief asks for confirmation; it was not asked before the sources were read. If a place with a text route for speech and large donors in candidates' committees is preferred (Oakland and Marin have the best), say which to swap in.
- Does a pairing whose money is outside spending that names the official and its sponsor (Oakland's "Supporting Zac Unger ... Sponsored by IAFF Local 55") count as money to a committee tied to the official, when shown apart? Project Memory says outside spending is kept apart and labelled; whether it makes a pairing complete is not stated.
- Is a speaker credited from a self-reference and the agenda (Oakland, doubt medium) acceptable, or must the transcript name the speaker?

## Claims not verified

- That OpenPublica's transcript file for the 7 July 2026 meeting holds the whole recording's words (unverified): its shape is not documented (it was read with its text twice, now cut to one copy), and `build_pairings.py` reports a transcript far shorter than the recording as partial and searches nothing.
- That the Our Kids Our Future FAQ page's wording is current (unverified): it was read as search excerpts only, and the page shows no date.
- That the $1,500 Hayward row (late-contribution form, transaction 217853907) is not also a Schedule A gift under another id (unverified); rows with the same committee, giver, date and amount are counted once.
- That the run's queries return the rows described: NetFile's search ignores a body that does not name its fields and its `queryString` is undocumented (unverified); the run checks each row's agency field and filters locally.
- That Oakland's late-contribution dataset has the columns the run looks for (unverified); the run reads the dataset's column list first and says if it finds none.
- That the burke.services June 12 address ends in `.html` like the other pages (unverified; the address was seen cut off in a search listing).
- That Ramachandran is the speaker of the quoted words (an inference from the agenda and the speaker's list of the team, doubt medium).
- That the CAA statement's page date is in 2026 (unverified; the date was not read).
- Where in the 4 h 17 min Redwood City recording Howard's leads sit on the recording itself (the transcript lines carry no times in the text the run reads; the positions in `results.md` are shares of the text, unverified against the video).
- That the Measure E parcel tax was introduced by Ramachandran, Unger and the mayor (a May 2026 guide published at cbecal.org, read as a search excerpt; unverified).

## Decisions left to later steps

- Whether to add a caption-pull or recognition step for places with video only.
- Whether a card with no verified quote may be shown with leads, or waits for a person's choice of passage.
