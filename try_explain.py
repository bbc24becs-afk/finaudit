from src.explain import explain

res = explain('gross_margin', 'AAPL', 2023, True)
print('Same-year filing found:', res['year_matched'])
for it in res['items']:
    print('-', it['form'], it['filed'])
    print('  ', it['sentence'])
    print()
