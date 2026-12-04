# Open questions: reporter needs reading

## Looked for and not found

- **Any weekly count, feedback entry or story for the weeks since the feedback route opened.** Looked in the repository (`pairing_site/`, `migrations/`, `seed.py`, earlier `discovery/` findings, git history). The route's migration and merge are dated 3 to 4 December 2026, so no complete week exists; the deployed site's database is not in the repository, and no deployed address is given there.
- **Any reporter who wrote in, corrected a card or cited the site.** None known. The maintainer: "No reporter has used it and I have none to ask."
- **What reporters miss or want next.** No words from a reporter about this site. The only entry that asks to be told of new cards is in the demo seed and is fictional.
- **Which outlets would take a card from an outside site.** No page read says; the channels in `outreach-channels.md` are public pages about events and tip addresses, not statements about this site.
- **How long the host keeps the request log lines.** Not stated in the repository.

## Settled by the maintainer

- **Referring origin:** "Yes, the origin site only (for example a news site's name)", per card per week.
- **Daily visits:** "Yes, distinct visitors per day, using a value thrown away at day's end".

## Still open for the maintainer

- Will you put cards in front of reporters yourself, and through which channel (SPJ NorCal, the Ethics Commission's journalist sessions, the San Francisco Press Club, newsroom tip addresses, other)? The maintainer is not sure yet. It decides whether arrivals through outreach exist, and whether the key result can count them separately.
- When a reporter leaves a way to reply, are you willing to write to them from your own account and ask the questions in `reporter-interview-record.md`, in full or in a short version? The maintainer is not sure yet. Without it, reporters' needs are read only from entries.
- May a channel tag in a link you hand out (for example `?from=spj`) be counted per card per week? The answer given, origin site only, did not cover it (my reading). It would let outreach arrivals be told from unasked ones.
- Should arrivals with no origin, and requests from known crawlers and link-preview tools, be counted on their own line or dropped? It changes how far the origin and daily counts can be trusted.
- What counts as a "reporter" for the key result? Today only an entry that names an outlet or leaves a reply method identifies one. Asked of the maintainer; the sources cannot settle it.
- Who builds and reads the weekly report on the first reading date? The queue and tally are behind the maintainer's admin token; the first reading needs them copied into `counting-sheet.md`.

## Claims not verified

- The Ethics Commission's journalist workshop each election season since 2018, and this season's session being hosted by SPJ NorCal, are read from the Commission's executive director's report of 4 September 2026 (read in full). The SPJ NorCal training of 20 August 2026 is read from its ticketing page (read in full; the event has ended). The report does not say whether that training is the same session as the workshop (unverified).
- The March 2026 user-testing sessions with journalists, the February 2024 workshop's attendance, Mission Local's tip address, the San Francisco Press Club's mixers and SPJ NorCal's awards evenings are read from search extracts, not from full pages (unverified).
- The browser default (origin only across sites, nothing from HTTPS to HTTP, overridable by the linking page) is read from MDN, Chrome's and web.dev's documentation. What email programs, chat and social apps send is read only from analytics vendors' guides, which name no app or version, and no real request from those apps to the site was seen (unverified).
- That link-preview and crawler fetches add to the card view tally follows from `pairing_site/app.py`, which counts every GET of a published card that is not an admin's; no request log was read to see it happen (my reading).
- That the first reading needs four complete weeks, that holiday weeks will be low, and that a tip address reads as promotion are inferences (my reading).
