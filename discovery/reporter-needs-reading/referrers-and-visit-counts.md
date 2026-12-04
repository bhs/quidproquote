# Referring pages and daily visit counts: what the site records today and what could be recorded without recording who visitors are

**Kind of document: a survey of the site's own code, with what the maintainer has allowed and the options that remain.** It makes no decision about how to build either record. The maintainer has allowed both, within limits set out in the next section; nothing is recorded yet, because the site's code has no such record today.

## What the maintainer allows

- **Referring pages:** asked whether the site may count the origin of the page a visitor came from, per card per week, without recording who the visitor is, the maintainer answered: "Yes, the origin site only (for example a news site's name)". The other suggested answers were a tag only in links the maintainer hands out, and no referring information; the maintainer chose neither. A channel tag in a link (for example `?from=spj`) is therefore not covered by that answer and has not been allowed or refused (my reading).
- **Daily visits:** asked whether the site may keep a count of visits per day without recording who visitors are, the maintainer answered: "Yes, distinct visitors per day, using a value thrown away at day's end". A visitor value that is discarded at day's end cannot be matched from one day to the next, so the count gives distinct visitors per day and no returning visitors across days (my reading).
- **What neither allows:** a stored address, browser, account or any value kept across days. The origin site is kept as a name with a count, not as a page address.

## What the site records today

| Record | Where | What it holds | What it leaves out |
|---|---|---|---|
| Request log | `pairing_site/logs.py` | One JSON line per request on standard output: request id, method, path, status, duration | Query string, referrer, browser, address. Lines are not kept by the application; how long the host keeps them is not stated in the repository (unverified) |
| Card views | `pairing_site/views.py`, table `page_views` | One number per card and ISO week (Monday, UTC), added to on each GET of `/pairings/{slug}` that is not the maintainer's | Day, referrer, browser, address, visitor id |
| Feedback | `pairing_site/feedback.py`, table `feedback` | Kind, area, message, optional outlet and optional reply method, status, time | Address, browser. The sender's rate limit is held in memory only |

Three things follow for counting reporters:

1. **Views per card mix every kind of request.** Nothing separates people from crawlers, link-preview fetches (for example when a card address is pasted into a chat or a social post) or the maintainer's visits from a browser that is not signed in as admin. A card shared in a newsroom chat can add several fetches by tools before any reporter opens it (my reading).
2. **There is no count of visits per day and none of distinct visitors.** The weekly bucket cannot show whether a week's views are one person returning or many people once, and cannot show a visit to the front page at all.
3. **A reporter who arrives by outreach cannot be told from one who found the site unasked** unless the feedback entry says so.

## What a referrer would and would not show

A referring page is the address a browser reports, in the `Referer` header, as the page the visitor came from.

**What browser documentation says.** MDN gives `strict-origin-when-cross-origin` as the default referrer policy when a site sets none (or sets an invalid one); it was `no-referrer-when-downgrade` before. Under it, a link followed from one HTTPS site to another sends the origin only (for example `https://example.com/`, not the page), and a link from an HTTPS page to an HTTP address sends nothing ([MDN, Referrer-Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Referrer-Policy)). Chrome made this its default from version 85 ([Chrome for Developers](https://developer.chrome.com/blog/referrer-policy-new-chrome-default)). Firefox and Edge use the same default and Safari one similar to it with some differences, as of October 2021 ([web.dev, Referer and Referrer-Policy best practices](https://web.dev/articles/referrer-best-practices)). The page that links to the site can override the default: `no-referrer` omits the header, and `rel="noreferrer"` on a link does the same ([MDN, Referrer-Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Referrer-Policy)). A site receiving visits therefore sees at most the origin from a browser following a link on a site that sets no policy, and nothing from a site that asks browsers to send none. The site's own address is HTTPS or not as deployed; the repository does not state it (unverified).

**What the documentation does not settle.** No browser or standards page read says what email programs, chat and social apps send. Analytics vendors' guides say that links opened from email programs, messaging apps and in-app browsers commonly arrive with no referrer, as do typed addresses and bookmarks ([http.dev, Referer](https://http.dev/referer); [OWOX, direct traffic](https://www.owox.com/blog/articles/direct-traffic)). Those are secondary accounts that name no app and no version, and a webmail page opened in a browser is a web page, so it may send its origin like any other (my reading). A referrer count would therefore undercount reporters who arrive by email or chat, which is likely the main way a card is passed between colleagues (my reading), and would show the origin of those who arrive from a web page whose site sets no policy against it. Which apps send what has not been tested against the site.

## What remains open inside what is allowed

**Referring page.** The allowed form is the origin site per card per week as a count (for example "missionlocal.org: 3"), the same grain as today's tally. Still open: whether arrivals with no referrer are counted as their own line ("none sent"), so that the share the origin count cannot see is visible; and whether a channel tag from a query string such as `?from=spj` may be counted too, which the answer did not cover.

**Daily visit count.** The allowed form is distinct visitors per day, from a value derived from request details with a salt that is thrown away at the end of the day. Still open: whether requests from known crawlers and link-preview tools, identified by their self-declared browser name (looked at and not stored), are dropped before counting; and whether the front page is counted as well as cards. A returning-visitor count would need something kept between days, which the allowed form rules out; it would need a separate answer, for example on a cookie with no identifier inside it (my reading).

## What each option does for the key result

| If the site records | The key result could count | It could not count |
|---|---|---|
| Today's weekly tally and feedback | Views per card per week; feedback entries by kind; outlets that say who they are | Reporters reaching the site, returning visitors, which channel brought them |
| plus referrer origins per week (allowed) | The above, and arrivals from named news sites, social posts or event pages | Arrivals by email, chat or bookmark |
| plus channel tags (not yet allowed or refused) | The above, and arrivals through outreach the maintainer made, by channel | Anything not tagged; reporters passing a tagged link on |
| plus distinct visitors per day (allowed) | A trend per day of distinct visitors (spikes after an outreach event or a story) | Returning visitors across days; reporters as a subset of visitors |

Whether either record exists is a later build's: the code today has neither, so the weeks since the route opened hold no origin or daily figures, and none can be reconstructed afterwards.
