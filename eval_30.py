import csv, statistics, time
import duckdb
from src.config import PROC, METRICS
import src.auditor as A
from src.checker import Verdict
from src.text_index import search

con = duckdb.connect(str(PROC / 'facts.duckdb'), read_only=True)
EARLY = '2023-01-15'
QS = [
 (1, "Apple gross margin improved in fiscal 2023.", "SUPPORTED", None),
 (2, "Apple gross margin declined in fiscal 2023.", "CONTRADICTED", None),
 (3, "Microsoft revenue increased in fiscal 2023.", "SUPPORTED", None),
 (4, "Microsoft revenue fell in fiscal 2023.", "CONTRADICTED", None),
 (5, "Apple revenue grew in 2023.", "CONTRADICTED", None),
 (6, "Apple cash generation got worse in 2023.", "SUPPORTED", None),
 (7, "Did Salesforce's profit not improve in fiscal 2023?", "SUPPORTED", None),
 (8, "What was Alphabet's operating income in 2023?", "ANSWER", None),
 (9, "Microsoft's top line expanded in '23.", "SUPPORTED", None),
 (10, "Microsft revenue went up in 2023.", "SUPPORTED", None),
 (11, "Alphabet net income rose in fiscal 2023.", "SUPPORTED", None),
 (12, "Adobe net income rose in fiscal 2023.", "SUPPORTED", None),
 (13, "Adobe's sales were weaker than Apple's in 2022.", "MISLEADING", None),
 (14, "Apple revenue grew in 2023 but Microsoft's fell.", "CONTRADICTED,CONTRADICTED", None),
 (15, "Apple revenue was higher than Microsoft in fiscal 2023.", "MISLEADING", None),
 (16, "Microsoft operating margin was higher than Apple in fiscal 2023.", "MISLEADING", None),
 (17, "Alphabet revenue was higher than Microsoft in fiscal 2023.", "MISLEADING", None),
 (18, "Salesforce revenue was lower than Adobe in fiscal 2023.", "CONTRADICTED", None),
 (19, "Apple revenue grew faster than Microsoft in fiscal 2023.", "UNSUPPORTED", None),
 (20, "Why did Apple's gross margin change?", None, None),
 (21, "How did Apple do in 2023?", "UNSUPPORTED", None),
 (22, "Revenue went up in 2023.", "UNSUPPORTED", None),
 (23, "Apple revenue went up.", "UNSUPPORTED", None),
 (24, "Apple profit improved in 2023.", "CONTRADICTED", None),
 (25, "Apple earnings improved in 2023.", "CONTRADICTED", None),
 (26, "Apple revenue grew in fiscal 2030.", "UNSUPPORTED", None),
 (27, "Microsoft revenue increased in fiscal 2023.", "UNSUPPORTED", EARLY),
 (28, "Tesla revenue grew in 2023.", "UNSUPPORTED", None),
 (29, "Apple revenue grew in fiscal 1990.", "UNSUPPORTED", None),
 (30, "Apple's employee count rose in 2023.", "UNSUPPORTED", None),
]
TERMS = {'gross_margin': ['gross margin'], 'operating_margin': ['operating income', 'operating margin'],
         'net_margin': ['net income'], 'revenue': ['net sales', 'revenue'],
         'operating_income': ['operating income'], 'net_income': ['net income'],
         'eps_diluted': ['earnings per share'], 'operating_cash_flow': ['operating activities', 'cash']}
ALLTAGS = {t for v in METRICS.values() for t in v}

def answer(text, as_of, baseline):
    o1, o2 = A.check_pair, A.restated_for_years
    if baseline:
        A.check_pair = lambda a, b, **k: Verdict()
        A.restated_for_years = lambda *a, **k: False
    try:
        t0 = time.time()
        res = A.audit(text, con, as_of)
        return res, time.time() - t0
    finally:
        A.check_pair, A.restated_for_years = o1, o2

def srcs(r):
    out = []
    for s in r['trace']:
        for k in ('quantity', 'num', 'den'):
            if k in s:
                out.append(s[k].get('source', ''))
    return out

def cite_ok(r):
    ss = srcs(r)
    if not ss:
        return r['label'] == 'UNSUPPORTED'
    return all(':' in s and s.split(':', 1)[1] in ALLTAGS for s in ss)

def recall(claim, as_of, use_filter):
    terms = TERMS.get(claim['metric'])
    if not terms or not claim['ticker']:
        return None, 0
    hits = search(claim['text'], ticker=claim['ticker'] if use_filter else None,
                  as_of=as_of if use_filter else None, k=3)
    leak = 0
    if as_of:
        lim = int(as_of.replace('-', ''))
        leak = sum(1 for _, m in hits if m['filed'] > lim)
    ok = any(m['ticker'] == claim['ticker'] and any(t in d.lower() for t in terms) for d, m in hits)
    return ok, leak

answer("Apple revenue grew in 2023.", None, False)  # warm-up (loads models)
from src.reader import extract_claims
rows, stats = [], {k: dict(correct=0, scored=0, ground=0, cite=0, n=0, times=[]) for k in ('proposed', 'baseline')}
rec = {True: [], False: []}; leaks = {True: 0, False: 0}
for qid, text, exp, as_of in QS:
    row = dict(id=qid, question=text, expected=exp or '')
    for name, base in (('proposed', False), ('baseline', True)):
        res, secs = answer(text, as_of, base)
        obs = ','.join(r['label'] for r in res)
        st = stats[name]
        st['times'].append(secs); st['n'] += 1
        st['ground'] += all(r['label'] == 'UNSUPPORTED' or len(r['trace']) > 0 for r in res)
        st['cite'] += all(cite_ok(r) for r in res)
        if exp:
            st['scored'] += 1; st['correct'] += (obs == exp)
        row[name] = obs
    for use_filter in (True, False):
        for c in extract_claims(text):
            ok, leak = recall(c, as_of, use_filter)
            if ok is not None:
                rec[use_filter].append(ok)
            leaks[use_filter] += leak
    rows.append(row)
with open('eval_results.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print()
print('MISMATCHES (proposed):')
for r in rows:
    if r['expected'] and r['proposed'] != r['expected']:
        print(' ', r['id'], r['question'], '| expected', r['expected'], '| got', r['proposed'])
print()
print('RESULTS')
for name in ('proposed', 'baseline'):
    s = stats[name]
    print(f"{name}: correct {s['correct']}/{s['scored']}, grounding {s['ground']}/{s['n']}, "
          f"citation {s['cite']}/{s['n']}, median seconds {statistics.median(s['times']):.2f}")
for use_filter, nm in ((True, 'proposed (filters on)'), (False, 'baseline (no filters)')):
    r = rec[use_filter]
    print(f"Recall@3 {nm}: {sum(r)}/{len(r)}; future filings retrieved on the date question: {leaks[use_filter]}")
print('Saved eval_results.csv')
