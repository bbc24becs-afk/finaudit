from src.text_index import search

print('--- Test 1: Apple, no date limit ---')
for doc, meta in search('why did gross margin change', ticker='AAPL', k=3):
    print(meta['ticker'], meta['form'], 'filed', meta['filed'])
    print('   ', doc[:250])
    print()

print('--- Test 2: Microsoft, Time Machine date 2023-01-15 ---')
for doc, meta in search('cloud revenue growth', ticker='MSFT', as_of='2023-01-15', k=3):
    print(meta['ticker'], meta['form'], 'filed', meta['filed'])
    print('   ', doc[:250])
    print()