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

- Built a typed hypothesis-to-report research pipeline that evaluated 4
  candidates across 960 synthetic OHLCV rows and 3 symbols, measured by the
  committed fixture report, with chronological 393/195/303 train/validation/
  test partitions and immutable config hashes.
- Implemented 5 point-in-time OHLCV features and a next-session open-to-close
  cost model charging 7 bps total across transaction, spread, and slippage
  components; evidence: `reports/fixture-research-report.md` and the backtest
  tests.
- Added moving-block bootstrap, HAC/date-level dependence-aware inference, and
  Benjamini-Hochberg FDR correction; the 4-candidate fixture family produced no
  FDR rejections, which is recorded as a negative result in the JSON report.
- Recorded 4 completed candidate attempts in SQLite and reproduced experiment
  ID `646341770814d1ff66c0` for the final code/spec/data/provenance boundary;
  evidence: the registry and engine tests.
- Measured feature construction at 0.014089 seconds and backtest execution at
  0.081938 seconds on 40,000 synthetic rows across 8 symbols on local Apple
  ARM64 hardware; evidence: `reports/benchmark.md`. No production-scale claim
  is implied.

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
