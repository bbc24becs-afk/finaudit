# FinAudit: Fact-check claims against company filings

## The problem
Tools that cite sources can still give a wrong comparison with a real citation.
Examples: one company's profit excludes costs that another includes, fiscal years
end in different months, numbers get restated later, and AI does maths wrongly in its head.

## The idea in one sentence
Other tools cite their sources. FinAudit also checks that the comparison is fair,
the way a unit check works in physics, before any answer is shown.

## What it does
- **Claim Auditor:** paste a claim such as "Apple gross margin improved in fiscal 2023".
  It is checked against SEC filings and labelled SUPPORTED, MISLEADING, UNSUPPORTED or CONTRADICTED.
- **Typed numbers and fairness checker:** every number carries its unit, scale, period,
  basis and restatement status. Mismatched comparisons are blocked or flagged with a reason and a fix.
- **Code-only maths:** all calculations are done in Python, never by an AI.
- **Replay notebook:** every verdict can be re-run from stored inputs.
- **Time Machine mode:** answer using only filings public on a chosen date.
- **Mutation test:** damages data on purpose to measure what the checker catches.

## Architecture
SEC EDGAR (companyfacts JSON) -> edgar.py -> facts.py (DuckDB, typed Quantity objects)
-> checker.py (fairness rules) -> auditor.py (claims, verdicts)
-> trace.py (replay notebook) and eval_mutation.py (proof) -> Streamlit app

## Setup (Mac)
```
python3.12 -m venv .venv
source .venv/bin/activate
pip install requests pandas duckdb pydantic beautifulsoup4 lxml tabulate networkx nbformat streamlit plotly jupyter
python -m src.edgar          # download SEC data
streamlit run app/streamlit_app.py
```
Edit `SEC_UA` in `src/config.py` to your own name and email before downloading.

## How to run each part
- Download data: `python -m src.edgar`
- Check one number: `python -m src.facts`
- Fairness check demo: `python try_checker.py`
- Claim tests: `python try_auditor.py`
- Mutation test: `python try_mutation.py`
- Replay notebook: `python try_replay.py`, then open `notebooks/replay.ipynb`
- Web app: `streamlit run app/streamlit_app.py`

## Evaluation
Mutation test on 22 real pairs of numbers (Apple, Microsoft, Alphabet; revenue, gross profit,
operating income, net income). Five damage types were tested: unit, scale, basis, status, period.
- False alarms on honest pairs: 0%
- Catch rate for each damage type: 100%
- Baseline (a tool that ignores labels): 0%

What this proves: each rule fires when its kind of damage appears, and honest pairs pass.
What it does not prove: that the checker catches real-world errors outside these five types.
The baseline is deliberately weak.

## Limits
- Claims are read with simple rules (no AI), so only simple sentences work.
- Calendarizing (aligning different fiscal years) would need quarterly data; the tool flags the mismatch instead.
- The restatement check is a simple rule (a change above 0.5% in either year).
- Only three companies and a small set of metrics are covered.
- Non-GAAP reconciliation and consensus (beat or miss) features were not built.

## Future work
Calendarization, an AI claim reader, non-GAAP metric graph, consensus data and Quality of Beat,
Red Flag Hunter, and non-US reports.

## Data and references
SEC EDGAR APIs (data.sec.gov), used under the SEC's fair access rules.