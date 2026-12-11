# News quotes: articles that quote the officials or document their actions

**Kind of hop: a survey.** This file lists the news articles the five pairings use as a route to the official's words, how each was read, and how such articles are found. The maintainer asked for news that quotes public figures or documents their actions; it fills the places where no transcript text was found or searched (Redwood City, Hayward, Albany, Marin) and adds action reports to Oakland. A news quote is the outlet's rendering of what was said, not a transcript: the words are the article's, and "where in the meeting" is not given by an article. **Nothing here says money caused any words.**

## The articles

"Page read" means the whole article page was read in December 2026 with a page fetch; "search excerpt" means only the excerpt a web search returned. `build_pairings.py` re-fetches each article, checks the quote word for word and that the official is named within 700 characters of it, and writes the verdict to `results.md` (a page that cannot be fetched is shown as not fetched). The San Mateo Daily Journal refuses the build program's fetch (HTTP 403), so `results.md` shows that article as not fetched; its quote rests on the full page as read with a general page fetch, which has the sentence "I have a moral obligation to let you, the voters, know how I feel. I won't be neutral on this, I will speak up," Howard said, with the apostrophe printed curved.

| Place | Official | Outlet, author, article date | Event the article reports | Exact words (the article's) | Read |
|---|---|---|---|---|---|
| Oakland | Janani Ramachandran | Local News Matters (Bay City News) via [Piedmont Exedra](https://piedmontexedra.com/2026/06/oakland-council-members-propose-one-time-amendments-to-fund-failed-measure-e-goals), Eric Urbach, 12 Jun 2026 | budget team's news conference, 11 Jun 2026 | the article's own words on her amendments: "such as new fire engines, dump trucks, and restoring emergency shelter beds"; hers: "creative solutions" | page read |
| Oakland | Janani Ramachandran | [Yahoo News](https://www.yahoo.com/news/politics/articles/oakland-city-council-approves-mid-002125657.html), 15 Jun 2026 | council vote on the amendments, 12 Jun 2026 | "with the failure of Measure E, Oakland is broke" | search excerpt |
| Redwood City | Diane Howard | [Redwood City Pulse](https://www.rwcpulse.com/election/2026/07/14/redwood-city-voters-to-decide-on-rent-control-in-november/), Hannah Bensen, 14 Jul 2026 | special council meeting, 7 Jul 2026, placing the rent control initiative on the ballot | "More inventory will help bring the costs down, not punishing the very people who are providing the housing now in our community" | page read |
| Redwood City | Diane Howard | [San Mateo Daily Journal](https://www.smdailyjournal.com/news/local/redwood-city-council-opposes-rent-control-ballot-measure/article_bfc267a3-0b1e-401a-86c0-1206e4caa3ad.html), author and date not on the page (late July 2026 per a search listing, unverified) | council vote to formally oppose the initiative, "Monday's meeting" = 27 Jul 2026 (inferred from the minutes' roll call) | "I won't be neutral on this, I will speak up" | page read with a general page fetch (the program's fetch is refused, HTTP 403) |
| Marin County | Stephanie Moulton-Peters | [Local News Matters](https://localnewsmatters.org/2026/11/03/marin-countys-12-5m-childcare-initiative-draws-narrow-majority-support/), 3 Nov 2026 | election night, Measure P | "now people recognize that the need for childcare is urgent" | search excerpt (the page fetch was refused) |
| Hayward | George Syrop | [Hayward Herald](https://haywardherald.org/new-business-tax-rates-set-for-november/), Collin Thormoto, 11 Jun 2026 | council meeting, 2 Jun 2026, business license tax modernization (Measure CC) | "[Thank you for] helping us think through how we get out of this deficit"; action: he asked about adding "which cannot be taken by the state" | page read |
| Albany | Robin López | [Albany Scanner](https://www.albanyscanner.com/2026/09/01/city/albany-council-candidates-clash-housing-taxes/), Emilie Raguso, 1 Sep 2026 | Albany Democratic Club candidate forum, Thu 27 Aug 2026 (not a council meeting) | "We did the work and explored those creative options" | page read |

## What the articles add, place by place

- **Redwood City: the news route gave the quotes the transcript did not.** The OpenPublica transcript file has no speaker labels, and the words CAA's report quotes from Howard are not in it. Two outlets that were in the room name her beside her words; both are exact, dated and linked.
- **Hayward: the only text route.** No caption or transcript file was found; the Herald gives a quote, an action and the context that union feedback shaped the measure (SEIU and IFPTE; the article does not say which SEIU local).
- **Albany: words found, donor subject not.** The forum quote is real and credited, but SEIU 1021's list names no Albany measure, so the pairing is incomplete at the donor's priority.
- **Marin: words found, money not.** The supervisor's quote is on Measure P, which the PAC and SEIU 1021 (its list says "Measure P - Vote YES") back; no gift from the PAC to a supervisor's committee was found.
- **Oakland: documents the action the transcript could not credit by name.** The Bay City News report ties the fire-engine amendments to the budget team and to Ramachandran by name.

## How such articles were found

1. Search the official's full name with the donor's subject and a verb of speech ("Howard said", "Syrop said"), or the measure or amendment by name, in a web search; then open local outlets: Redwood City Pulse, San Mateo Daily Journal, Hayward Herald, Albany Scanner, Local News Matters, Oaklandside, KQED.
2. Open the full page and read the sentence around the quotation marks: the speaker's name and title must sit beside the quote, and the article must say which meeting or event and give its own date.
3. Prefer quotes of under about 25 words in the speaker's own sentences; where an article only paraphrases, note it as the article's words (as for Oakland's fire engines), never as the official's.
4. Some outlets refuse automated fetches (the Local News Matters domain and the San Mateo Daily Journal refused the build program's) or print no date (San Mateo Daily Journal); those quotes are marked as search excerpts or undated.

## Limits

- A news quote can be trimmed or cleaned by the reporter; it is the outlet's rendering, not a transcript, and a reporter should check it against the recording (the meetings are on the city's video pages).
- No article gives a time in the meeting; a position needs the transcript or recording.
- The speaker credit rests on the outlet naming the official beside the words. It was not checked against the recording.
- Which local of SEIU the Hayward article means is not stated (unverified).
- Whether other articles (for example Oaklandside, KQED, Marin Independent Journal, East Bay Times) hold better quotes for the same pairings was searched only through the web-search excerpts listed above.
