"""Method script: list what a named council member said after the chair's call-on, filtered by keywords.

    python find_remarks.py TEXT_DIR "keyword|regex" Ortiz Cohen

TEXT_DIR holds one extracted caption transcript per meeting as <clip>.txt (pypdf text of the Granicus PDF; fetch.py shows
the extraction). Prints meeting clip, PDF page and the opening of each matching remark. A person then reads the turns
around the hit: the output is a lead list, and the speaker is only as certain as the chair's cue.
"""
import glob, os, re, sys
from sj_lib import parse_turns, is_call_on

# Surname patterns include the spellings the machine captions produced for the names read in this run.
SURNAMES = {'Ortiz': r'ortiz', 'Cohen': r'cohen', 'Doan': r'(?:doan|dewan|duong|doyen)', 'Kamei': r'kamei', 'Tordillos': r'tordillos',
            'Campos': r'campos', 'Candelas': r'candelas', 'Mulcahy': r'mulcahy', 'Casey': r'casey', 'Foley': r'foley'}


def remarks(path, who, span=40):
    turns = parse_turns(open(path).read())
    for i, t in enumerate(turns):
        if any(is_call_on(t['text'], SURNAMES[w]) for w in who):
            seg = []
            for j in range(i + 1, min(i + span, len(turns))):
                if any(is_call_on(turns[j]['text'], p) for p in SURNAMES.values()):
                    break
                seg.append(turns[j])
            yield i, t, seg


if __name__ == '__main__':
    d, pat, who = sys.argv[1], re.compile(sys.argv[2], re.I), sys.argv[3:]
    for f in sorted(glob.glob(os.path.join(d, '*.txt'))):
        for i, cue, seg in remarks(f, who):
            for t in seg:
                if pat.search(t['text']):
                    print('%s p%d cue=%r: %s' % (os.path.basename(f)[:-4], t['page'], cue['text'], t['text'][:200]))
                    break
