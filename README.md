# Nesavu Handlooms – Data Scientist JRBA (Section 2)

Cleans Nesavu Handlooms' 2025 order data, answers the owner's business questions with pandas and SQL,
analyses the one-page-checkout A/B test, forecasts weekly orders for Pongal 2026, and fixes the previous
analyst's buggy statistics helpers (`stats_utils.py`) with tests.

## How to run

Run every command from this folder (Python 3.10–3.13).

```
python -m venv .venv
.venv\Scripts\activate          (Windows)   or   source .venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
```

| Command | What it does | Output |
|---------|--------------|--------|
| `python analysis.py [path]` | Task 1: cleans `data/orders.csv` (8 rules), prints 6 KPI lines, draws charts (`run_queries` runs the 4 queries in `queries.sql`) | `out/orders_clean.csv`, `out/monthly_revenue.png`, `out/late_by_courier.png`, `out/rows_removed.csv` |
| `python abtest.py` | Task 2: sample size, SRM check, conversion z-test, revenue Welch test, device segments with Bonferroni | printed tables |
| `python forecast.py` | Task 3: trains on the first 88 weeks, compares with a baseline on the last 16, forecasts Pongal week 2026 | printed tables, `out/forecast.png` |

Tests: `python -m pytest` (also run on every push by GitHub Actions).

## Files

`analysis.py`, `queries.sql`, `abtest.py`, `AB_TEST_MEMO.md`, `forecast.py`, `stats_utils.py`, `BUGS.md`,
`tests/test_ds.py`, `data/` (starter CSVs, unchanged), `.github/workflows/tests.yml`.
