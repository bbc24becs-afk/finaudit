from src.config import COMPANIES
from src.facts import build_db, get_quantity
from src.checker import check_pair

con = build_db(COMPANIES)
a = get_quantity(con, 'AAPL', 'operating_income', 2023)
b = get_quantity(con, 'MSFT', 'operating_income', 2023)
print('Apple period:', a.period_start, 'to', a.period_end)
print('Microsoft period:', b.period_start, 'to', b.period_end)
print(check_pair(a, b))