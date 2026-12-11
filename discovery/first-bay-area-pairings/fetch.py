"""Fetch step: pulls the public sources and writes the snapshots under data/ that build.py reads offline.

Run by hand (needs network and `pip install -r requirements-fetch.txt`):  python fetch.py [--skip-transcripts]

Sources, all first-party for San José:
  * efile.sanjoseca.gov bulk export (campaign finance): the city's own Form 460 / 497 rows for 2025 and 2026 as xlsx.
  * sanjose.granicus.com ViewPublisher: the council meeting list with the caption-transcript PDF of each meeting.
  * sanjose.legistar.com: the meeting page and the minutes PDF (start time of the regular session, motions, items).
"""
import csv, datetime, io, json, os, re, subprocess, sys
import openpyxl
import pypdf
from sj_lib import latest_filings, giver_name, parse_turns

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
API = 'https://efile.sanjoseca.gov/api/v1/public/campaign-bulk-export-url?year=%d&most_recent_only=false'
COMMITTEES = {  # the five officials' committees (plus Tordillos, whose funded pair did not complete)
    '1480385': 'Ortiz', '1487288': 'Cohen', '1484291': 'Doan', '1484661': 'Kamei', '1484878': 'Tordillos'}


def curl(url, out=None, timeout=120):
    cmd = ['curl', '-sL', '-m', str(timeout), '-A', UA]
    if out:
        cmd += ['-o', out]
    r = subprocess.run(cmd + [url], capture_output=True)
    return r.stdout


def sheet_rows(path, sheet):
    wb = openpyxl.load_workbook(path, read_only=True)
    ws = wb[sheet]
    it = ws.iter_rows(values_only=True)
    head = [str(h) for h in next(it)]
    for row in it:
        yield {h: ('' if v is None else str(v)) for h, v in zip(head, row)}


