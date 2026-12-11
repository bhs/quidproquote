"""Helpers for the five-city pairings: gifts counted once, quotes found in transcripts, committee totals.

No network and no third-party packages, so tests/ runs them offline. A gift row here is a dict with
  committee  the receiving committee's name as filed
  donor      the giver's name as filed
  amount     a number
  date       the gift's date (ISO text; only the first ten characters are read)
  filed      the date of the report that carried it, or ""
  form       "A" for a Schedule A row (Form 460), "L" for a late-contribution row (Form 497)
  filing_id  the filing's id where the source gives one, else ""
  tran_id    the transaction id where the source gives one, else ""
  version    the report's version number (0 is the original)
"""

import collections
import json
import re
import unicodedata


def norm(text):
    """Upper-case ASCII words: accents and apostrophes dropped, every other mark a space."""
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii").upper()
    t = t.replace("'", "")
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", t).split())


def to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def money(value):
    return "${:,.0f}".format(to_float(value))


def row_field(row, patterns):
    """The value of the first key of `row` matching one of `patterns` (tried in order, case-insensitive), else ''."""
    for pattern in patterns:
        for key in row:
            if re.search(pattern, key, re.I) and row[key] not in (None, ""):
                return row[key]
    return ""


# ---------------------------------------------------------------- counting a gift once

def gift_key(gift):
    """Two rows with this key are one gift: same committee, giver, date and amount."""
    return (norm(gift.get("committee")), norm(gift.get("donor")), str(gift.get("date") or "")[:10],
            round(to_float(gift.get("amount")), 2))


def _rank(gift):
    # Prefer a Schedule A row to a late-contribution row, then the highest report version, then the earliest report.
    return (0 if gift.get("form") == "A" else 1, -int(to_float(gift.get("version"))), str(gift.get("filed") or "~"))


def dedupe_gifts(gifts):
    """(kept, dropped): one row per gift.

    A row is dropped when (a) another row has the same filer and transaction id (the same transaction listed in a
    later report or an amended version), or (b) another row has the same committee, giver, date and amount (a late
    contribution report, Form 497, repeating a Schedule A row, or one transaction listed in several reports). Of
    the rows of one gift the Schedule A row, then the highest report version, then the earliest report is kept.
    `dropped` is a Counter of reasons. Two real gifts with one giver, date and amount to one committee would be
    merged by (b); the reason counts show how often it fired."""
    dropped = collections.Counter()
    by_id, rest = {}, []
    for g in gifts:
        if g.get("tran_id"):
            key = (norm(g.get("committee")), str(g.get("tran_id")))
            if key in by_id:
                dropped["same transaction id in another report or version"] += 1
                if _rank(g) < _rank(by_id[key]):
                    by_id[key] = g
            else:
                by_id[key] = g
        else:
            rest.append(g)
    pool = list(by_id.values()) + rest
    groups = {}
    for g in pool:
        groups.setdefault(gift_key(g), []).append(g)
    kept = []
    for group in groups.values():
        group.sort(key=_rank)
        kept.append(group[0])
        for extra in group[1:]:
            dropped["late-contribution row repeating a Schedule A row" if extra.get("form") == "L" and group[0].get("form") == "A"
                    else "same committee, giver, date and amount"] += 1
    kept.sort(key=lambda g: (str(g.get("date") or ""), norm(g.get("donor"))))
    return kept, dropped


# ---------------------------------------------------------------- totals by receiving committee

def committee_totals(gifts):
    """{committee: {rows, total, first, last, filed (sorted distinct report dates), names (givers as filed)}}.
    Each committee's total is its own; nothing is summed across committees."""
    out = {}
    for g in gifts:
        c = out.setdefault(g.get("committee") or "(no committee)",
                           {"rows": 0, "total": 0.0, "first": "", "last": "", "filed": set(), "names": collections.Counter()})
        c["rows"] += 1
        c["total"] += to_float(g.get("amount"))
        d = str(g.get("date") or "")[:10]
        if d:
            c["first"] = min(c["first"], d) if c["first"] else d
            c["last"] = max(c["last"], d)
        if g.get("filed"):
            c["filed"].add(str(g["filed"])[:10])
        c["names"][str(g.get("donor") or "").strip()] += 1
    for c in out.values():
        c["filed"] = sorted(c["filed"])
    return out


def match_donor(gifts, patterns):
    """The gifts whose donor name (normalised) matches one of the regular expressions `patterns`."""
    regs = [re.compile(p) for p in patterns]
    return [g for g in gifts if any(r.search(norm(g.get("donor"))) for r in regs)]


def split_donor_gifts(gifts, patterns, unconfirmed_patterns=()):
    """(confirmed, unconfirmed): gifts whose giver name matches `patterns` (the donor itself), and gifts whose giver name
    matches only `unconfirmed_patterns` (a name that could be the donor or a different body, such as the international
    association of a local union). Unconfirmed gifts are never counted in the donor's totals."""
    confirmed = match_donor(gifts, patterns)
    ids = {id(g) for g in confirmed}
    rest = [g for g in gifts if id(g) not in ids]
    return confirmed, (match_donor(rest, unconfirmed_patterns) if unconfirmed_patterns else [])


