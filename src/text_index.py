import chromadb
from bs4 import BeautifulSoup
from chromadb.utils import embedding_functions
from .config import PROC

ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name='BAAI/bge-small-en-v1.5')
client = chromadb.PersistentClient(path=str(PROC / 'chroma'))
col = client.get_or_create_collection('filings', embedding_function=ef)


def html_to_chunks(path, size=1200):
    soup = BeautifulSoup(path.read_text(errors='ignore'), 'lxml')
    for t in soup(['script', 'style']):
        t.decompose()
    text = ' '.join(soup.get_text(' ').split())
    return [text[i:i + size] for i in range(0, len(text), size)]


def ingest(path, ticker, form, filed, period):
    fd = int(filed.replace('-', ''))  # filing date as a number, for filtering
    chunks = html_to_chunks(path)
    docs, metas, ids = [], [], []
    for i, c in enumerate(chunks):
        docs.append(c)
        metas.append(dict(ticker=ticker, form=form, filed=fd, period=period or ''))
        ids.append(f'{path.name}-{i}')
    for i in range(0, len(docs), 100):
        col.upsert(documents=docs[i:i + 100], metadatas=metas[i:i + 100],
                   ids=ids[i:i + 100])
    return len(docs)


def search(query, ticker=None, as_of=None, k=5):
    conds = []
    if ticker:
        conds.append({'ticker': ticker})
    if as_of:  # Time Machine: nothing filed after this date
        conds.append({'filed': {'$lte': int(as_of.replace('-', ''))}})
    where = None if not conds else (conds[0] if len(conds) == 1 else {'$and': conds})
    r = col.query(query_texts=[query], n_results=k, where=where)
    return list(zip(r['documents'][0], r['metadatas'][0]))