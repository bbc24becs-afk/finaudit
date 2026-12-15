from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
PROC = ROOT / 'data' / 'processed'
for p in (RAW, PROC):
    p.mkdir(parents=True, exist_ok=True)

# The SEC asks every downloader to identify themselves
SEC_UA = 'Sai bbc.24.becs@acharya.ac.it'

COMPANIES = {'AAPL': 320193, 'MSFT': 789019, 'GOOGL': 1652044,
             'CRM': 1108524, 'ADBE': 796343}

# Our metric names -> XBRL tags to try, in order (companies use different tags)
METRICS = {
    'revenue': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet'],
    'gross_profit': ['GrossProfit'],
    'operating_income': ['OperatingIncomeLoss'],
    'net_income': ['NetIncomeLoss'],
    'eps_diluted': ['EarningsPerShareDiluted'],
    'pretax_income': ['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest'],
    'income_tax': ['IncomeTaxExpenseBenefit'],
    'diluted_shares': ['WeightedAverageNumberOfDilutedSharesOutstanding'],
    'operating_cash_flow': ['NetCashProvidedByUsedInOperatingActivities'],
}