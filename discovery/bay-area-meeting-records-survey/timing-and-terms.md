# How soon records appear, how often to check, and what limits fetching

**Kind of hop: a survey.** This is the Bay Area counterpart of the "Publication timing" and "Terms of use and technical limits" sections of the San Francisco speech-sources survey (`discovery/speech-sources-survey/findings.md`). It is thin where that one was thin: **no per-meeting publication lag was measured for any Bay Area jurisdiction**, and **no `robots.txt` and no platform terms of service were read**.

## Meeting cadence (what sets how often new speech can appear)

From agendas and archive lists read:

| Body | Regular pattern seen |
|---|---|
| Berkeley City Council | Tuesdays 6:00 pm; agendas dated 19 May, 30 Jun, 28 Jul, 1 Dec and 15 Dec 2026, so about two regular meetings a month with recess |
| San Jose City Council | Tuesdays 1:30 pm (30 Sep 2025, 10 Feb 2026 minutes); closed session starts earlier on busy days |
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

California law: a local legislative body that records its open meetings keeps the recording as a public record and must let people inspect it (Government Code section 54953.5; recalled, including the length of the required retention). San Francisco's separate rule (72-hour posting under the Sunshine Ordinance) was found in the San Francisco survey; **no Bay Area rule or practice with a stated posting deadline was found** in this survey.

### What this implies for polling (evidence, not a decision)

With about two regular meetings a month per body and no stated deadlines, a daily check of each platform's meeting list would see a new recording or transcript within a day of its posting; checking more often adds nothing the cadence suggests would arrive. Whether a transcript lands with the video, later, or only on request (Berkeley) has to be measured per jurisdiction by recording the first time each link is seen.

## Terms of use and technical limits

**Read:** nothing that states a prohibition or a rate limit. Pages read were public and needed no sign-in.

**Not read:** `robots.txt` for any host (`oakland.legistar.com`, `sanjose.granicus.com`, `santaclara.legistar.com`, `sccgov.iqm2.com`, `marin.granicus.com` and the others); Granicus, Legistar and IQM2 terms of service; any rate-limit statement; YouTube's terms; the terms of the third-party sites (`openpublica.com`, `redtaperecordings.com`, `mvyimby.com`, `fremont-transcripts.com`).

What was seen about access:

- **Public pages**: Granicus archive lists, player pages and `DocumentViewer.php` PDFs, Legistar meeting pages and `Transcript.aspx`, and IQM2 meeting and transcript pages are all indexed by search engines and open without login (extracts of each were returned by search).
- **Legistar Web API**: two third-party tools say it answers with no token for Oakland, San Jose and Santa Clara (city) (unverified; the San Francisco survey saw a claim that San Francisco's mirror was stale). One of them builds Oakland calendars from `webapi.legistar.com/v1/oakland/events` for the past 90 days and future meetings.
- **Berkeley**: the captions that carry times are not on the city site as far as read; they come from the City Clerk on request or by email.
- **Disclaimers on the city text**: San Jose and Berkeley print on their transcripts that they are not the official record; Mountain View says its captions should not be treated as a verbatim transcript. These are accuracy limits, not access limits.
- **Third-party sites** carry the cities' recordings and add their own text; their reuse terms are unknown and the cities do not vouch for them.
- **Third-party scrapers** of these platforms exist (an open Berkeley archive, a 33-body research pipeline, Legistar/Granicus tools); none read states what pace the platforms accept.

Practical reading: the source pages change a few times a month per body; a polite pace of one list request per platform per day and one page per new meeting is far below anything a public records site would likely object to, but the permitted pace is unconfirmed and a Granicus or Legistar contract might set one the city knows (my reading).

Pages relied on: `berkeleyca.gov/your-government/city-council/participating-city-council-meetings`; `github.com/ericdf/berkeley-public-records/pull/1`; `sanjose.granicus.com/ViewPublisher.php?view_id=51`; `contra-costa.granicus.com/ViewPublisher.php?view_id=1`; `sanrafael.gov/public-meeting-archive`; `cityofconcord.org/965/Public-Meetings-and-Agendas`; `smcgov.org/bos/board-supervisors-agenda-information`; `apify.com/transparent_meteorite/city-council-agendas`; `github.com/notkimroberts/oakland-meetings`.
