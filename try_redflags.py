from src.config import COMPANIES
from src.facts import build_db
from src.redflags import run_red_flags

con = build_db(COMPANIES)
for t in COMPANIES:
    print('=====', t, 'FY2023')
    for c in run_red_flags(con, t, 2023):
        print(c['status'], '|', c['check'], '|', c['detail'])
