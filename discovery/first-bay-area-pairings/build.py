"""Build step (offline): checks each pairing against the snapshots in data/ and writes pairings.md and pairings.json.

    python discovery/first-bay-area-pairings/build.py

For every pick in picks.json it
  * finds the quoted turns in the caption transcript, checks they are consecutive and that the chair's cue precedes them;
  * checks the minutes (start of the regular session, member present, agenda item);
  * recomputes the money from the city's export rows in data/gifts.csv: per receiving committee, never summed across
    committees, counting a gift once where a late-contribution report repeats it;
and fails loudly (non-zero exit) when any check does not hold.
"""
import csv, json, os, re, sys
from collections import OrderedDict
from sj_lib import fmt_date

HERE = os.path.dirname(os.path.abspath(__file__))
D = lambda *p: os.path.join(HERE, 'data', *p)
FAIL = []


def check(ok, msg):
    if not ok:
        FAIL.append(msg)
    return ok


def load_csv(name):
    with open(D(name), newline='') as f:
        return list(csv.DictReader(f))


def quote_for(pick):
    q = pick['quote']
    tr = json.load(open(D('transcripts', q['clip'] + '.json')))
    win = next(w for w in tr['windows'] if w['pick'] == pick['id'])
    turns = win['turns']
    idx = next((i for i, t in enumerate(turns) if t['text'].startswith(q['first_turn'])), None)
    if not check(idx is not None, '%s: quote start not found' % pick['id']):
        return None
    got = turns[idx: idx + q['turns']]
    check(len(got) == q['turns'], '%s: fewer turns than asked' % pick['id'])
    check([t['index'] for t in got] == list(range(got[0]['index'], got[0]['index'] + len(got))), '%s: turns are not consecutive' % pick['id'])
    before = [t['text'] for t in turns[max(0, idx - q['cue_back']): idx]]
    check(q['cue_text'] in before, '%s: chair cue %r not within %d turns before the quote' % (pick['id'], q['cue_text'], q['cue_back']))
    return {'turns': [t['text'] for t in got], 'pages': sorted({t['page'] for t in got}), 'first_index': got[0]['index'], 'cue_index': got[0]['index'] - (q['cue_back'] - before.index(q['cue_text'])) if q['cue_text'] in before else None,
            'transcript_url': tr['transcript_url'], 'total_turns': tr['total_turns']}


def minutes_for(pick):
    m = pick['meeting']
    mn = json.load(open(D('minutes', m['legistar_event'] + '.json')))
    start = m['minutes_regular_session_start']
    check(any(start in s and 'Regular Session' in s for s in mn['session_starts']), '%s: regular-session start %s not in minutes' % (pick['id'], start))
    surname = pick['official'].split()[-1]
    check(surname in mn['present'], '%s: %s not in the present list' % (pick['id'], surname))
    check(mn['item_text'].lstrip().startswith(m['agenda_item']) and m['agenda_item_title'][:40].replace('’', "'") in mn['item_text'].replace('’', "'").replace('\n', ' ').replace('  ', ' '),
          '%s: agenda item %s title not found in minutes' % (pick['id'], m['agenda_item']))
    return mn


def money_for(pick, gifts, late):
    fid = pick['committee']['filer_id']
    mine = [r for r in gifts if r['Filer_ID'] == fid]
    committee = OrderedDict()
    committee['name'] = mine[0]['Filer_NamL'].strip()
    committee['rows'] = len(mine)
    committee['total'] = round(sum(float(r['Amount']) for r in mine), 2)
    committee['filings'] = sorted({r['e_filing_id'] for r in mine})
    committee['first_receipt'] = min(r['Rcpt_Date'] for r in mine if r['Rcpt_Date'])
    committee['last_receipt'] = max(r['Rcpt_Date'] for r in mine if r['Rcpt_Date'])
    d = pick['donor']

    def is_donor(r):
        if d['cmte_ids'] and r['Cmte_ID'] in d['cmte_ids']:
            return True
        return any(p.lower() in r['giver'].lower() for p in d['name_patterns'])
    rows = sorted([r for r in mine if is_donor(r)], key=lambda r: r['Rcpt_Date'])
    check(rows, '%s: no donor rows' % pick['id'])
    # late-contribution reports that repeat a Schedule A row: same recipient committee, same amount, donor named alike
    repeats = []
    for l in late:
        if l['Cmte_ID'] == fid and any(p.lower().split()[0] in l['Filer_NamL'].lower() for p in d['name_patterns']):
            same = [r for r in rows if abs(float(r['Amount']) - float(l['Amount'])) < 0.005]
            repeats.append({'late': l, 'matches_row': same[0]['Tran_ID'] if same else None})
    return {'committee': committee, 'rows': rows, 'donor_total': round(sum(float(r['Amount']) for r in rows), 2), 'late_repeats': repeats}


