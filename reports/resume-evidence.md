# Resume evidence — QuantScientist

This file is an evidence template. Replace placeholders only with values from
the generated report, benchmark, and release gate; do not claim unmeasured
alpha, Sharpe, accuracy, significance, or performance improvements.

## Project title

QuantScientist — provenance-first quantitative research platform

## Implemented stack

Python, NumPy, pandas, SciPy, scikit-learn, SQLite, Parquet/PyArrow, DuckDB,
Hypothesis, pytest, Ruff, mypy, Semgrep, Gitleaks, GitHub Actions.

## Evidence-backed XYZ bullets

- Built a provenance-first return-panel research path that ingested 25 genuine
  Kenneth French characteristic portfolios across 100,600 non-missing daily
  observations from 2010-01-04 through 2025-12-31, with source and selected-data
  SHA-256 checksums; evidence: `reports/french-data-access.md`.
- Evaluated 7 pre-registered momentum, reversal, volatility, ranking, and
  random-control hypotheses across 42,550/25,150/31,350 chronological
  train/validation/held-out rows; the validation-selected momentum strategy
  returned -0.277 held-out Sharpe, -26.5% net return, and -40.5% max drawdown
  after stated costs; evidence: `reports/french-research-report.json`.
- Applied date-level HAC inference, moving-block bootstrap intervals, and
  Benjamini-Hochberg FDR correction: all 7 candidates failed the 0.05 FDR
  threshold, a documented negative finding rather than a profitability claim.
- Compared against an equal-weight long baseline (0.595 held-out Sharpe) and a
  train-only ridge model (0.254 held-out Sharpe), while recording 7 candidate
  attempts in SQLite and immutable experiment ID `545553b66fe20a163cbe`.
- Measured feature construction at 0.014089 seconds and backtest execution at
  0.081938 seconds on 40,000 synthetic rows across 8 symbols; evidence:
  `reports/benchmark.md`. No production-scale claim is implied.

## ATS keywords

Quantitative research, quantitative development, financial engineering,
time-series validation, walk-forward research, factor evaluation, information
coefficient, multiple-testing correction, FDR, block bootstrap, HAC/Newey-West,
transaction-cost modeling, portfolio risk, leakage prevention, reproducible
experiments, SQLite, Parquet, DuckDB, Python, NumPy, pandas, SciPy,
scikit-learn, statistical learning, research engineering.

## Limitations on claims

Do not describe a backtest as live performance, a positive result as guaranteed
alpha, the source data as survivorship-bias-free, or the project as peer
reviewed. Keep provider licensing and held-out limitations attached to every
public result.
