import json
import duckdb
import pandas as pd
from .config import RAW, PROC, METRICS
from .models import Quantity


def flatten(ticker, cik):
    d = json.loads((RAW / f'facts_{cik:010d}.json').read_text())
    rows = []
    for tax, concepts in d['facts'].items():
        for tag, obj in concepts.items():
            for unit, items in obj['units'].items():
                for it in items:
                    rows.append(dict(ticker=ticker, tag=tag,
                                     label=obj.get('label'), unit=unit,
                                     value=it['val'], start=it.get('start'),
                                     end=it['end'],
                                     fy=it.get('fy'), fp=it.get('fp'),
                                     form=it.get('form'),
                                     filed=it['filed'], accn=it['accn']))
    return pd.DataFrame(rows)


def build_db(companies):
    df = pd.concat([flatten(t, c) for t, c in companies.items()],
                   ignore_index=True)
    for col in ('start', 'end', 'filed'):
        df[col] = pd.to_datetime(df[col])
    con = duckdb.connect(str(PROC / 'facts.duckdb'))
    con.execute('CREATE OR REPLACE TABLE facts AS SELECT * FROM df')
    return con


def annual_series(con, ticker, tag, as_of=None, latest=True):
    # one value per fiscal year end; latest=True keeps the newest filing (restated),
    # False keeps the first one (as reported)
    order = 'DESC' if latest else 'ASC'
    extra = f" AND filed <= CAST('{as_of}' AS DATE)" if as_of else ''
    q = f'''SELECT * FROM (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY ticker, tag, "end" ORDER BY filed {order}) AS rn
        FROM facts
        WHERE ticker = ? AND tag = ? AND form IN ('10-K', '10-K/A')
        AND date_diff('day', start, "end") BETWEEN 350 AND 380 {extra}
    ) WHERE rn = 1 ORDER BY "end"'''
    return con.execute(q, [ticker, tag]).df()


def get_quantity(con, ticker, metric, fy_end_year, as_of=None, latest=True):
    for tag in METRICS[metric]:
        df = annual_series(con, ticker, tag, as_of, latest)
        df = df[df['end'].dt.year == fy_end_year]
        if len(df):
            r = df.iloc[0]
            return Quantity(ticker=ticker, tag=tag, value=float(r['value']),
                            unit=r['unit'],
                            period_start=r['start'].date(),
                            period_end=r['end'].date(),
                            status='latest' if latest else 'as_reported',
                            source=f"{r['accn']}:{tag}")
    return None


def restatements(con, ticker, tag):
    # same period reported with different values in different filings
    return con.execute('''SELECT start, "end", COUNT(DISTINCT value) AS n,
                          MIN(value) AS lo, MAX(value) AS hi
                          FROM facts WHERE ticker = ? AND tag = ? AND form IN ('10-K', '10-K/A')
                          GROUP BY start, "end" HAVING COUNT(DISTINCT value) > 1''',
                       [ticker, tag]).df()


def restated_for_years(con, ticker, tag, years, min_change=0.005):
    """True if a value for one of these fiscal years changed by more than min_change."""
    df = restatements(con, ticker, tag)
    if df.empty:
        return False
    df = df[df['end'].dt.year.isin(years)]
    if df.empty:
        return False
    change = (df['hi'] - df['lo']).abs() / df['hi'].abs().clip(lower=1)
    return bool((change > min_change).any())


if __name__ == '__main__':
    from .config import COMPANIES
    con = build_db(COMPANIES)
    print(get_quantity(con, 'AAPL', 'revenue', 2023))