def match_committees(gifts, patterns):
    """The gifts whose committee name (normalised) matches one of the regular expressions `patterns`."""
    regs = [re.compile(p) for p in patterns]
    return [g for g in gifts if any(r.search(norm(g.get("committee"))) for r in regs)]


# ---------------------------------------------------------------- reading a source's rows

def socrata_gift(row, form="A"):
    """A gift dict from a row of Oakland's open-data Schedule A (or late-contribution) dataset."""
    first = str(row_field(row, [r"^tran_namf$", r"namf"]) or "").strip()
    last = str(row_field(row, [r"^tran_naml$", r"naml", r"contributor"]) or "").strip()
    return {"committee": str(row_field(row, [r"^filer_naml$", r"filer.?nam", r"committee"]) or "").strip(),
            "donor": ("%s %s" % (first, last)).strip(),
            "amount": to_float(row_field(row, [r"^tran_amt1$", r"amt", r"amount"])),
            "date": str(row_field(row, [r"^tran_date$", r"tran.?date", r"date"]) or "")[:10],
            "filed": str(row_field(row, [r"^rpt_date$", r"rpt.?date", r"report.?date", r"filed"]) or "")[:10],
            "form": form, "filing_id": str(row_field(row, [r"filing.?id"]) or ""),
            "filer_id": str(row_field(row, [r"^filer_id$"]) or ""),
            "tran_id": str(row_field(row, [r"^tran_id$"]) or ""),
            "version": to_float(row_field(row, [r"^report_num$", r"version"]))}


def netfile_gift(row, labels=None):
    """A gift dict from a row of NetFile Connect2's transaction search (field names are matched by pattern)."""
    type_id = row.get("transactionType")
    labels = labels or {}
    try:
        label = labels.get(type_id) or labels.get(int(float(type_id))) or labels.get(str(type_id)) or ""
    except (TypeError, ValueError):
        label = labels.get(type_id) or ""
    form = "L" if "497" in str(label) else "A"
    return {"committee": str(row_field(row, [r"^filerName$", r"filer.?name"]) or "").strip(),
            "donor": str(row_field(row, [r"^name$", r"^entityName$", r"entity.?name", r"contributor"]) or "").strip(),
            "amount": to_float(row_field(row, [r"^amount$", r"amount"])),
            "date": str(row_field(row, [r"^date$", r"tran.?date", r"date"]) or "")[:10],
            "filed": str(row_field(row, [r"filing.?date", r"filed", r"report.?date", r"rpt.?date"]) or "")[:10],
            "form": form, "filing_id": str(row_field(row, [r"filing.?id", r"^filingNid$", r"filing"]) or ""),
            "tran_id": str(row_field(row, [r"^transactionId$", r"^tran.?id$"]) or ""),
            "version": to_float(row_field(row, [r"amend", r"version", r"report.?num"]))}


# ---------------------------------------------------------------- quotes in a transcript

def openpublica_meeting_id(url):
    """The 24-character meeting id at the end of an OpenPublica meeting page address, or ''."""
    m = re.search(r"openpublica\.com/meetings/[^?#]*?-([0-9a-f]{24})/?(?:[?#].*)?$", url or "")
    return m.group(1) if m else ""


