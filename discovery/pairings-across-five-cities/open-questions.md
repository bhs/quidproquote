# Open questions: five-city pairings

## What was looked for and not found

- **Money rows for any of the five pairings.** No gift row to an official's committee is in these files as a read figure. Open Disclosure's contributor tables are drawn by script and carry no text; Oakland's open-data API and NetFile's search are what `build_pairings.py` reads. Its output, `results.md` and `cards.md`, is the place to look.
- **A text route for Hayward and Albany** (searched: city pages, burke.services, OpenPublica, Redtape, CivicSearch, news). Not tried: a YouTube caption pull, a speech-recognition run on the archive.org recordings.
- **A verbatim quote for Redwood City and Marin.** The transcripts are long; the run lists leads.
- **The donor's own words for Our Kids Our Future PAC** (its page is fetched by the run).
- **Any Local 55 page of its own** on fire engines or Measure E (only its president's words in news and in the council transcript).

## Questions for the maintainer

- Is this the list of five (Oakland, Redwood City, Marin County, Hayward, Albany)? The brief asks for confirmation; it was not asked before the sources were read. If a place with a text route for speech and large donors in candidates' committees is preferred (Oakland and Marin have the best), say which to swap in.
- Does a pairing whose money is outside spending that names the official and its sponsor (Oakland's "Supporting Zac Unger ... Sponsored by IAFF Local 55") count as money to a committee tied to the official, when shown apart? Project Memory says outside spending is kept apart and labelled; whether it makes a pairing complete is not stated.
- Is a speaker credited from a self-reference and the agenda (Oakland, doubt medium) acceptable, or must the transcript name the speaker?

## Claims not verified

- That the run's queries return the rows described: NetFile's search ignores a body that does not name its fields and its `queryString` is undocumented (unverified); the run checks each row's agency field and filters locally.
- That Oakland's late-contribution dataset has the columns the run looks for (unverified); the run reads the dataset's column list first and says if it finds none.
- That the burke.services June 12 address ends in `.html` like the other pages (unverified; the address was seen cut off in a search listing).
- That Ramachandran is the speaker of the quoted words (an inference from the agenda and the speaker's list of the team, doubt medium).
- That the CAA statement's page date is in 2026 (unverified; the date was not read).
- Where in the 4 h 17 min Redwood City recording Howard spoke (not read).
- That the Measure E parcel tax was introduced by Ramachandran, Unger and the mayor (a May 2026 guide published at cbecal.org, read as a search excerpt; unverified).

## Decisions left to later steps

- Whether to add a caption-pull or recognition step for places with video only.
- Whether a card with no verified quote may be shown with leads, or waits for a person's choice of passage.