def money():
    os.makedirs(DATA, exist_ok=True)
    urls = {}
    all_a, late = [], []
    for year in (2025, 2026):
        url = json.loads(curl(API % year))['data']
        urls[year] = url
        path = '/tmp/sj_%d.xlsx' % year
        curl(url, path)
        all_a += list(sheet_rows(path, 'F460-A-Contribs'))
        wb = openpyxl.load_workbook(path, read_only=True)
        if 'S497' in wb.sheetnames:
            late += list(sheet_rows(path, 'S497'))
    rows = latest_filings(all_a)
    # one line per committee
    comm = {}
    for r in rows:
        c = comm.setdefault(r['Filer_ID'], {'Filer_ID': r['Filer_ID'], 'name': r['Filer_NamL'].strip(), 'cmtte_type': r['Cmtte_Type'], 'rows': 0, 'total': 0.0,
                                            'filings': set(), 'first_receipt': '99999999', 'last_receipt': '', 'last_filed': ''})
        c['rows'] += 1
        c['total'] += float(r['Amount'] or 0)
        c['filings'].add(r['e_filing_id'])
        if r['Rcpt_Date']:
            c['first_receipt'] = min(c['first_receipt'], r['Rcpt_Date'])
            c['last_receipt'] = max(c['last_receipt'], r['Rcpt_Date'])
        c['last_filed'] = max(c['last_filed'], r['Rpt_Date'])
    with open(os.path.join(DATA, 'committees.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['filer_id', 'committee', 'cmtte_type', 'schedule_a_rows', 'schedule_a_total', 'filings_counted', 'first_receipt', 'last_receipt', 'last_filed'])
        for c in sorted(comm.values(), key=lambda c: -c['total']):
            w.writerow([c['Filer_ID'], c['name'], c['cmtte_type'], c['rows'], '%.2f' % c['total'], len(c['filings']), c['first_receipt'], c['last_receipt'], c['last_filed']])
    fields = ['Filer_ID', 'Filer_NamL', 'Tran_ID', 'e_filing_id', 'orig_e_filing_id', 'Report_Num', 'Rpt_Date', 'From_Date', 'Thru_Date', 'Rcpt_Date', 'Amount', 'Entity_Cd',
              'giver', 'Cmte_ID', 'Cmtte_Type']
    with open(os.path.join(DATA, 'gifts.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            if r['Filer_ID'] in COMMITTEES:
                r = dict(r, giver=giver_name(r))
                w.writerow({k: r.get(k, '') for k in fields})
    lf = ['Filer_ID', 'Filer_NamL', 'Form_Type', 'e_filing_id', 'Rpt_Date', 'Enty_NamL', 'Ctrib_Date', 'Amount', 'Cmte_ID', 'Cand_NamL']
    with open(os.path.join(DATA, 'late-contributions.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=lf)
        w.writeheader()
        for r in late:
            w.writerow({k: r.get(k, '') for k in lf})
    json.dump({'retrieved': datetime.date.today().isoformat(), 'export_urls': urls, 'schedule_a_rows_before_amendment_filter': len(all_a),
               'schedule_a_rows_after': len(rows), 'committees': len(comm)}, open(os.path.join(DATA, 'export-info.json'), 'w'), indent=1)


def council_index():
    html = curl('https://sanjose.granicus.com/ViewPublisher.php?view_id=52', timeout=240).decode('utf8', 'ignore')
    out = []
    for r in re.split(r'<tr class="(?:odd|even)[^>]*>', html)[1:]:
        name = re.search(r'id="listItemHighlight"[^>]*scope="row">\s*(.*?)\s*</td>', r, re.S)
        date = re.search(r'</span>(\d\d/\d\d/\d\d)</td>', r)
        clip = re.search(r'clip_id=(\d+)', r)
        tr = re.search(r'<option value="([^"]+)"[^>]*>Transcript</option>', r)
        if name and date and clip and date.group(1).endswith('/26') and name.group(1).startswith('City Council'):
            out.append({'clip': clip.group(1), 'date': date.group(1), 'name': name.group(1), 'transcript': ('https:' + tr.group(1)) if tr else ''})
    with open(os.path.join(DATA, 'council-2026-index.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['clip', 'date', 'name', 'transcript'])
        w.writeheader()
        w.writerows(out)
    return {o['clip']: o for o in out}


def pdf_text(path):
    return '\n'.join((p.extract_text() or '') for p in pypdf.PdfReader(path).pages)


def transcripts(picks, index):
    os.makedirs(os.path.join(DATA, 'transcripts'), exist_ok=True)
    for clip in sorted({p['quote']['clip'] for p in picks}):
        path = '/tmp/sj_tr_%s.pdf' % clip
        curl(index[clip]['transcript'], path)
        turns = parse_turns(pdf_text(path))
        keep = []
        for p in picks:
            q = p['quote']
            if q['clip'] != clip:
                continue
            i = next(i for i, t in enumerate(turns) if t['text'].startswith(q['first_turn']))
            keep.append({'pick': p['id'], 'start_index': i, 'turns': [dict(t, index=j) for j, t in enumerate(turns) if i - 16 <= j <= i + q['turns'] + 3]})
        json.dump({'clip': clip, 'transcript_url': index[clip]['transcript'], 'meeting_date': index[clip]['date'], 'total_turns': len(turns), 'windows': keep},
                  open(os.path.join(DATA, 'transcripts', clip + '.json'), 'w'), indent=1, ensure_ascii=False)


def minutes(picks):
    os.makedirs(os.path.join(DATA, 'minutes'), exist_ok=True)
    for p in picks:
        m = p['meeting']
        path = '/tmp/sj_min_%s.pdf' % m['legistar_event']
        curl(m['minutes_url'], path)
        t = pdf_text(path)
        starts = re.findall(r'\d{1,2}:\d\d\s*[ap]\.m\.\s*[\u2013-]\s*[A-Za-z ]+Session', t)
        item = re.search(r'\n%s\s+' % re.escape(m['agenda_item']), t)
        body = t[item.start(): item.start() + 3600] if item else ''
        present = re.search(r'Regular Session\.\s*Present Councilmembers:[^\n]*(?:\n[^\n]*){0,2}', t)
        json.dump({'event': m['legistar_event'], 'minutes_url': m['minutes_url'], 'session_starts': starts, 'present': present.group(0) if present else '',
                   'item': m['agenda_item'], 'item_text': body}, open(os.path.join(DATA, 'minutes', m['legistar_event'] + '.json'), 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    picks = json.load(open(os.path.join(HERE, 'picks.json')))
    money()
    index = council_index()
    if '--skip-transcripts' not in sys.argv:
        transcripts(picks, index)
        minutes(picks)
