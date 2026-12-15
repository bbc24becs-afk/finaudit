# FinAudit: A Fairness-Checked Fact-Checker for Company Financial Claims

**Author:** Sai
**Project:** Financial Report and Disclosure Explorer

## 1. Introduction and problem

Tools that answer questions about company reports usually find the right pages and
cite them. But a citation only proves where a number came from. It does not prove the
comparison is fair. Common traps:

- One company's profit excludes some costs and another's does not.
- Fiscal years end in different months (Apple in September, Microsoft in June).
- Numbers are reported in different units or scales.
- A number is restated later and an old one is used.
- An AI does arithmetic in its head and gets it wrong.

**Goal:** build a tool that checks claims about companies against official filings,
does all maths in code, and refuses or flags unfair comparisons, with a trace anyone
can replay.

## 2. Related tools and the gap

Document-search and chatbot tools (for example AlphaSense, Hebbia, and chatbots with file
upload) retrieve pages and summarize them with citations. FinAudit is differentiated by
adding a checking step before an answer is shown. **CHECK:** before submitting, look at the
current feature pages of these tools and make sure this statement is still fair. Use the
word "differentiated", not "first".

## 3. Method

1. **Typed numbers.** Each number is an object carrying value, unit, scale, period start
   and end, basis (GAAP or non-GAAP), accounting standard, restatement status and source.
2. **Fairness checker.** Rules compare two numbers and return COMPARABLE, ADJUSTED, WARNING
   or BLOCKED, with reasons and suggested fixes.
3. **Claim Auditor.** A simple rule-based reader extracts company, metric, year and direction
   from a sentence. Code looks up the numbers, calculates, and assigns SUPPORTED,
   MISLEADING, UNSUPPORTED or CONTRADICTED.
4. **Time Machine mode.** Only filings submitted on or before a chosen date are used,
   which avoids look-ahead bias.
5. **Replay notebook.** Every verdict is exported with its inputs so it can be re-run
   without the database.

## 3.1 Design choice: no paid AI

The claim reader uses rules instead of a language model, so the project is free to run.
The maths is in code either way. The trade-off is that only simple sentences are understood.

## 4. Implementation

- Language and tools: Python 3.12, DuckDB, Pydantic, Streamlit, Plotly, nbformat.
- Data: SEC EDGAR "company facts" for Apple, Microsoft and Alphabet.
- Files: `edgar.py` (download), `facts.py` (database and lookup), `models.py` (typed number),
  `checker.py` (fairness rules), `auditor.py` (claims), `trace.py` (replay),
  `eval_mutation.py` (evaluation), `app/streamlit_app.py` (web app).

## 5. Evaluation

**Mutation test.** 22 real pairs of numbers (revenue, gross profit, operating income and net
income for three companies) were used. The second number in each pair was damaged on purpose
in five ways.

| Damage | FinAudit catch rate | Baseline (ignores labels) |
|---|---|---|
| Unit changed | 100% | 0% |
| Scale changed | 100% | 0% |
| Basis changed | 100% | 0% |
| Status changed | 100% | 0% |
| Period shifted | 100% | 0% |
| None (false alarms) | 0% | 0% |

**What this proves:** each rule fires when its kind of damage appears, and honest pairs are
not flagged.
**What it does not prove:** that the checker catches real-world errors outside these five
types. The baseline is deliberately weak, since it never flags anything. A stronger test
would compare against a language model reading the same numbers.

**Claim tests.** Five hand-written claims (two true, two false, one about a missing year)
received the expected labels. Example: "Microsoft revenue fell in fiscal 2023" was
CONTRADICTED, because revenue rose from $198.27B to $211.92B.

**Fiscal-year demo.** Comparing Apple and Microsoft fiscal 2023 operating income returned a
WARNING: the years end on 2023-09-30 and 2023-06-30.

## 6. Limits and future work

- Claims are read with simple rules, so only simple sentences work.
- Calendarizing different fiscal years needs quarterly data and was not built.
- The restatement rule is simple (a change above 0.5% in either year).
- Only three companies and a few metrics are covered.
- Consensus (beat or miss), non-GAAP reconciliation and text search were not built.
- Future work: calendarization, an AI claim reader, a metric definition graph, consensus
  data, red-flag detection, and non-US reports.

## 7. References

- SEC EDGAR APIs, https://www.sec.gov/search-filings/edgar-application-programming-interfaces
- SEC fair access policy, https://www.sec.gov/os/webmasterfaq#developers