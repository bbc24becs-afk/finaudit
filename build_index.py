from src.download_10k import download_tenks
from src.text_index import ingest

files = download_tenks()
for f in files:
    n = ingest(f['path'], f['ticker'], f['form'], f['filed'], f['period'])
    print('Indexed', f['ticker'], f['filed'], '->', n, 'chunks')
print('Done')