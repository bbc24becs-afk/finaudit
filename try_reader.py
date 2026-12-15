from src.reader import extract_claims

tests = [
    "Microsft revenue went up in 2023",
    "Did Salesforce's profit not improve in fiscal 2023?",
    "Adobe's sales were weaker than Apple's in 2022",
    "What was Alphabet's operating income in 2023?",
    "Apple cash generation got worse in 2023",
    "Microsoft's top line expanded in '23",
    "how did apple's gross margin do in FY23?",
    "Apple revenue grew in 2023 but Microsoft's fell",
]
for t in tests:
    print(t)
    for c in extract_claims(t):
        print('   ', c['ticker'], c['other'], c['metric'], c['fy'],
              c['direction'], c['intent'])