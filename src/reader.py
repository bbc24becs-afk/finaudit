import re
import difflib
import numpy as np

ALIASES = {
    'AAPL': ['apple', 'aapl'],
    'MSFT': ['microsoft', 'msft'],
    'GOOGL': ['alphabet', 'google', 'googl'],
    'CRM': ['salesforce', 'crm'],
    'ADBE': ['adobe', 'adbe'],
}
FLAT = {a: t for t, al in ALIASES.items() for a in al}

METRIC_PHRASES = {
    'gross_margin': ['gross margin', 'gross profit margin', 'gross margins'],
    'operating_margin': ['operating margin', 'operating profit margin',
                         'operating margins', 'operating profitability'],
    'net_margin': ['net margin', 'net profit margin', 'profit margin',
                   'profit margins', 'net margins'],
    'operating_cash_flow': ['operating cash flow', 'cash flow',
                            'cash from operations', 'cash generation',
                            'cash flows', 'operating cash'],
    'operating_income': ['operating income', 'operating profit',
                         'profit from operations', 'operating earnings'],
    'net_income': ['net income', 'net profit', 'profit', 'profits',
                   'earnings', 'income', 'bottom line', 'net earnings'],
    'eps_diluted': ['earnings per share', 'eps', 'diluted eps',
                    'profit per share', 'income per share'],
    'revenue': ['revenue', 'revenues', 'sales', 'net sales', 'turnover',
                'top line', 'total sales'],
}

UP_RE = (r"\b(improv\w*|increas\w*|rise|rises|rose|risen|rising|grew|"
         r"grow\w*|gain\w*|climb\w*|surg\w*|jump\w*|expand\w*|boost\w*|"
         r"higher|greater|larger|bigger|above|exceed\w*|outperform\w*|"
         r"up|stronger|better|accelerat\w*|rebound\w*)\b")
DOWN_RE = (r"\b(declin\w*|decreas\w*|fell|fall|falls|falling|drop\w*|"
           r"shrank|shrink\w*|slip\w*|slid\w*|lower|smaller|below|weak\w*|"
           r"worse\w*|dip\w*|slump\w*|plung\w*|contract\w*|down|reduc\w*|"
           r"sank|sink\w*|lagg\w*|trail\w*)\b")
NEG_RE = r"(?:\bnot|n't|\bnever|\bfail\w* to|\bno)\s+(?:\w+\s+){0,2}$"
LOOKUP_START = r"^\s*(what|how much|how many|show|tell|give|find|list|get)\b"

DIRECTION_PHRASES = {
    'up': ['went up', 'increased', 'improved', 'got better', 'grew'],
    'down': ['went down', 'decreased', 'got worse', 'declined', 'shrank'],
}
STOP = set('the a an of in for to and was is were did does do has have had '
           'how what its their his her than that this with on at by as be '
           'it from'.split())

_model = None
_cache = {}


def _embed(texts):
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer('BAAI/bge-small-en-v1.5')
    return np.asarray(_model.encode(texts, normalize_embeddings=True))


def ngrams(low, nmax=3):
    words = re.findall(r"[a-z]+", low)
    out = []
    for n in range(1, nmax + 1):
        for i in range(len(words) - n + 1):
            g = words[i:i + n]
            if all(x in STOP for x in g):
                continue
            out.append(' '.join(g))
    return out


def embed_match(low, phrase_map, threshold, key):
    """AI fallback: compare pieces of the sentence with known phrases."""
    if key not in _cache:
        labels, phrases = [], []
        for lab, ps in phrase_map.items():
            for p in ps:
                labels.append(lab)
                phrases.append(p)
        _cache[key] = (labels, _embed(phrases))
    labels, pe = _cache[key]
    grams = ngrams(low)
    if not grams:
        return None
    sims = _embed(grams) @ pe.T
    i, j = np.unravel_index(np.argmax(sims), sims.shape)
    return labels[j] if float(sims[i, j]) >= threshold else None


def find_tickers(low):
    found = {}
    long_aliases = [a for a in FLAT if len(a) >= 5]
    for m in re.finditer(r"[a-z]+", low):
        w = m.group()
        t = FLAT.get(w)
        if t is None and len(w) >= 5:
            close = difflib.get_close_matches(w, long_aliases, n=1,
                                              cutoff=0.84)
            if close:
                t = FLAT[close[0]]
        if t and t not in found:
            found[t] = m.start()
    return [t for t, _ in sorted(found.items(), key=lambda x: x[1])]


def find_year(low):
    m = re.search(r"\b(?:fy|fiscal(?:\s+year)?|year)\s*'?(\d{4}|\d{2})\b",
                  low)
    if m:
        y = int(m.group(1))
        return y + 2000 if y < 100 else y
    m = re.search(r"\b(20\d\d)\b", low)
    if m:
        return int(m.group(1))
    m = re.search(r"'(\d{2})\b", low)
    if m:
        return 2000 + int(m.group(1))
    return None


def keyword_metric(low):
    items = sorted(((p, m) for m, ps in METRIC_PHRASES.items() for p in ps),
                   key=lambda x: -len(x[0]))
    for p, m in items:
        if re.search(r'\b' + re.escape(p) + r'\b', low):
            return m
    return None


def find_direction(low):
    best = None
    for rx, d in ((UP_RE, 'up'), (DOWN_RE, 'down')):
        m = re.search(rx, low)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), d)
    if best is None:
        return None
    start, d = best
    prefix = low[max(0, start - 30):start]
    if re.search(NEG_RE, prefix):
        d = 'down' if d == 'up' else 'up'
    return d


def parse_clause(text, prev=None):
    low = text.lower().replace('\u2019', "'")
    tickers = find_tickers(low)
    metric = keyword_metric(low) or embed_match(low, METRIC_PHRASES,
                                                0.80, 'metric')
    is_lookup = bool(re.search(LOOKUP_START, low))
    direction = None if is_lookup else find_direction(low)
    if direction is None and not is_lookup and metric:
        direction = embed_match(low, DIRECTION_PHRASES, 0.85, 'dir')
    fy = find_year(low)
    if prev:
        metric = metric or prev['metric']
        fy = fy or prev['fy']
    return dict(text=text,
                ticker=tickers[0] if tickers else None,
                other=tickers[1] if len(tickers) > 1 else None,
                metric=metric, fy=fy, direction=direction,
                intent='claim' if direction else 'lookup')


def split_clauses(text):
    parts = []
    for sent in re.split(r'(?<=[.!?;])\s+', text.strip()):
        parts += [p.strip() for p in
                  re.split(r'\s+(?:but|while|whereas)\s+', sent) if p.strip()]
    return parts


def extract_claims(text):
    claims, prev = [], None
    for part in split_clauses(text):
        c = parse_clause(part, prev)
        claims.append(c)
        prev = c
    return claims