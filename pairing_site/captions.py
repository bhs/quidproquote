"""Meeting transcripts from the city's own video host, sanfrancisco.granicus.com.

SFGovTV publishes each recorded meeting there with its captions. Two things are read: the RSS feed of each body
(which meetings exist, and the clip id of each) and the WebVTT caption file of a clip, which carries a time on every
line. The city's Legistar site used to be the source; since December 2026 it answers 403 to every program that says
what it is, so it is not asked any more (legistar.py still holds its parsers).

Granicus's robots.txt asks programs it does not name to stay away, so this route runs only when the setting
MEETING_CAPTIONS says "granicus": the maintainer decides that, not the code. Requests are few, spaced, and name the
fetcher and a contact address (sources.identify_fetcher).
"""

import datetime
import html
import re
import time

from . import sources  # noqa: F401  (puts the discovery libraries on the path)

import legistar as lg  # noqa: E402

VTT = "https://sanfrancisco.granicus.com/videos/%d/captions.vtt"
VIEWER = "https://sanfrancisco.granicus.com/TranscriptViewer.php?view_id=%d&clip_id=%d"
VIEWS = {body: view for view, body in lg.RSS_VIEWS.items()}
MIN_ROWS = 50  # fewer caption rows than this is a clip whose captions are not there yet, not a transcript
CUE = re.compile(r"^(?:(\d{2,}):)?(\d\d):(\d\d)[.,]\d+\s+-->")


def parse_vtt(text):
    """[(HH:MM:SS, words)] of a WebVTT file: the start of each cue and its text on one line. Tags are dropped and
    entities decoded; no word is changed. Cues without text are left out."""
    rows, stamp, words = [], None, []

    def flush():
        line = " ".join(html.unescape(re.sub(r"<[^>]*>", "", " ".join(words))).split())
        if stamp and line:
            rows.append((stamp, line))

    for line in text.lstrip("\ufeff").splitlines():
        cue = CUE.match(line.strip())
        if cue:
            flush()
            stamp, words = "%02d:%s:%s" % (int(cue.group(1) or 0), cue.group(2), cue.group(3)), []
        elif not line.strip():
            flush()
            stamp, words = None, []
        elif stamp:
            words.append(line)
    flush()
    return rows


def fetch(clip_id):
    """The caption rows of one clip. Raises lg.FetchError when the file cannot be read or holds no transcript."""
    rows = parse_vtt(lg.get_text(VTT % clip_id))
    if len(rows) < MIN_ROWS:
        raise lg.FetchError("the caption file of clip %d holds %d rows" % (clip_id, len(rows)))
    return rows


def viewer_url(clip_id, body):
    """The page where a reader finds the whole transcript of a clip."""
    return VIEWER % (VIEWS[body], clip_id)


def recent_meetings(since, pause_s):
    """(meetings, problems): the meetings held on or after `since` in every body's feed, newest first, each with
    body, date and transcript_id. A feed that cannot be read is a problem, not an empty answer. Raises
    lg.FetchError when none can be read."""
    found, problems = {}, []
    for i, (view, body) in enumerate(lg.RSS_VIEWS.items()):
        if i:
            time.sleep(pause_s)
        try:
            for row in lg.parse_rss(lg.get_text(lg.GRANICUS_RSS % view), body):
                if row["date"] >= since.isoformat():
                    found.setdefault(row["transcript_id"], row)
        except lg.FetchError as exc:
            problems.append("feed of the %s: %s" % (body, exc))
    if len(problems) == len(lg.RSS_VIEWS):
        raise lg.FetchError("; ".join(problems))
    return sorted(found.values(), key=lambda r: (r["date"], r["transcript_id"]), reverse=True), problems


def since(days, today=None):
    return (today or datetime.date.today()) - datetime.timedelta(days=days)