def flatten_transcript_json(data):
    """The words of a transcript JSON document as one text, in order: every list of lines (strings, or objects with a
    'text' or 'transcript' value) is joined with spaces; a stray string value under a 'text' or 'transcript' key is taken
    as it is. Returns '' when the document holds no such text. The document's own shape is not documented, so this only
    looks for those keys."""
    parts = []

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key.lower() in ("text", "transcript", "words", "content") and isinstance(value, str):
                    parts.append(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                if isinstance(item, str):
                    parts.append(item)
                else:
                    walk(item)

    walk(data)
    parts = [" ".join(p.split()) for p in parts if p and p.strip()]
    return drop_repeated_text(parts)


def _squash(text):
    return re.sub(r"\s+", "", text)


def drop_repeated_text(parts, long_part=2000):
    """The text of `parts` (a list of already-normalised strings) joined in order, once. A transcript document may carry
    its words twice: as one long string beside the list of lines, or as two identical halves. A long part that equals
    all the other parts together is dropped, and a text made of two or more identical copies is cut to one copy, so a
    passage is read once and its 'how far in' position is measured on one copy."""
    parts = list(parts)
    for i, p in enumerate(parts):
        if len(p) >= long_part and len(parts) > 1:
            rest = _squash("".join(parts[:i] + parts[i + 1:]))
            if rest and _squash(p) == rest:
                del parts[i]
                break
    # The same line list twice: the second half repeats the first.
    for copies in (2, 3, 4):
        if len(parts) >= copies and len(parts) % copies == 0 and len(" ".join(parts)) >= copies * long_part:
            size = len(parts) // copies
            if all(parts[k * size:(k + 1) * size] == parts[:size] for k in range(1, copies)):
                parts = parts[:size]
                break
    text = " ".join(parts)
    # One long string holding its own text twice.
    for copies in (2, 3, 4):
        size, extra = divmod(len(text) - (copies - 1), copies)
        if extra == 0 and size >= long_part:
            first = text[:size]
            if all(text[k * (size + 1):k * (size + 1) + size] == first for k in range(1, copies)):
                return first
    return text


def jsonld_transcript(html):
    """The 'transcript' string of a page's JSON-LD script blocks (the longest one), or ''. strip_markup drops script blocks,
    so a transcript carried only there needs this."""
    best = ""
    for block in re.findall(r"(?is)<script[^>]*application/ld\+json[^>]*>(.*?)</script>", html or ""):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for item in (data if isinstance(data, list) else [data]):
            if isinstance(item, dict) and isinstance(item.get("transcript"), str) and len(item["transcript"]) > len(best):
                best = item["transcript"]
    return " ".join(best.split())


def strip_markup(text):
    """Visible text of an HTML or Markdown page: scripts and tags dropped, entities for quotes and ampersands read."""
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", text or "")
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    for a, b in (("&amp;", "&"), ("&#39;", "'"), ("&rsquo;", "'"), ("&quot;", '"'), ("&nbsp;", " ")):
        t = t.replace(a, b)
    return t


def quote_regex(quote):
    """A regular expression for a quote that ignores case, punctuation and line breaks (machine transcripts are
    broken into lines and carry little punctuation) and nothing else: every word of the quote must be there, in order."""
    words = re.findall(r"[A-Za-z0-9]+", quote or "")
    if not words:
        return None
    return re.compile(r"[\W_]+".join(re.escape(w) for w in words), re.I)


def find_quote(text, quote):
    """(start, end) of the quote in `text`, or None."""
    rx = quote_regex(quote)
    m = rx.search(text or "") if rx else None
    return (m.start(), m.end()) if m else None


def named_near(text, span, names, width=700):
    """The first of `names` found within `width` characters before or after a quote in `text`, else None. A news article
    credits a remark by naming the speaker beside it, so a quote with no such name nearby is not credited to anyone."""
    window = (text or "")[max(0, span[0] - width):span[1] + width]
    for name in names or []:
        if name and re.search(r"(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(name), window, re.I):
            return name
    return None


def quote_context(text, span, width=400):
    """(before, quote, after) with whitespace collapsed, for showing where a quote sits."""
    squash = lambda s: " ".join(s.split())
    return squash(text[max(0, span[0] - width):span[0]]), squash(text[span[0]:span[1]]), squash(text[span[1]:span[1] + width])


def speaker_cues(before, surname):
    """Cue phrases in the text before a quote that name a speaker: 'Councilmember X', 'Supervisor X', 'Mayor X',
    'Vice Mayor X', 'Council Member X', and a label such as '>>dennis rodoni:'. Returns the last three, newest last."""
    rx = re.compile(r"(?:Council ?member|Councilwoman|Supervisor|Vice Mayor|Mayor|President|>>)\s*[:\-]?\s*([A-Z][\w'’-]+(?: [A-Z][\w'’-]+)?)", re.I)
    found = [m.group(0).strip() for m in rx.finditer(before)]
    return found[-3:]


def position_in_text(text, span):
    """How far into the transcript text the quote sits, as a share between 0 and 1 (a rough place in the meeting)."""
    return span[0] / float(max(1, len(text)))


def candidate_passages(text, surname, terms, width=350, limit=3, before=400):
    """Passages where one of `terms` appears within `width` characters after a cue naming `surname`: leads for a
    person to read, never quotes. Returns up to `limit` of (position share, squashed passage, squashed text of the
    `before` characters just ahead of the cue), so a reader can see who was speaking when the cue was said."""
    out = []
    cue = re.compile(r"(?:Council ?member|Supervisor|Mayor|Vice Mayor)\s+%s\b|>>\s*(?:\w+\s+)?%s\b" % (re.escape(surname), re.escape(surname)), re.I)
    term = re.compile("|".join(re.escape(t) for t in terms), re.I) if terms else None
    last_end = -1
    for m in cue.finditer(text or ""):
        if m.start() < last_end:
            continue
        window = text[m.end():m.end() + width]
        if term and term.search(window):
            out.append((m.start() / float(max(1, len(text))), " ".join(text[m.start():m.end() + width].split()),
                        " ".join(text[max(0, m.start() - before):m.start()].split())))
            last_end = m.end() + width
        if len(out) >= limit:
            break
    return out


def shared_words(a, b, stop=frozenset("A AN AND ARE AS AT BE BUT BY FOR FROM HAS HAVE I IN IS IT ITS OF ON OR OUR THAT THE THEIR THERE THIS TO WAS WE WITH WILL YOU YOUR".split())):
    """Words (upper-case, 3+ letters, not stop words) that two texts literally share, sorted. Used to highlight only
    what is literally common to the official's words and the donor's priority."""
    wa = {w for w in norm(a).split() if len(w) >= 3 and w not in stop}
    wb = {w for w in norm(b).split() if len(w) >= 3 and w not in stop}
    return sorted(wa & wb)
