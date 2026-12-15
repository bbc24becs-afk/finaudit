# FinAudit: Fairness-checked fact-checking of company financial claims

**Team:** B Sai Balaji Yadav (1AY24CS029), Bhuvan D (1AY24CS034), Akash B (1AY24CS009), Chetan TS (1AY24CS041)
**Department:** CSE, Acharya Institutes, Bengaluru | Section A | Semester 5
**Supervisor:** Prof. Kartik Vishal Deshpande

## The problem
Tools that cite sources can still give a wrong comparison with a real citation. Examples: one
company's profit excludes costs that another includes, fiscal years end in different months,
numbers get restated later, and AI does maths wrongly in its head.

## The idea in one sentence
Other tools cite their sources. FinAudit also checks that the comparison is fair, the way a
unit check works in physics, before any answer is shown.

## What it does
- **Claim Auditor:** paste a claim or question in your own words ("Microsft top line expanded in '23").
  It is checked against SEC filings and labelled SUPPORTED, MISLEADING, UNSUPPORTED or CONTRADICTED,
  or answered with a number.
- **Typed numbers and fairness checker:** every number carries its unit, scale, period, basis and
  restatement status. Unfair comparisons are blocked or flagged with a reason and a fix.
- **Two-company claims:** "Adobe's sales were weaker than Apple's in 2022" goes through the fairness checker.
- **Code-only maths:** all calculations are done in Python, never by an AI.
- **RAG evidence search:** 10-K filings are chunked, embedded with BAAI/bge-small-en-v1.5 and stored
  in Chroma, filtered by company and filing date.
- **Grounded generation:** a small open-source model (Qwen/Qwen2.5-1.5B-Instruct) writes a short
  explanation from the retrieved passages only. Numbers are hidden from the model, and any digit it
  writes is flagged. The first run downloads about 3 GB.
- **"Why did it change?":** finds sentences in the filings that give a reason for a change.
- **Red Flag Hunter:** profit up while operating cash flow falls; receivables growing faster than revenue.
- **Time Machine mode:** answers using only filings public on a chosen date.
- **Replay notebook and downloads:** verdicts (CSV), replay notebook and an analytical brief.
- **Mutation test:** damages data on purpose to measure what the checker catches.

## Architecture
Text path: SEC 10-K (HTML) -> parsing -> 1200-character chunks -> BGE-small embeddings -> Chroma
index (company, form, filing date) -> retrieval -> grounded generation.
Number path: SEC company facts (JSON) -> DuckDB -> typed numbers -> fairness checker -> code maths -> verdict.
Both paths meet in the Streamlit app.

## Setup (Mac)
```
git clone https://github.com/bbc24becs-afk/finaudit.git
cd finaudit
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
Edit `SEC_UA` in `src/config.py` to your own name and email (the SEC asks every downloader to identify themselves).
The `data/` folder is not on GitHub, so create the folders and download the data:
```
mkdir -p data/raw data/processed
python -m src.edgar          # download SEC data (needs internet)
python build_index.py        # build the AI search index (10-20 minutes)
```

## How to run each part
- Web app: `streamlit run app/streamlit_app.py`
- Fairness check demo: `python try_checker.py`
- Claim tests: `python try_free.py`
- Red flags: `python try_redflags.py`
- Grounded explanation: `python try_generate.py`
- Mutation test: `python try_mutation.py`
- Replay notebook: `python try_replay.py`, then open `notebooks/replay.ipynb`

## Evaluation
Mutation test on 38 real pairs of numbers (Apple, Microsoft, Alphabet, Salesforce, Adobe; revenue, gross
profit, operating income, net income). Five damage types: unit, scale, basis, status, period.
- False alarms on undamaged pairs: 0%
- Catch rate for each damage type: 100%
- Baseline (a tool that ignores labels): 0%

What this proves: each rule fires when its kind of damage appears, and honest pairs pass.
What it does not prove: that the checker catches real-world errors outside these five types.
The baseline is deliberately weak.

## Limits
- Claims are read with simple rules plus an embedding fallback, so unusual sentences can fail.
- Calendarizing different fiscal years needs quarterly data; the tool flags the mismatch instead.
- The restatement check is a simple rule (a change above 0.5% in either year).
- Text is indexed for three companies (Apple, Microsoft, Alphabet); Salesforce and Adobe have numbers only.
- The 1.5B-parameter generator can write weak explanations and takes about 30 seconds on an 8 GB laptop.
- Verdicts and red flags are aids, not financial advice.

## Data and references
SEC EDGAR APIs (data.sec.gov), used under the SEC fair-access rules.
Models: BAAI/bge-small-en-v1.5 and Qwen/Qwen2.5-1.5B-Instruct (Hugging Face).
