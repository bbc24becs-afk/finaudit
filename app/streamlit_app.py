import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st
from src.config import PROC, ROOT, COMPANIES
from src.auditor import audit, extract_claims
from src.facts import get_quantity
from src.checker import check_pair, margin
from src.models import Trace
from src.text_index import search
from src.explain import explain
from src.redflags import run_red_flags
from src.generate import generate_explanation
from src.trace import export_notebook

st.set_page_config(page_title='FinAudit', layout='wide')
con = duckdb.connect(str(PROC / 'facts.duckdb'), read_only=True)


def sources_of(trace):
    out = []
    for s in trace:
        for key in ('quantity', 'num', 'den'):
            if key in s and s[key].get('source'):
                out.append(s[key]['source'])
    return sorted(set(out))


def build_brief(results, as_of):
    lines = ['# FinAudit analytical brief', '',
             'Filings used: ' + (f'only those filed on or before {as_of}'
                                 if as_of else 'latest available'), '']
    for i, r in enumerate(results, 1):
        lines += [f'## {i}. {r["label"]}', '',
                  f'**Claim:** {r["claim"]}', '',
                  f'**Reason:** {r["reason"]}', '']
        srcs = sources_of(r['trace'])
        if srcs:
            lines.append('**Sources (SEC accession : tag):**')
            lines += ['- ' + s for s in srcs]
            lines.append('')
    lines.append('All calculations were done in code and can be replayed '
                 'with the replay notebook.')
    return chr(10).join(lines)


st.title('FinAudit: fact-check claims against filings')
st.caption('Companies: Apple, Microsoft, Alphabet, Salesforce, Adobe. '
           'Numbers come from SEC filings; all maths is done in code, '
           'every comparison passes a fairness checker, and an AI search '
           'finds evidence in the filings.')

tab1, tab2, tab3 = st.tabs(['Claim Auditor', 'Compare companies',
                            'Red Flag Hunter'])

# ---------------- Tab 1: Claim Auditor ----------------
with tab1:
    claim = st.text_area(
        'Paste a claim or ask a question, in your own words',
        'Apple gross margin improved in fiscal 2023.')
    use_date = st.checkbox('Time Machine: answer as of a past date')
    as_of = str(st.date_input('As of')) if use_date else None

    if st.button('Audit') and claim:
        for k in [k for k in st.session_state if k.startswith('gen_')]:
            del st.session_state[k]
        st.session_state['audit'] = dict(
            results=audit(claim, con, as_of),
            claims=extract_claims(claim), as_of=as_of)

    saved = st.session_state.get('audit')
    if saved:
        results, claims = saved['results'], saved['claims']
        s_asof = saved['as_of']
        rows = []
        for r, c in zip(results, claims):
            st.subheader(f"{r['label']}: {r['claim']}")
            st.write(r['reason'])
            if 'cur' in r:
                fig = px.bar(x=['previous year', 'this year'],
                             y=[r['prev'], r['cur']])
                st.plotly_chart(fig, use_container_width=True)
            if 'pair' in r:
                a, b, va, vb = r['pair']
                st.plotly_chart(px.bar(x=[a, b], y=[va, vb]),
                                use_container_width=True)
            for fix in r.get('fixes', []):
                st.info('Suggested fix: ' + fix)
            with st.expander('Calculation trace and sources'):
                st.json(r['trace'])
            if 'cur' in r and c['ticker']:
                with st.expander('Why did it change? (AI search)'):
                    res = explain(c['metric'], c['ticker'], c['fy'],
                                  r['cur'] > r['prev'], s_asof)
                    if not res['items']:
                        st.write('No explanation found in the filings.')
                    elif not res['year_matched']:
                        st.caption('No passage from that fiscal year was '
                                   'found; showing the closest matches.')
                    for it in res['items']:
                        st.caption(f"{it['ticker']} {it['form']} "
                                   f"filed {it['filed']}")
                        st.write(it['sentence'])
            if c['ticker']:
                gk = f'gen_{len(rows)}'
                if st.button('Generate explanation (AI)', key=gk):
                    with st.spinner('The language model is writing (about 30 seconds)...'):
                        st.session_state[gk + '_out'] = generate_explanation(c, r, s_asof)
                g = st.session_state.get(gk + '_out')
                if g:
                    st.write(g['text'])
                    if g['grounded']:
                        st.caption(f"Grounding check passed (no numbers invented). {g['seconds']:.0f} s")
                    else:
                        st.warning('Grounding check FAILED: the model wrote numbers ' + ', '.join(g['bad_numbers']))
            if c['ticker']:
                with st.expander('Evidence from the filings (AI search)'):
                    hits = search(c['text'], ticker=c['ticker'],
                                  as_of=s_asof, k=3)
                    if not hits:
                        st.write('No filings found for this company '
                                 'before that date.')
                    for doc, meta in hits:
                        st.caption(f"{meta['ticker']} {meta['form']} "
                                   f"filed {meta['filed']}")
                        st.write(doc[:600])
            rows.append(dict(claim=r['claim'], label=r['label'],
                             reason=r['reason']))

        df = pd.DataFrame(rows)
        df.to_csv(PROC / 'verdicts.csv', index=False)
        nb_path = ROOT / 'notebooks' / 'replay.ipynb'
        export_notebook(results, str(nb_path))
        st.divider()
        d1, d2, d3 = st.columns(3)
        d1.download_button('Download verdicts (CSV)',
                           df.to_csv(index=False), 'verdicts.csv',
                           'text/csv')
        d2.download_button('Download replay notebook',
                           nb_path.read_bytes(), 'replay.ipynb',
                           'application/x-ipynb+json')
        d3.download_button('Download analytical brief',
                           build_brief(results, s_asof),
                           'finaudit_brief.md', 'text/markdown')

