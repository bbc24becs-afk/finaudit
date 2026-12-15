from src.config import COMPANIES
from src.facts import build_db, get_quantity
from src.eval_mutation import run

con = build_db(COMPANIES)
metrics = ['revenue', 'gross_profit', 'operating_income', 'net_income']
pairs = []
for t in COMPANIES:
    for m in metrics:
        for fy in (2022, 2023):
            a = get_quantity(con, t, m, fy - 1)
            b = get_quantity(con, t, m, fy)
            if a and b:
                pairs.append((a, b))

print('Number of real pairs tested:', len(pairs))
print()
print(run(pairs).round(2))