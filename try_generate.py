from src.config import COMPANIES
from src.facts import build_db
from src.auditor import audit, extract_claims
from src.generate import generate_explanation

con = build_db(COMPANIES)
text = 'Apple gross margin improved in fiscal 2023.'
for c, r in zip(extract_claims(text), audit(text, con)):
    print('VERDICT:', r['label'], '|', r['reason'])
    g = generate_explanation(c, r)
    print('GENERATED:', g['text'])
    print('GROUNDED:', g['grounded'], g['bad_numbers'])
    print('SECONDS:', round(g['seconds'], 1))
