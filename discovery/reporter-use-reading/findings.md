# Reporter use reading: findings

**Kind of hop: a survey** of the site's own counts, feedback and outreach, read once counting had started. It makes no decision and writes no measure or threshold. As of 8 December 2026.

## The short answer

**No reporter has used the site, and no four-week reading exists, so none could be taken.** Three of the maintainer's answers settle this:

- Reporters who wrote in, corrected a card or cited the site: "No, none of these has happened".
- Channels used to put cards in front of reporters: "None: I have not reached out to any reporter".
- The weekly report: "I haven't been reading these carefully because there aren't enough pairings. This is why I'm moving to broaden the jurisdiction of this prototype to the entire bay area rather than just SF."

That last answer is not a reading: it gives no figure, and it does not say the report is empty. Every count cell in `counting-sheet.md` therefore says *not read*, and a *not read* cell is not a zero.

## What was found, strongest first

1. **Four complete weeks of counting cannot yet have passed.** The feedback form and the weekly views tally were merged on 3 December 2026 (`pairing_site/migrations/003_feedback.sql`, git history). Origin sites, link tags and distinct visitors per day were added by a change merged on 8 December (`pairing_site/migrations/004_origins.sql`, `pairing_site/origins.py`). Today is 8 December, so at most five days of views and feedback and no complete week of origins, tags or daily visitors exist. The first complete week holding all five measures is 2026-W51 (Monday 14 to Sunday 20 December); four complete weeks of all five end on Sunday 10 January 2027 (W51, W52, W53, then 2027-W01). Views and feedback alone could be read for four weeks, W50 to W53, from 4 January 2027. When the site was deployed is not stated in the repository (unverified).
2. **No reporter signal of any kind is known.** No entry naming an outlet, no reply method left, no correction, no request, no story citing the site. The only entries that look like reporter feedback are the fictional demo entries `pairing_site/seed.py` writes (a request to be told of new cards, an outlet "Hoodline"); the weekly report leaves them out of its counts (`pairing_site/migrations/004_origins.sql`). They are not evidence of anything and must not be read as a request for tracking suggestions.
3. **What reporters want next is not found.** No reporter has said anything, so whether tracking suggestions are what they need is unanswered, as is what they miss. The maintainer's own reason for broadening to the whole Bay Area (too few pairings) is a statement about the site's coverage, not a reporter's ask (my reading).
4. **Outreach has been none, so every arrival so far is unasked.** Arrivals under a `?from=` tag are expected to be absent: the maintainer allowed the tag, but has handed out no link carrying one (my reading; the report was not read). The key result can count only unasked visits until a link is handed out; whether it should ever count outreach arrivals is a choice for later (`open-questions.md`).
5. **The key result counts Quid Pro Quote users, whatever their role.** The maintainer: "Let's just frame all of this about Quid Pro Quote users regardless of their role. It's built for reporters so that is close enough... we may need to adjust KRs accordingly." No sign of being a reporter (an entry naming an outlet; an entry leaving a way to reply; a visit from a news site; a visit carrying a tag from a handed-out link) is needed to count someone. Those signs stay in the site's data as descriptions of who arrived, not as a test for counting; `what-counts-as-a-reporter.md` sets out what each shows. Key results written for reporters will need adjusting to count users (the maintainer's words).
6. **Broadening to the Bay Area changes what "views per card" compares.** The set of cards will change, so per-card counts from before and after are different populations; the sheet keeps every week's figures as the report gives them and adds no totals across weeks (my reading).

## By charter question

1. **Four complete weeks of views per card, arrival sites, link tags, daily visitors, feedback entries: not found.** Not yet possible, and the report has not been read (`counting-sheet.md`).
2. **Whether any reporter wrote in, corrected a card or cited the site: answered, none did.** The maintainer's answer. What they would ask for or miss: not found, nobody has said (`counting-sheet.md`).
3. **Channels used and what arrived under each tag: answered.** None used, so no tag has an arrival to read (`counting-sheet.md`).
4. **What counts as a reporter: answered, any Quid Pro Quote user.** The maintainer frames the counting about users regardless of their role, taking the site's being built for reporters as close enough. What each sign (outlet named, reply method left, news-site arrival, tagged arrival) shows in the data is in `what-counts-as-a-reporter.md`.

## What would let a key result be written

Nothing here is a baseline. A reading of at least four complete weeks (to 10 January 2027 for all five measures) would give the first figures, but with no outreach and no reporter known it is likely to show small numbers and no reporter-identified entry (my reading). A key result needs: its wording adjusted from reporters to users (the maintainer's words); a decision on whether outreach arrivals count; and a reading taken as `counting-sheet.md` describes.

## Files

- `counting-sheet.md`: weekly sheet W49 to 2027-W01 with every cell marked *not read*, story log, and how to take the reading.
- `what-counts-as-a-reporter.md`: the four signs of being a reporter, what each shows and misses in the site's data, and that users of any role count.
- `open-questions.md`: what was not found, what remains for the maintainer, what is unverified.

Earlier readings this builds on: `../reporter-needs-reading/` (outreach channels, what the site records, interview record) and `../early-reader-value-reading/` (candidate signs and counting rules).
