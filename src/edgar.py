import json
import time
import requests
from .config import RAW, SEC_UA, COMPANIES

H = {'User-Agent': SEC_UA}


def _get(url):
    time.sleep(0.3)  # be polite to the SEC servers
    r = requests.get(url, headers=H, timeout=60)
    r.raise_for_status()
    return r


def fetch_company(cik):
    c = f'{cik:010d}'
    facts = _get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c}.json').json()
    subs = _get(f'https://data.sec.gov/submissions/CIK{c}.json').json()
    (RAW / f'facts_{c}.json').write_text(json.dumps(facts))
    (RAW / f'subs_{c}.json').write_text(json.dumps(subs))
    return facts, subs


def list_filings(subs, forms=('10-K', '10-Q', '8-K')):
    r = subs['filings']['recent']
    out = []
    for i, f in enumerate(r['form']):
        if f in forms:
            out.append(dict(form=f, filed=r['filingDate'][i],
                            period=r['reportDate'][i],
                            accession=r['accessionNumber'][i],
                            doc=r['primaryDocument'][i]))
    return out


if __name__ == '__main__':
    for t, c in COMPANIES.items():
        print('Downloading', t, '...')
        facts, subs = fetch_company(c)
        tenk = list_filings(subs, ('10-K',))
        print(t, '10-K filings found:', len(tenk))