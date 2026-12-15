from .facts import get_quantity

REC_TAGS = ['AccountsReceivableNetCurrent', 'ReceivablesNetCurrent']


def pct(cur, prev):
    return (cur - prev) / abs(prev) if prev else None


def instant_value(con, ticker, tags, end_date, as_of=None):
    """Balance sheet values are a single date, not a period."""
    extra = ' AND filed <= CAST(? AS DATE)' if as_of else ''
    for tag in tags:
        params = [ticker, tag, str(end_date)] + ([as_of] if as_of else [])
        df = con.execute(f'''SELECT value, accn FROM facts
            WHERE ticker = ? AND tag = ? AND "end" = CAST(? AS DATE)
            AND start IS NULL AND form IN ('10-K', '10-K/A') {extra}
            ORDER BY filed DESC LIMIT 1''', params).df()
        if len(df):
            return float(df.iloc[0]['value']), f"{df.iloc[0]['accn']}:{tag}"
    return None, None


def run_red_flags(con, ticker, fy, as_of=None, gap=0.10):
    checks = []

    # Check 1: profit up while operating cash flow falls
    name = 'Profit up while operating cash flow falls'
    ni = get_quantity(con, ticker, 'net_income', fy, as_of)
    ni_p = get_quantity(con, ticker, 'net_income', fy - 1, as_of)
    oc = get_quantity(con, ticker, 'operating_cash_flow', fy, as_of)
    oc_p = get_quantity(con, ticker, 'operating_cash_flow', fy - 1, as_of)
    if None in (ni, ni_p, oc, oc_p):
        checks.append(dict(check=name, status='NO DATA',
                           detail='A number was not found in the filings.'))
    else:
        ng = pct(ni.value, ni_p.value)
        og = pct(oc.value, oc_p.value)
        flag = ni.value > ni_p.value and oc.value < oc_p.value
        checks.append(dict(
            check=name, status='FLAG' if flag else 'OK',
            detail=f'Net income {ng:+.1%}, operating cash flow {og:+.1%}',
            sources=[ni.source, ni_p.source, oc.source, oc_p.source]))

    # Check 2: receivables growing much faster than sales
    name = 'Receivables growing faster than revenue'
    rev = get_quantity(con, ticker, 'revenue', fy, as_of)
    rev_p = get_quantity(con, ticker, 'revenue', fy - 1, as_of)
    if rev is None or rev_p is None:
        checks.append(dict(check=name, status='NO DATA',
                           detail='Revenue was not found.'))
        return checks
    rc, rc_src = instant_value(con, ticker, REC_TAGS, rev.period_end, as_of)
    rp, rp_src = instant_value(con, ticker, REC_TAGS, rev_p.period_end, as_of)
    if rc is None or rp is None:
        checks.append(dict(check=name, status='NO DATA',
                           detail='Receivables were not found.'))
    else:
        rg = pct(rev.value, rev_p.value)
        cg = pct(rc, rp)
        flag = cg - rg > gap
        checks.append(dict(
            check=name, status='FLAG' if flag else 'OK',
            detail=f'Revenue {rg:+.1%}, receivables {cg:+.1%} '
                   f'(flag if receivables grow {gap:.0%} points faster)',
            sources=[rev.source, rev_p.source, rc_src, rp_src]))
    return checks
