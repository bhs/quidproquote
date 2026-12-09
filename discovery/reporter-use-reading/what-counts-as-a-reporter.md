# What counts as a reporter: any Quid Pro Quote user, and what four signs show in the site's data

**Kind of document: a comparison of signs, under one counting rule.** The maintainer: "Let's just frame all of this about Quid Pro Quote users regardless of their role. It's built for reporters so that is close enough... we may need to adjust KRs accordingly." Every user counts, so no sign is needed to qualify someone. The table says what each sign shows when it appears in the data; none is a test for counting.

| Sign | What the site holds | What it shows well | What it misses or gets wrong |
|---|---|---|---|
| An entry that names an outlet | `feedback.outlet`, optional; offered only while the `outlet` Trait is `on` (`pairing_site/feedback.py`) | A person who chose to say who they write for | Anyone who leaves it blank; anyone who types an outlet that is not theirs; nothing at all while the field is off |
| An entry that leaves a way to reply | `feedback.reply_method`, optional, visible to the maintainer only; offered only while the `reply-method` Trait is `on` | A person willing to be asked questions | Says nothing about being a reporter: any reader can leave one |
| A visit whose origin is a news site | `origin_counts`, kind `origin`, host only (`pairing_site/origins.py`) | A person who followed a link from that site | Needs a list of which hosts are news sites, which does not exist; arrivals by email or chat send no origin and fall under "none sent"; a link from a news site may be followed by a non-reporter; crawlers are on their own line |
| A visit carrying a tag from a link handed to reporters | `origin_counts`, kind `tag` | Reporters the maintainer reached, told apart from unasked arrivals | None exist: no link has been handed out; counts outreach, so it cannot show reporters who found the site unasked |

Points that hold for all four signs:

- None identifies a person: the site stores no address, browser or account, and the daily visitor value is discarded at day's end, so a count of users is a count of views, entries or arrivals, not of distinct people beyond one day, and a returning reporter is invisible except through a second entry (my reading).
- Today, with no reporter known and no outreach, every sign shows zero or is unread.
- The signs can be reported beside the user counts to describe who arrived (for example entries naming an outlet); they do not narrow the count.
