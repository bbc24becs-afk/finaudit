import re
from .config import METRICS
from .facts import get_quantity, restated_for_years
from .checker import margin, check_pair
from .models import Trace
from .reader import extract_claims  # the flexible reader (also used by the app)

# margin metrics are a top line divided by revenue
MARGINS = {'gross_margin': 'gross_profit',
           'operating_margin': 'operating_income',
           'net_margin': 'net_income'}

GROWTH_WORDS = r'\b(faster|slower|growth|growing)\b'


def fmt(metric, v):
    if metric in MARGINS:
        return f'{v:.2%}'
    if metric == 'eps_diluted':
        return f'${v:.2f}'
    return f'${v / 1e9:,.2f} billion'


def base_quantity(con, t, metric, fy, as_of):
    return get_quantity(con, t, MARGINS.get(metric, metric), fy, as_of)


def metric_value(con, t, metric, fy, as_of, trace):
    if metric in MARGINS:
        num = get_quantity(con, t, MARGINS[metric], fy, as_of)
        den = get_quantity(con, t, 'revenue', fy, as_of)
        if num is None or den is None:
            return None
        value, verdict = margin(num, den, trace)
        return value
    q = get_quantity(con, t, metric, fy, as_of)
    if q is None:
        return None
    trace.steps.append({'op': 'lookup',
                        'quantity': q.model_dump(mode='json'),
                        'result': q.value})
    return q.value


def audit_lookup(con, c, as_of, trace):
    """A question such as 'What was Apple's revenue in 2023?'"""
    parts, vals = [], []
    for t in [c['ticker']] + ([c['other']] if c['other'] else []):
        v = metric_value(con, t, c['metric'], c['fy'], as_of, trace)
        if v is None:
            return dict(claim=c['text'], label='UNSUPPORTED',
                        reason=f'{t}: number not found in the filings',
                        trace=trace.steps)
        parts.append(f"{t} {c['metric']} FY{c['fy']}: {fmt(c['metric'], v)}")
        vals.append((t, v))
    out = dict(claim=c['text'], label='ANSWER',
               reason=' | '.join(parts), trace=trace.steps)
    if len(vals) == 2:
        qa = base_quantity(con, vals[0][0], c['metric'], c['fy'], as_of)
        qb = base_quantity(con, vals[1][0], c['metric'], c['fy'], as_of)
        v = check_pair(qa, qb)
        out['fixes'] = v.fixes
        if v.level != 'COMPARABLE':
            out['reason'] += ' | Fairness check ' + v.level + ': '
            out['reason'] += '; '.join(v.reasons)
        out['pair'] = (vals[0][0], vals[1][0], vals[0][1], vals[1][1])
    return out


def audit_compare(con, c, as_of, trace):
    a, b, metric, fy = c['ticker'], c['other'], c['metric'], c['fy']
    va = metric_value(con, a, metric, fy, as_of, trace)
    vb = metric_value(con, b, metric, fy, as_of, trace)
    if va is None or vb is None:
        return dict(claim=c['text'], label='UNSUPPORTED',
                    reason='Number not found in the filings',
                    trace=trace.steps)
    qa = base_quantity(con, a, metric, fy, as_of)
    qb = base_quantity(con, b, metric, fy, as_of)
    v = check_pair(qa, qb)  # the fairness checker
    actual = 'up' if va > vb else 'down' if va < vb else 'level'
    label = 'SUPPORTED' if actual == c['direction'] else 'CONTRADICTED'
    reason = (f'{metric} FY{fy}: {a} {fmt(metric, va)} vs '
              f'{b} {fmt(metric, vb)}')
    trace.steps.append({'op': 'compare', 'a': a, 'b': b,
                        'a_value': va, 'b_value': vb,
                        'result': actual, 'fairness': v.level})
    if v.level == 'BLOCKED':
        label = 'UNSUPPORTED'
    if v.level != 'COMPARABLE':
        reason += ' | Fairness check ' + v.level + ': '
        reason += '; '.join(v.reasons)
        if label == 'SUPPORTED':
            label = 'MISLEADING'
    return dict(claim=c['text'], label=label, reason=reason,
                trace=trace.steps, pair=(a, b, va, vb),
                fairness=v.level, fixes=v.fixes)


def audit_claim(con, c, as_of=None):
    trace = Trace()
    need = ['ticker', 'metric', 'fy']
    if c['intent'] == 'claim':
        need.append('direction')
    missing = [k for k in need if c[k] is None]
    if missing:
        names = {'ticker': 'company', 'metric': 'metric', 'fy': 'year',
                 'direction': 'direction (up or down)'}
        return dict(claim=c['text'], label='UNSUPPORTED',
                    reason='Could not understand: ' +
                           ', '.join(names[m] for m in missing) +
                           '. Try naming the company, metric and year.',
                    trace=[])
    t, metric, fy = c['ticker'], c['metric'], c['fy']
    if c['intent'] == 'lookup':
        return audit_lookup(con, c, as_of, trace)
    if c['other']:
        if re.search(GROWTH_WORDS, c['text'].lower()):
            return dict(claim=c['text'], label='UNSUPPORTED',
                        reason='Comparing growth between companies is '
                               'not supported yet. Try "higher than".',
                        trace=[])
        return audit_compare(con, c, as_of, trace)
    cur = metric_value(con, t, metric, fy, as_of, trace)
    prev = metric_value(con, t, metric, fy - 1, as_of, trace)
    if cur is None or prev is None:
        return dict(claim=c['text'], label='UNSUPPORTED',
                    reason='Number not found in the filings',
                    trace=trace.steps)
    actual = 'up' if cur > prev else 'down' if cur < prev else 'level'
    label = 'SUPPORTED' if actual == c['direction'] else 'CONTRADICTED'
    reason = (f'{metric}: {fmt(metric, prev)} -> {fmt(metric, cur)} '
              f'({actual})')
    # a supported claim can still mislead if a figure was restated
    if metric in MARGINS:
        tags = METRICS[MARGINS[metric]] + METRICS['revenue']
    else:
        tags = METRICS.get(metric, [])
    if label == 'SUPPORTED':
        for tag in tags:
            if restated_for_years(con, t, tag, [fy, fy - 1]):
                label = 'MISLEADING'
                reason += ' | a figure for these years was restated by more than 0.5%'
                break
    return dict(claim=c['text'], label=label, reason=reason,
                trace=trace.steps, cur=cur, prev=prev)


def audit(text, con, as_of=None):
    return [audit_claim(con, c, as_of) for c in extract_claims(text)]