# Project plan

## Classification and scope

- Project: QuantScientist
- Domain: quantitative research / machine learning research
- Complexity: flagship
- Core question: do interpretable daily price/volume or return-panel signals retain out-of-sample predictive value after chronological controls and realistic costs?
- Non-goals: live trading, broker access, investment advice, a generic chatbot, fabricated or committed market data, and an unbounded strategy search.

## Portfolio differentiation

- Closest existing evidence: Prediction Market Research Terminal (calibration and cost-aware simulation), High-Performance Matching Engine (market microstructure infrastructure), and the ML/data projects in the portfolio.
- New competency: a reproducible, provenance-first hypothesis-to-evaluation research system with leakage checks, immutable experiment configurations, multiple-testing correction, negative controls, and research-memory persistence.
- Overlap risk: price-series ingestion and backtesting could repeat the prediction-market terminal. The differentiator is the statistical research protocol, candidate ledger, held-out lock, failure recording, and explicit negative-result reporting.
- Publication evidence: actual dataset manifest/checksum, deterministic fixture rerun, real-source fetch when available, held-out metrics with confidence intervals/FDR, cost/risk table, benchmark, security scans, and review report.
- Target roles: quantitative research, quantitative development, research engineering, ML research, data science, scientific computing, financial engineering, and backend engineering.

## Architecture and integration order

1. Research specification, reference analysis, and licensing constraints.
2. Domain contracts and chronology-safe data/feature pipeline.
3. Statistical evaluation and cost-aware backtest.
4. SQLite registry, deterministic engine, CLI, and report generation.
5. Tests, benchmark, security controls, CI, documentation, independent review, remediation, and release evidence.

## Technology decisions

- Python 3.13+ with NumPy, pandas, SciPy, scikit-learn, PyArrow, DuckDB, and Hypothesis. Dependencies are explicit and lockable with uv.
- SQLite is the small local experiment registry; Parquet is the dataset artifact format; DuckDB is an optional analytical reader, not a required service.
- Stooq is a fetch adapter only and is not redistributed. FRED-compatible CSV is supported for macro series, subject to the provider's terms. Kenneth French daily portfolio returns are supported through a direct return-panel path; the provider archive is never committed or redistributed. CI uses deterministic fixtures.
- Reports are Markdown/JSON/SVG artifacts to keep the analytical interface inspectable and accessible without a browser.

## Quality commands

```bash
uv sync --extra dev
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy quant_scientist
uv run python benchmarks/benchmark.py --output reports/benchmark.md
semgrep scan --config p/python.security --error quant_scientist tests
gitleaks detect --source . --redact
scripts/project_quality_gate.sh projects/quant-scientist --stage portfolio
```
