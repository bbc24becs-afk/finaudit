from datetime import timedelta
import pandas as pd
from .checker import check_pair

MUTATIONS = {
    'unit': lambda q: q.model_copy(update={'unit': 'INR'}),
    'scale': lambda q: q.model_copy(update={'scale': 3}),
    'basis': lambda q: q.model_copy(update={'basis': 'non-GAAP'}),
    'status': lambda q: q.model_copy(update={'status': 'restated'}),
    'period': lambda q: q.model_copy(update={
        'period_start': q.period_start + timedelta(days=92),
        'period_end': q.period_end + timedelta(days=92)}),
}


def naive_baseline(a, b):
    """A plain approach: it only looks at the numbers, never at labels. Never flags."""
    return False


def run(pairs, baseline=naive_baseline):
    rows = []
    for a, b in pairs:
        rows.append(dict(mutation='none',
                         finaudit=check_pair(a, b).level != 'COMPARABLE',
                         baseline=baseline(a, b)))
        for name, fn in MUTATIONS.items():
            bad = fn(b)
            rows.append(dict(mutation=name,
                             finaudit=check_pair(a, bad).level != 'COMPARABLE',
                             baseline=baseline(a, bad)))
    return pd.DataFrame(rows).groupby('mutation')[['finaudit', 'baseline']].mean()