# Reporter needs reading: findings

**Kind of hop: a survey** of the site's own first weeks of feedback and counts, plus the channels by which reporters could be reached. It makes no decision and writes no measure or threshold. As of 4 December 2026.

## The short answer

**No reading exists yet, because no week has finished.** The feedback route was merged into the main branch on 3 to 4 December 2026 (`pairing_site/migrations/003_feedback.sql`, git history). The site's first weekly bucket, 2026-W49 (30 November to 6 December), is still open; the first complete week ends 13 December. The queue and the weekly tally live on the deployed site's disk, and nothing in the repository holds a copy or the site's address. So none of the three charter questions can be answered from the site's own record, and nothing in the files below is a count of real use.

The maintainer's statement stands: "No reporter has used it and I have none to ask." Nothing read contradicts it.

## What was found, strongest first

1. **The sheet and log are filled as far as the evidence goes, with "not read" and not with zeros.** `counting-sheet.md` has the weekly rows from W49 to W53, the story log, and the steps for taking the first reading on Monday 14 December and, for any measure, over at least four complete weeks (to 3 January 2027, two of them holiday weeks).
2. **The seeded demo feedback is fictional and looks like use.** `pairing_site/seed.py` writes feedback entries (one asks to be told when a new card is published, one names an outlet) and page views over three weeks. They are demo data. Read as real they would suggest tracking suggestions were requested; no real reporter has asked for that.
3. **Reporters can be reached through places that exist in public pages**, none yet used (`outreach-channels.md`): SPJ NorCal, the Ethics Commission's election-season journalist workshop (offered each season since 2018, run for SPJ NorCal this season, and its August 2026 SPJ training on the Commission's new campaign finance site), the San Francisco Press Club's journalist events, and newsroom tip addresses. Whether the maintainer will use any is not decided: asked, they are "not sure yet", and it stays an open question.
4. **Outreach changes what the counts mean.** Reporters brought in by the maintainer are not reporters who found the site; a measure that counts "reporters reaching the site" must say which, or tag outreach arrivals separately.
5. **What the site records cannot show reporters reaching it, but both records are now allowed.** Views are one number per card per week with no referrer, no day and no separation of crawlers and link previews from people; the request log has path, status and timing only (`referrers-and-visit-counts.md`). The maintainer has allowed the origin site per card per week ("Yes, the origin site only (for example a news site's name)") and distinct visitors per day ("Yes, distinct visitors per day, using a value thrown away at day's end"). Neither exists in the code yet, so the weeks already passed will never hold them. Because the daily value is thrown away, returning visitors across days cannot be counted from it (my reading), and email and chat arrivals commonly show no origin, per analytics vendors' guides rather than browser documentation (unverified); browsers themselves send the origin only across sites by default (`referrers-and-visit-counts.md`). A channel tag in handed-out links may also be counted per card per week.
6. **Whether tracking suggestions are what reporters want next is not found.** No reporter has said anything. The interview record's last question asks for a next need before any idea is put to the reporter (`reporter-interview-record.md`).

## What would let a key result be written

From `../early-reader-value-reading/` the candidate signs are known. What stops one being written now is evidence, in this order:

- A first reading of at least four complete weeks from the weekly report and story log. Without it, any threshold is a guess; the pool is small (the Ethics Commission's 2024 workshop drew more than fifteen journalists, search extract), so thresholds will be in single reporters and single outlets (my reading).
- The maintainer's decision on outreach (not sure yet): it decides whether "reporters reaching the site" can be counted at all, and whether arrivals through outreach count the same as unasked ones.
- A build that records the allowed origin-site and daily distinct-visitor counts, and then weeks of readings from it. With them the key result can count arrivals by named origin and distinct visitors per day; it cannot count returning visitors or arrivals by email and chat (my reading).
- A definition of "reporter": today only an entry that names an outlet or leaves a reply method identifies one.

## By charter question

1. **Views per card, feedback entries and kinds, stories citing the site: not found.** No complete week has passed and the site's data is not in the repository (`counting-sheet.md`).
2. **Whether any reporter wrote in, corrected a card or cited the site, and what they asked for: not found.** No reporter is known to have used the site; the interview record is empty and ready (`reporter-interview-record.md`).
3. **Outreach and referrer recording: partly.** The maintainer allows the origin site per card per week and distinct visitors per day with a value thrown away at day's end (`referrers-and-visit-counts.md`). Whether they will reach reporters themselves, and through which channel, is not decided ("not sure yet"); the channels that exist are listed (`outreach-channels.md`). Whether they will write to a reporter who leaves a way to reply is also not decided (`open-questions.md`).

## Files

- `counting-sheet.md`: weekly sheet and story log, filled as far as the evidence allows, and how to take the reading.
- `reporter-interview-record.md`: questions, empty record of reporters' words, corrections and requests.
- `outreach-channels.md`: channels that could put cards in front of reporters, with sources.
- `referrers-and-visit-counts.md`: what the site records today, and the options for referrers and a daily count.
- `open-questions.md`: what was not found, what the maintainer has settled and what is still open, what is unverified.