# ---------------- Tab 2: Compare companies ----------------
with tab2:
    st.write('Pick two companies and check whether comparing them is fair.')
    c1, c2, c3, c4 = st.columns(4)
    t1 = c1.selectbox('Company A', list(COMPANIES), index=0)
    t2 = c2.selectbox('Company B', list(COMPANIES), index=1)
    metric = c3.selectbox('Metric', ['revenue', 'gross_profit',
                                     'operating_income', 'net_income',
                                     'gross_margin', 'operating_margin'])
    fy = int(c4.number_input('Fiscal year', min_value=2012,
                             max_value=2026, value=2023, step=1))

    if st.button('Compare'):
        base = {'gross_margin': 'gross_profit',
                'operating_margin': 'operating_income'}.get(metric, metric)
        a = get_quantity(con, t1, base, fy)
        b = get_quantity(con, t2, base, fy)
        if a is None or b is None:
            st.error('One of the numbers was not found in the filings.')
        else:
            v = check_pair(a, b)
            if v.level == 'COMPARABLE':
                st.success('COMPARABLE: this is a fair comparison.')
            elif v.level == 'BLOCKED':
                st.error('BLOCKED: this comparison is not valid.')
            else:
                st.warning(v.level + ': compare with care.')
            for reason in v.reasons:
                st.write('Reason: ' + reason)
            for fix in v.fixes:
                st.write('Suggested fix: ' + fix)

            trace = Trace()
            values = {}
            for t, q in ((t1, a), (t2, b)):
                if metric in ('gross_margin', 'operating_margin'):
                    den = get_quantity(con, t, 'revenue', fy)
                    values[t], _ = (margin(q, den, trace) if den
                                    else (None, None))
                else:
                    values[t] = q.value

            table = pd.DataFrame([
                dict(company=t1, value=values[t1],
                     period_start=a.period_start,
                     period_end=a.period_end, source=a.source),
                dict(company=t2, value=values[t2],
                     period_start=b.period_start,
                     period_end=b.period_end, source=b.source)])
            st.dataframe(table, use_container_width=True)
            if None not in values.values():
                st.plotly_chart(px.bar(x=[t1, t2],
                                       y=[values[t1], values[t2]]),
                                use_container_width=True)
            with st.expander('Calculation trace'):
                st.json(trace.steps)

# ---------------- Tab 3: Red Flag Hunter ----------------
with tab3:
    st.write('Simple warning signs worth a closer look. A flag is not '
             'proof of a problem.')
    r1, r2 = st.columns(2)
    rt = r1.selectbox('Company', list(COMPANIES), key='rf_company')
    rfy = int(r2.number_input('Fiscal year', min_value=2012,
                              max_value=2026, value=2023, step=1,
                              key='rf_year'))
    rf_use = st.checkbox('Time Machine: as of a past date', key='rf_tm')
    rf_asof = (str(st.date_input('As of', key='rf_date'))
               if rf_use else None)
    if st.button('Run red-flag checks'):
        for chk in run_red_flags(con, rt, rfy, rf_asof):
            line = f"{chk['check']}: {chk['detail']}"
            if chk['status'] == 'FLAG':
                st.error('FLAG | ' + line)
            elif chk['status'] == 'OK':
                st.success('OK | ' + line)
            else:
                st.info('NO DATA | ' + line)
            if chk.get('sources'):
                with st.expander('Sources'):
                    st.write(chk['sources'])
