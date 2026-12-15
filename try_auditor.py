from src.config import COMPANIES
from src.facts import build_db
from src.auditor import audit

con = build_db(COMPANIES)
tests = [
    'Apple gross margin improved in fiscal 2023.',
    'Apple gross margin declined in fiscal 2023.',
    'Microsoft revenue increased in fiscal 2023.',
    'Microsoft revenue fell in fiscal 2023.',
    'Apple revenue grew in fiscal 2030.',
]
for t in tests:
    for r in audit(t, con):
        print(r['label'], '|', r['claim'])
        print('    ', r['reason'])