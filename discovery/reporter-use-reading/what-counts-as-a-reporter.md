# What counts as a reporter: four candidate signs and what the site's data can and cannot show

**Kind of document: a comparison, with no choice made.** The maintainer was asked which of four signs to count for the key result and "is not sure yet". This stays open. Nothing below is a recommendation.

| Candidate | What the site holds | What it counts well | What it misses or gets wrong |
|---|---|---|---|
| An entry that names an outlet | `feedback.outlet`, optional; offered only while the `outlet` Trait is `on` (`pairing_site/feedback.py`) | A person who chose to say who they write for | Anyone who leaves it blank; anyone who types an outlet that is not theirs; nothing at all while the field is off |
| An entry that leaves a way to reply | `feedback.reply_method`, optional, visible to the maintainer only; offered only while the `reply-method` Trait is `on` | A person willing to be asked questions | Says nothing about being a reporter: any reader can leave one |
| A visit whose origin is a news site | `origin_counts`, kind `origin`, host only (`pairing_site/origins.py`) | A person who followed a link from that site | Needs a list of which hosts are news sites, which does not exist; arrivals by email or chat send no origin and fall under "none sent"; a link from a news site may be followed by a non-reporter; crawlers are on their own line |
| A visit carrying a tag from a link handed to reporters | `origin_counts`, kind `tag` | Reporters the maintainer reached, told apart from unasked arrivals | None exist: no link has been handed out; counts outreach, so it cannot show reporters who found the site unasked |

Points that hold for all four:

- None identifies a person: the site stores no address, browser or account, and the daily visitor value is discarded at day's end, so a count of reporters is a count of entries or of arrivals, not of distinct people, and a returning reporter is invisible except through a second entry (my reading).
- Today, with no reporter known and no outreach, every candidate counts zero or is unread.
- The signs can be combined (for example an entry naming an outlet or an arrival from a listed news host); how is the maintainer's to say.
