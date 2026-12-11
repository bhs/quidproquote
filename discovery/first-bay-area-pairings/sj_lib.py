"""Helpers shared by fetch.py and build.py: gift de-duplication and San Jose caption-transcript parsing.

Standard library only, so build.py runs in the project's test image.
"""
import re

# ---------------------------------------------------------------- money

def latest_filings(rows):
    """Keep, for each committee and original filing, only the latest amendment.

    `rows` are dicts with Filer_ID, orig_e_filing_id, e_filing_id and Report_Num (strings). Two amendments can carry the
    same Report_Num, so the highest e_filing_id among the highest Report_Num wins. This is what the city's own
    "most recent only" export fails to do when two amendments share a number.
    """
    best = {}
    for r in rows:
        k = (r['Filer_ID'], r['orig_e_filing_id'])
        rank = (int(r['Report_Num']), int(r['e_filing_id']))
        if k not in best or rank > best[k]:
            best[k] = rank
    return [r for r in rows if (int(r['Report_Num']), int(r['e_filing_id'])) == best[(r['Filer_ID'], r['orig_e_filing_id'])]]


def giver_name(r):
    return ' '.join(x for x in (r.get('Ctrib_NamL'), r.get('Ctrib_NamF')) if x).strip()


def fmt_date(yyyymmdd):
    return '%s-%s-%s' % (yyyymmdd[:4], yyyymmdd[4:6], yyyymmdd[6:8]) if yyyymmdd and len(yyyymmdd) == 8 else (yyyymmdd or '')

# ---------------------------------------------------------------- transcripts

LEAD = r"(?:(?:okay|all right|alright|next|and|now|then|go to|we'll go to|let's go to|let me go to|let me turn now to|i'll go to|we will go to|moving to|over to|go ahead|we'll start with|so we'll start with)\s+)*"
TITLE = r"(?:(?:council ?member|councilmember|council member|vice mayor|member|councilman|councilor)\s+)?"


def parse_turns(text):
    """Split caption text into turns that start with '>>'. A turn carries the PDF page it starts on."""
    page = 1
    turns = []
    cur = None
    for ln in text.split('\n'):
        s = ln.strip()
        if re.fullmatch(r'\d{1,3}', s):
            n = int(s)
            if page <= n <= page + 2:
                page = n
            continue
        if s.startswith('>>'):
            cur = {'page': page, 'text': s[2:].strip()}
            turns.append(cur)
        elif cur is not None and s:
            cur['text'] += ' ' + s
    return turns


def is_call_on(text, surname_pattern):
    """True when a short turn is the chair naming the next speaker ("Let's go to Councilmember Ortiz.")."""
    t = re.sub(r"[.,?!]+", " ", text.lower()).strip()
    t = re.sub(r"\s+", " ", t)
    if len(t.split()) > 9:
        return False
    return re.fullmatch(LEAD + TITLE + surname_pattern, t) is not None
