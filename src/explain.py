import re
from .text_index import search

TOPIC = {
    'gross_margin': ['gross margin', 'gross profit'],
    'operating_margin': ['operating income', 'operating margin'],
    'net_margin': ['net income', 'margin'],
    'revenue': ['net sales', 'revenue'],
    'operating_income': ['operating income'],
    'net_income': ['net income'],
    'eps_diluted': ['earnings per share', 'diluted', 'net income'],
    'operating_cash_flow': ['operating activities', 'cash flow',
                            'cash generated'],
}
STRONG = ['primarily due to', 'primarily attributable', 'attributable to',
          'due to', 'driven by', 'as a result of']
WEAK = ['partially offset', 'favorable', 'unfavorable', 'higher',
        'lower', 'increase in', 'decrease in']
UPWORDS = ['increased', 'higher', 'favorable', 'growth']
DOWNWORDS = ['decreased', 'lower', 'unfavorable', 'decline']


def explain(metric, ticker, fy, went_up, as_of=None, n=3):
    """Find sentences in the filings that give a reason for the change.
    The AI search finds passages; simple rules pick the sentences."""
    topics = TOPIC.get(metric, [metric.replace('_', ' ')])
    verb = 'increased' if went_up else 'decreased'
    query = (f'{topics[0]} {verb} in fiscal {fy} compared to '
             f'fiscal {fy - 1} primarily due to')
    hits = search(query, ticker=ticker, as_of=as_of, k=30)
    same = [h for h in hits
            if str(h[1].get('period', ''))[:4] == str(fy)]
    pool = same or hits
    scored, seen = [], set()
    for doc, meta in pool:
        for sent in re.split(r'(?<=[.!?])\s+(?=[A-Z])', doc):
            low = sent.lower()
            t = sum(1 for w in topics if w in low)
            s = sum(1 for w in STRONG if w in low)
            w = sum(1 for x in WEAK if x in low)
            if t == 0 or s + w == 0 or len(sent) < 40 or sent in seen:
                continue
            seen.add(sent)
            dirn = UPWORDS if went_up else DOWNWORDS
            bonus = 1 if any(x in low for x in dirn) else 0
            score = 2 * t + 3 * s + w + bonus
            scored.append((score, dict(
                sentence=sent[:500], ticker=meta['ticker'],
                form=meta['form'], filed=meta['filed'],
                period=meta.get('period', ''))))
    scored.sort(key=lambda x: -x[0])
    return dict(items=[d for _, d in scored[:n]], year_matched=bool(same))