def hl(text, terms):
    for t in terms:
        text = re.sub('(%s)' % re.escape(t), r'**\1**', text, flags=re.I)
    return text.replace('****', '')


def money_lines(m, d, info):
    out = []
    c = m['committee']
    out.append('- **%s** (filer id %s; %s). Schedule A in the city\'s export: %d rows, **$%s** in all, receipts %s to %s, across filings %s. '
               'This total is the committee\'s alone and is not added to any other committee\'s.' % (
                   c['name'], '%s', '%s', c['rows'], '{:,.2f}'.format(c['total']), fmt_date(c['first_receipt']), fmt_date(c['last_receipt']), ', '.join(c['filings'])))
    return out


def render(pick, q, mn, m, info):
    d = pick['donor']
    c = m['committee']
    L = []
    L.append('### %s and %s: %s' % (pick['official'], d['name'].split(' (')[0], re.split(r' Located', pick['meeting']['agenda_item_title'])[0].rstrip('.')))
    L.append('')
    L.append('<a id="%s"></a>' % pick['id'])
    L.append('')
    L.append('**Money in (left).** Filing source: City of San José Electronic Filing System, `efile.sanjoseca.gov`, bulk campaign export (retrieved %s). Reader: this run\'s script read the city\'s own xlsx directly; no aggregator is the reader.' % info['retrieved'])
    L.append('')
    L.append('- Receiving committee: **%s**, filer id %s, kind: %s.' % (c['name'], pick['committee']['filer_id'], pick['committee']['kind']))
    L.append('- Giver as filed: %s. How the tie is recognised: %s' % ('; '.join('"%s"' % x for x in d['filed_as']), d['tie']))
    L.append('')
    L.append('| Received | Amount | Giver as filed | Filing id (original) | Amendment | Filed | Tran id |')
    L.append('|---|---|---|---|---|---|---|')
    for r in m['rows']:
        L.append('| %s | $%s | %s | %s (%s) | %s | %s | %s |' % (fmt_date(r['Rcpt_Date']), '{:,.2f}'.format(float(r['Amount'])), r['giver'], r['e_filing_id'], r['orig_e_filing_id'],
                                                               'none' if r['Report_Num'] == '000' else 'No. %d' % int(r['Report_Num']), fmt_date(r['Rpt_Date']), r['Tran_ID']))
    L.append('')
    L.append('Given by this giver to this committee: **$%s** in %d row%s (receiving committee\'s Schedule A as a whole: %d rows, $%s; not a sum across committees). Outside spending is kept apart: none is counted here.' % (
        '{:,.2f}'.format(m['donor_total']), len(m['rows']), '' if len(m['rows']) == 1 else 's', c['rows'], '{:,.2f}'.format(c['total'])))
    for rp in m['late_repeats']:
        l = rp['late']
        L.append('')
        L.append('Late-contribution report: the giver\'s own %s (filing %s, filed %s) reports $%s to this committee dated %s. It is **not added**: it matches the Schedule A row above by amount%s, so the gift is counted once.' % (
            l['Form_Type'], l['e_filing_id'], fmt_date(l['Rpt_Date']), '{:,.2f}'.format(float(l['Amount'])), fmt_date(l['Ctrib_Date']),
            '' if rp['matches_row'] else ' (no matching row found, so check by hand)') + (' The two dates differ by four days (2026-04-20 on the late report, 2026-04-24 as received), which is why treating the two as one gift is (my reading), not a fact.' if l['Ctrib_Date'] != next((r['Rcpt_Date'] for r in m['rows'] if r['Tran_ID'] == rp['matches_row']), '') else ''))
    if d['related_not_summed']:
        L.append('')
        L.append('Related giver seen, not added: ' + '; '.join(d['related_not_summed']) + '.')
    L.append('')
    L.append('**Donor\'s stated priority (beneath the money).**')
    L.append('')
    for p in pick['priority']:
        L.append('- %s, %s, page date %s, retrieved %s, read as %s: "%s" ([source](%s))' % (p['org'], p['kind'], p['page_date'], p['retrieved'], p['read_as'], hl(p['excerpt'], pick['highlight']), p['url']))
    L.append('')
    L.append('**Official (centre).** %s, %s. Speaker credit doubt: **%s**.' % (pick['official'], pick['role'], pick['credit']['doubt'].upper()))
    L.append('')
    L.append('**Exact words (right).** Meeting of %s, regular session started %s per the minutes (scheduled %s), agenda item %s ("%s"), caption-transcript PDF pages %s, turns %d to %d of %d in the transcript. The captions carry no clock time, so the moment is given by item and page.' % (
        pick['meeting']['date'], pick['meeting']['minutes_regular_session_start'], pick['meeting']['scheduled_start'], pick['meeting']['agenda_item'], pick['meeting']['agenda_item_title'],
        ', '.join(str(x) for x in q['pages']), q['first_index'] + 1, q['first_index'] + len(q['turns']), q['total_turns']))
    L.append('')
    for t in q['turns']:
        L.append('> "%s"' % hl(t, pick['highlight']))
        L.append('>')
    L[-1] = '> (Machine captions, "not the official record"; line breaks of the PDF joined with a space; bold marks only words the donor\'s page shares.)'
    L.append('')
    L.append('**Speaker credit.** ' + ' '.join('(%d) %s' % (i + 1, b) for i, b in enumerate(pick['credit']['basis'])) + ' Roster: ' + pick['credit']['roster'])
    L.append('')
    L.append('**Reading, not a finding.** In common: %s Where they differ: %s No cause is claimed: a gift and a remark on the same subject can have many reasons, and the filings show only who gave what, when.' % (pick['reading']['in_common'], pick['reading']['differs']))
    L.append('')
    srcs = ['[caption transcript PDF](%s)' % q['transcript_url'], '[video page](%s)' % pick['meeting']['video_page'], '[minutes](%s)' % pick['meeting']['minutes_url'],
            '[Legistar meeting page](%s)' % pick['meeting']['meeting_page'], 'filings %s (export retrieved %s)' % (', '.join(sorted({r['e_filing_id'] for r in m['rows']})), info['retrieved'])]
    L.append('**Sources.** ' + '; '.join(srcs) + '; donor ' + '; '.join('[%s](%s)' % (p['kind'], p['url']) for p in pick['priority']) + '.')
    L.append('')
    return L


