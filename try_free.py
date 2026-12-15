from src.config import COMPANIES
from src.facts import build_db
from src.auditor import audit

con = build_db(COMPANIES)
tests = [
    "Microsft revenue went up in 2023",
    "Did Salesforce's profit not improve in fiscal 2023?",
    "What was Alphabet's operating income in 2023?",
    "Apple cash generation got worse in 2023",
    "Microsoft's top line expanded in '23",
    "Adobe's sales were weaker than Apple's in 2022",
    "Apple revenue grew in 2023 but Microsoft's fell",
]
for t in tests:
    for r in audit(t, con):
        print(r['label'], '|', r['claim'])
        print('    ', r['reason'])