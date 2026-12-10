# Five-city pairings: findings

**Kind of hop: a survey** of what five Bay Area places publish (meeting text, filings, donors' own words), with a program that reads the filings and transcripts live. Nothing here is a decision, and **no pairing claims the money caused the words**.

## What was found, strongest first

1. **One pairing is built to the point where only the money is unread: Oakland.** Councilmember Janani Ramachandran (District 4), on 12 June 2026 at the council's budget meeting, in a machine transcript of the city's own recording: "we're adding 2.36 million to replace two fire engines and gross disrepair ..." (speaker read from a self-reference and the agenda, doubt medium). The donor, IAFF Local 55, in its president's words (Yahoo News, Local News Matters): "This fire engine is 24 years old...". Which committees of hers got money from Local 55 is what the run reads from Oakland's open data. `pairings.md`, instance 1.
2. **The speech route differs by kind of place, and decides what a pairing needs.** Oakland (and Berkeley, San Leandro): third-party machine transcripts with item times and no names, speakers read from cues. Marin County: the county's own captions, with roll calls and motions that name members, no times. Redwood City: verbatim machine text with named cue lines (OpenPublica). Hayward and Albany: video only, no text found. `routes-by-place.md`.
3. **Money ties to officials by name, and the large money often does not sit with the official.** Redwood City's large CAA and Realtors gifts went to the committee against Measure E, not to a councilmember's committee; Berkeley's public financing caps contributions at $60, so a donor does not appear in a candidate's committee. Oakland's outside committees name both the official and the donor's sponsor, which can be shown apart. `routes-by-place.md`.
4. **Priorities were sourced for all five donors**: SEIU 1021's own endorsement page (Hayward, Albany), CAA's own statements (Redwood City), news reports of Local 55's president (Oakland), and Our Kids Our Future PAC's own site (read by the run).
5. **Gifts are counted once** by `build_pairings.py`: a late-contribution row repeating a Schedule A row, and one transaction listed in several reports, are dropped, and totals stay per receiving committee (tested offline).

## Not found

- Any gift row to an official's committee, read by the author: the run reads them (`results.md`, `cards.md`), and Project Memory's rule applies, that a pairing with no money found is not shown as a card.
- A text route for Hayward and Albany; a verbatim quote for Redwood City and Marin (the run lists leads).
- Whether the maintainer accepts the list of five (`open-questions.md`).

## Outcome against the proof point

Five places and five pairings are set up; one has verified words, a credited speaker and a sourced priority (Oakland), two have verified priorities and a verified text route but no quote (Redwood City, Marin), two have a verified priority and no text route (Hayward, Albany). None has a read amount. Judged as asked, the proof point is **partly** shown.

## Files

- [`pairings.md`](pairings.md): the five instances, with the points each shows.
- [`routes-by-place.md`](routes-by-place.md): which route worked for speech, money and priorities in each place, where a pairing broke, and what each kind of place needs.
- [`open-questions.md`](open-questions.md): what was not found, unverified claims, questions.
- `build_pairings.py` (the results command, `python discovery/pairings-across-five-cities/build_pairings.py`), `pairing_lib.py`, `pairings_config.json`, `tests/`, `Dockerfile`: the program and its inputs. It writes `results.md` (money, quote checks, donor pages, each place's largest givers sorted into people and organisations), `cards.md` and `money.json`. `python -m unittest discover -s tests` in this folder tests the helpers.
- Earlier work these build on: `../bay-area-campaign-finance-survey/findings.md`, `../bay-area-meeting-records-survey/findings.md`.