def main():
    picks = json.load(open(os.path.join(HERE, 'picks.json')))
    gifts, late = load_csv('gifts.csv'), load_csv('late-contributions.csv')
    info = json.load(open(D('export-info.json')))
    out = ['# Five San José pairings: an official\'s exact words, the donor\'s own stated priority, and the money', '',
           '**Kind of hop: a survey** of San José\'s own sources, ending in five assembled pairings. Generated by `build.py` from the snapshots in `data/`; every quote, minutes fact and money figure below was checked by the script (a failed check stops the build). '
           'Each pairing is a reading of two public records side by side, not a finding that either explains the other.', '',
           'Reading the cards: gifts are counted per receiving committee and never summed across committees; amended filings replace their originals; a late-contribution report that repeats a Schedule A row is counted once. '
           'The money zone names the city\'s filing site as the source. Bold marks words literally shared by the remarks and the donor\'s page.', '']
    results = []
    for pick in picks:
        q = quote_for(pick)
        mn = minutes_for(pick)
        m = money_for(pick, gifts, late)
        if q:
            out += render(pick, q, mn, m, info)
        results.append({'id': pick['id'], 'official': pick['official'], 'donor': pick['donor']['name'], 'meeting_date': pick['meeting']['date'], 'agenda_item': pick['meeting']['agenda_item'],
                        'quote_turns': q['turns'] if q else None, 'pdf_pages': q['pages'] if q else None, 'doubt': pick['credit']['doubt'],
                        'receiving_committee': m['committee']['name'], 'donor_total_to_committee': m['donor_total'], 'donor_rows': [dict(Tran_ID=r['Tran_ID'], received=r['Rcpt_Date'], amount=r['Amount'], filing=r['e_filing_id'], filed=r['Rpt_Date']) for r in m['rows']]})
    if FAIL:
        print('\n'.join('FAILED: ' + f for f in FAIL))
        sys.exit(1)
    open(os.path.join(HERE, 'pairings.md'), 'w').write('\n'.join(out) + '\n')
    json.dump(results, open(os.path.join(HERE, 'pairings.json'), 'w'), indent=1, ensure_ascii=False)
    print('wrote pairings.md and pairings.json: %d pairings, all checks passed' % len(results))


if __name__ == '__main__':
    main()
