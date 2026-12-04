# How soon records appear, how often to check, and what limits fetching

**Kind of hop: a survey.** This is the Bay Area counterpart of the "Publication timing" and "Terms of use and technical limits" sections of the San Francisco speech-sources survey (`discovery/speech-sources-survey/findings.md`). **No per-meeting publication lag was measured for any Bay Area jurisdiction.** No `robots.txt` file of a Bay Area host was opened; what is known about robots files comes from a third-party project's reports, and what is known about the Legistar Web API comes from a direct call to one client (Oakland) and from the vendor's help pages.

## Meeting cadence (what sets how often new speech can appear)

From agendas and archive lists read:

| Body | Regular pattern seen |
|---|---|
| Berkeley City Council | Tuesdays 6:00 pm; agendas dated 19 May, 30 Jun, 28 Jul, 1 Dec and 15 Dec 2026, so about two regular meetings a month with recess |
| San Jose City Council | Tuesdays 1:30 pm (minutes of 3 Mar, 21 Apr, 28 Apr and 23 Jun 2026; a 18 Aug 2026 amended agenda) |
| Oakland City Council and committees | Council on Tuesdays (e.g. 9 Jun 2026); Rules & Legislation Committee on Thursdays (18 Jun, 5 Nov 2026); each committee has its own agenda and video |
| Santa Clara County | Tuesdays 9:30 am (25 Aug 2026); Wednesday 2 Dec and Monday 14 and Tuesday 15 Dec 2026 also listed |
| Alameda County, Contra Costa, Marin, Solano, Napa | Tuesday meetings, about every two weeks in the archive lists (Contra Costa: 20 Oct, 3 Nov, 17 Nov 2026; Marin: 10 Feb, 24 Feb, 10 Mar 2026) |
| San Rafael | First and third Monday, 6 pm |
| Redwood City | Monday evening meetings (22 Jun 2026, 18 May 2026) |

At two meetings a month per body, a body's new speech arrives in a handful of batches a month. Committees and special meetings add irregular extras.

## How soon after a meeting

| Jurisdiction | Evidence | Gap |
|---|---|---|
| **Berkeley** | A third-party archive records that the City Clerk emailed the Zoom caption transcript of the 27 Oct 2026 meeting on 28 Oct; B-TV replays on Wednesday at 9 am and the following Sunday | Caption file: one day, but by email, not posted. Video posting lag not measured |
| **San Jose** | The Granicus list shows the City Council video for 10 Nov 2026 in early December; the 18 Aug 2026 transcript PDF exists | Lag not measured; the date the 10 Nov item first appeared was not captured |
| **Contra Costa County** | Archive list shows the 17 Nov 2026 meeting by early December | Within about two weeks (snapshot date not fixed) |
| **San Rafael** | Archive page lists Video for 5 Oct 2026 | Not measured |
| **Concord** | City page links the 10 Nov 2026 meeting video by early December | Not measured |
| **San Mateo County** | Clerk "edits and archives" video, with the link added to the agenda page afterwards | No figure given |
| **Santa Clara city, Santa Clara County, Marin, Alameda County, Oakland, others** | Meeting pages exist; the posting time of video or text was not recorded | Not measured |

### What would measure it

The Legistar Web API returns, for each event, `EventLastModifiedUtc`, `EventAgendaLastPublishedUTC`, `EventMinutesLastPublishedUTC`, `EventVideoStatus`, `EventVideoPath` and `EventInSiteURL` (field names seen in the Oakland response). A poller that records the first time it sees a non-empty value for each field gives the agenda, minutes and video lags for any Legistar client. The Oakland rows read (2000 to 2003 meetings) had `EventVideoPath` empty, so whether current events fill it was not read. For Granicus and IQM2 portals the first-seen time of each list entry is the only available measure. Berkeley's captions arrive by email, so no poll sees them.

## Law on recordings

