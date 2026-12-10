# Five-city pairings: findings

**Kind of hop: a survey** of what five Bay Area places publish (meeting text, filings, donors' own words), with a program that reads the filings and transcripts live. Nothing here is a decision, and **no pairing claims the money caused the words**.

## What was found, strongest first

1. **One pairing is complete: Oakland.** Councilmember Janani Ramachandran (District 4), on 12 June 2026 at the council's budget meeting, in a machine transcript of the city's own recording: "we're adding 2.36 million to replace two fire engines and gross disrepair ..." (speaker read from a self-reference and the agenda, doubt medium; the run finds the words in the live transcript). The donor, IAFF Local 55, in its president's words (Yahoo News, Local News Matters): "This fire engine is 24 years old...". Money, from Oakland's open-data Schedule A (`results.md` section 2), by receiving committee and never summed: $1,700 to her 2022 campaign committee (gift 2022-09-16, report filed 2022-09-29), $1,000 to her officeholder committee (2023-10-26, filed 2024-01-31), $1,800 to her 2026 campaign committee (2026-03-16, filed 2026-07-31), all from "IAFF, Local 55 Political Action Committee". A further $500 filed as "International Assoc of Firefighters" (2026-05-26, same 2026 committee) is **not counted**: the name does not say it is Local 55, and which body gave is unread. `pairings.md`, instance 1.
2. **Money was also read for the other four places: three have a gift, and none of the three has checked words.** Redwood City: $500 from "California Apartment Association PA" to Diane Howard's 2026 committee (gift 2026-10-05, NetFile transaction 217683633, no report date in the row). Hayward: $1,500 from "Service Employees International Union Local 1021 Candidate PAC" to George Syrop's 2026 committee (late-contribution row 217853907, gift 2026-10-29); a $500 gift from SEIU United Healthcare Workers West, a different union, is not counted. Albany: $1,600 from the Local 1021 Candidate PAC to "Albany Forward, Lopez and Tiedemann for Council 2026" (gift 2026-10-06); the 2024 Tiedemann and Jordan committees are not Robin Lopez's and are not counted. Marin: no gift from Our Kids Our Future PAC to a supervisor's committee was found, so no card is written.
3. **The speech route differs by kind of place, and decides what a pairing needs.** Oakland (and Berkeley, San Leandro): third-party machine transcripts with item times and no names, speakers read from cues. Marin County: the county's own captions, with roll calls and motions that name members, no times. Redwood City: OpenPublica's verbatim transcript is a timed line per utterance with no speaker labels, and its meeting page shows only a summary and the first lines, so the full text has to be read from the transcript file the OpenPublica API lists for the meeting; the 7 July 2026 words of Howard have not been checked against it (unverified). Hayward and Albany: video only, no text found. `routes-by-place.md`.
4. **Money ties to officials by name, and the large money often does not sit with the official.** Redwood City's large CAA and Realtors gifts went to the committee against Measure E, not to a councilmember's committee; Berkeley's public financing caps contributions at $60; Oakland's outside committees name both the official and the donor's sponsor. A donor's name as filed has to match the donor itself: broad matches on "firefighters" or "SEIU" pick up other bodies. `routes-by-place.md`.
5. **Priorities were sourced as follows**: SEIU 1021's own endorsement page (Hayward, Albany), CAA's own statements (Redwood City), news reports of Local 55's president (Oakland), and for Our Kids Our Future PAC the campaign's own FAQ page on Measure P (ourkidsmarin.org/faqs, read as a search excerpt) with a KALW report of the PAC's funding of the measure. The campaign's about-us address answers HTTP 404, so nothing is taken from it.
6. **Gifts are counted once** by `build_pairings.py`: a late-contribution row repeating a Schedule A row, and one transaction listed in several reports, are dropped, and totals stay per receiving committee (tested offline).

## Not found

- Words for Redwood City (the verbatim transcript is not yet searched), Marin (leads only), Hayward and Albany (no text route).
- Which body filed the $500 "International Assoc of Firefighters" row in Oakland.
- Any Local 55 page of its own.
- Whether the maintainer accepts the list of five (`open-questions.md`).

## Outcome against the proof point

Five places and five pairings are set up. One is complete (Oakland: words, credited speaker, sourced priority, read amounts by committee). Redwood City has a read amount, a sourced priority and a transcript route but no checked quote; Hayward and Albany have read amounts and sourced priorities but no text route for speech; Marin has a verified text route and a sourced priority but no gift to a supervisor. Judged as asked, the proof point is **partly** shown.

## Files

- [`pairings.md`](pairings.md): the five instances, with the points each shows.
- [`routes-by-place.md`](routes-by-place.md): which route worked for speech, money and priorities in each place, where a pairing broke, and what each kind of place needs.
- [`open-questions.md`](open-questions.md): what was not found, unverified claims, questions.
- `build_pairings.py` (the results command, `python discovery/pairings-across-five-cities/build_pairings.py`), `pairing_lib.py`, `pairings_config.json`, `tests/`, `Dockerfile`: the program and its inputs. It writes `results.md` (money, quote checks, donor pages, each place's largest givers sorted into people and organisations), `cards.md` and `money.json`. `python -m unittest discover -s tests` in this folder tests the helpers.
- Earlier work these build on: `../bay-area-campaign-finance-survey/findings.md`, `../bay-area-meeting-records-survey/findings.md`.
