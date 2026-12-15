from src.config import COMPANIES
from src.facts import build_db
from src.auditor import audit

con = build_db(COMPANIES)
tests = [
    'Apple operating cash flow fell in fiscal 2023.',
    'Microsoft net margin improved in fiscal 2023.',
    'Apple EPS grew in fiscal 2023.',
    'Microsoft operating margin was higher than Apple in fiscal 2023.',
    'Apple revenue was higher than Microsoft in fiscal 2023.',
    'Apple revenue grew faster than Microsoft in fiscal 2023.',
]
for t in tests:
    for r in audit(t, con):
        print(r['label'], '|', r['claim'])
        print('    ', r['reason'])