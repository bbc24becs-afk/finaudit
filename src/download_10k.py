from .config import COMPANIES
from .edgar import fetch_company, list_filings, _get
from .config import RAW
import json


def download_tenks(per_company=3):
    out = []
    for t, cik in COMPANIES.items():
        subs = json.loads((RAW / f'subs_{cik:010d}.json').read_text())
        for f in list_filings(subs, ('10-K',))[:per_company]:
            acc = f['accession'].replace('-', '')
            p = RAW / f'{cik}_{acc}_{f["doc"]}'
            if not p.exists():
                url = f'https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{f["doc"]}'
                print('Downloading', t, f['filed'], f['doc'])
                p.write_bytes(_get(url).content)
            out.append(dict(ticker=t, path=p, form=f['form'],
                            filed=f['filed'], period=f['period']))
    return out


if __name__ == '__main__':
    files = download_tenks()
    print('Total 10-K files ready:', len(files))