California Government Code section 54953.5 (text read on `california.public.law/codes/ca_gov't_code_section_54953.5`, `codes.findlaw.com` and the First Amendment Coalition's explanation): subdivision (a) lets any person attending an open meeting record it; subdivision (b) makes any audio or video recording of an open meeting made by or at the direction of the local agency subject to inspection under the Public Records Act and says it **may be erased or destroyed 30 days after the recording**, with inspection of the recording free on equipment the agency provides. The statute sets no minimum retention and no posting deadline: an agency may delete a recording after 30 days unless its own policy keeps it longer. San Francisco's separate rule (72-hour posting under the Sunshine Ordinance) was found in the San Francisco survey; **no Bay Area rule or practice with a stated posting deadline was found** in this survey.

### What this implies for polling (evidence, not a decision)

With about two regular meetings a month per body and no stated deadlines, a daily check of each platform's meeting list would see a new recording or transcript within a day of its posting; checking more often adds nothing the cadence suggests would arrive. Because section 54953.5 lets an agency erase a recording after 30 days, a recording or caption file the site needs as evidence should be captured, or its time stamp and link recorded, within that window. Whether a transcript lands with the video, later, or only on request (Berkeley) has to be measured per jurisdiction by recording the first time each link is seen.

## Terms of use and technical limits

### Legistar Web API (`webapi.legistar.com`)

- **Called directly:** `https://webapi.legistar.com/v1/oakland/events` answered with JSON and no token. With no filter it returned events in ascending order from September 2000, and the reply is cut at the platform's limit of 1000 items per query.
- **Vendor help page** (`webapi.legistar.com/Home/Examples`): replies are limited to 1000 items; `$top`, `$skip` and `$filter` on `EventDate` page and narrow them, and narrowing "will reduce both the load on the server"; only items marked public and visible on InSite are returned; http and https are both supported; **"some clients require use of API tokens"**, and a client that does answers "unauthorized" to read-only calls, in which case the client sets the token policy. No rate limit is stated.
- **San Jose and Santa Clara city were not called.** Two third-party tools say the API answers without a token for Oakland, San Jose and Santa Clara (city) (unverified for the last two); one of them builds Oakland calendars from `webapi.legistar.com/v1/oakland/events` for the past 90 days and future meetings.
- A third-party project's portal-status table has a `token_required` state among its outcomes, so some Legistar clients elsewhere do require a token (unverified; the clients concerned are not Bay Area clients as far as read).

### robots.txt and platform terms

- **Not read:** the `robots.txt` of `oakland.legistar.com`, `sanjose.granicus.com`, `santaclara.legistar.com`, `sccgov.iqm2.com`, `marin.granicus.com` and the other Bay Area hosts, and the terms of service of Granicus, Legistar, IQM2 and YouTube. The Granicus terms found cover its other products (Ideas, EngagementHQ), not the meeting archives.
- **Third-party reports (unverified):** a public GitHub project that reads meeting portals reports, in issues of 18 Nov 2026, that the `robots.txt` of every Granicus host in its survey says `User-agent: *` / `Disallow: /`, with only named search engines allowed, and that the same holds for the Legistar PDF hosts (`*.legistar1.com`, `legistar*.granicus.com`). The governments it names as blocked are outside the Bay Area, so whether `sanjose.granicus.com`, `berkeley.granicus.com`, `marin.granicus.com` and the other Bay Area Granicus hosts disallow all crawlers was not seen. The same project reports a crawl of 28 Nov 2026 that recorded all 11 surveyed IQM2 portals as disallowed and a later issue that says this was a robots timeout recorded as a disallow, so the state of IQM2 (Santa Clara County's portal) is unresolved. That project treats a disallow, a 403 and a 429 as stopping the read.
- **What follows if the report holds for the Bay Area:** the Granicus archive and caption pages (Berkeley, San Jose, Marin, Alameda County, Contra Costa and others) could not be crawled by a site that obeys `robots.txt`, while the Legistar Web API is the documented machine route for Legistar clients (Oakland, San Jose minutes, Santa Clara city, Sunnyvale, Hayward, Contra Costa, San Mateo County, Sonoma County).

### Other access facts

- **Public pages**: Granicus archive lists, player pages and `DocumentViewer.php` PDFs, Legistar meeting pages and `Transcript.aspx`, and IQM2 meeting and transcript pages are indexed by search engines and open without login (extracts of each were returned by search). The only Bay Area endpoint requested directly was the Oakland Legistar API, which answered normally; no Bay Area host was seen to state a rate limit.
- **Berkeley**: the captions that carry times are not on the city site as far as read; they come from the City Clerk on request or by email.
- **Santa Clara city**: the Legistar user guide says closed-captioning transcripts are available for each video-recorded meeting as "Caption Notes" on the Calendar tab, and legislation file 23-992 says the Zoom transcript can be downloaded as auto-generated text.
- **Disclaimers on the city text**: San Jose and Berkeley print on their transcripts that they are not the official record; Mountain View says its captions should not be treated as a verbatim transcript. These are accuracy limits, not access limits.
- **Third-party sites** carry the cities' recordings and add their own text; their reuse terms are unknown and the cities do not vouch for them.
- **Third-party scrapers** of these platforms exist (an open Berkeley archive, a 33-body research pipeline, Legistar and Granicus tools); none read states what pace the platforms accept.

Practical reading: the source pages change a few times a month per body; a polite pace of one list request per platform per day and one page per new meeting is far below anything a public records site would likely object to, but the permitted pace is unconfirmed, a Granicus or Legistar contract might set one the city knows, and a disallow-all `robots.txt` on Granicus hosts would rule out crawling them regardless of pace (my reading).

## Sources

`webapi.legistar.com/v1/oakland/events` (response); `webapi.legistar.com/Home/Examples`; `webapi.legistar.com/Help`; `support.granicus.com/s/article/Legistar-Web-API`; `california.public.law/codes/ca_gov't_code_section_54953.5`; `codes.findlaw.com/ca/government-code/gov-sect-54953-5/`; `firstamendmentcoalition.org/asked-and-answered/can-the-governing-board-of-a-public-agency-delete-recordings-of-public-meetings/`; `github.com/getcommunityone/open-navigator/issues/536`, `issues/546` (opened), `issues/1503`, `pull/547`; `santaclara.legistar.com/` (user guide) and legislation file 23-992; `berkeleyca.gov/your-government/city-council/participating-city-council-meetings`; `github.com/ericdf/berkeley-public-records/pull/1`; `sanjose.granicus.com/ViewPublisher.php?view_id=51`; `contra-costa.granicus.com/ViewPublisher.php?view_id=1`; `sanrafael.gov/public-meeting-archive`; `cityofconcord.org/965/Public-Meetings-and-Agendas`; `smcgov.org/bos/board-supervisors-agenda-information`; `apify.com/transparent_meteorite/city-council-agendas`; `github.com/notkimroberts/oakland-meetings`.
