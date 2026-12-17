# QuantScientist reference analysis

Research date: 2026-12-16. The references were inspected as public repositories and README/license surfaces. No source code was copied; the implementation below is independent.

| Reference | Observed pattern | Useful idea | Deliberate differentiation |
|---|---|---|---|
| [paper2skill](https://github.com/wu-yc/paper2skill) | Converts papers into executable skill documents; MIT. | Keep research methods structured and operational. | QuantScientist executes typed numerical contracts and records measured results; it does not require an LLM-generated skill or Anthropic key. |
| [LabClaw](https://github.com/wu-yc/LabClaw) | A categorized skill library with reusable research workflows; MIT. | Organize research capabilities as inspectable modules. | The project is a narrow quantitative kernel with explicit invariants, not a broad skill catalog or agent runtime. |
| [Microsoft Qlib](https://github.com/microsoft/qlib) | Modular quant workflow covering data, models, backtests, evaluation, and reports. | End-to-end workflow composition and IC/risk reporting. | A smaller, provider-agnostic implementation emphasizes chronology, held-out lock, FDR, block bootstrap, cost execution timing, and failed-attempt persistence. |
| [Microsoft RD-Agent](https://github.com/microsoft/RD-Agent) | Agent-driven factor/model R&D loop with workflow automation; MIT. | Bound candidate discovery and experiment loops. | No arbitrary generated code or LLM dependency is in the core; candidate templates are deterministic and bounded. |
| [SakanaAI AI Scientist](https://github.com/SakanaAI/AI-Scientist) | Template-based experiment runs, idea generation, paper/review automation. | Separate experiment templates from generated reports. | Validity decisions stay numerical and auditable; reports are generated from stored results and limitations, not model judgment. |
| [FinRL](https://github.com/AI4Finance-Foundation/FinRL) | Financial RL environments and examples; MIT with trademark notice. | Financial environment and risk assumptions matter. | The first release focuses on interpretable supervised signals and avoids deep RL, live trading, and trademark reuse. |
| [Zipline](https://github.com/quantopian/zipline) | Event-driven backtesting, Apache-2.0. | Execution timing should be explicit and event-driven. | The engine uses a bounded daily next-open-to-close research approximation and documents the boundary rather than claiming live-trading parity. |
| [Machine Learning for Trading](https://github.com/stefan-jansen/machine-learning-for-trading) | End-to-end chapters/case studies from data sourcing through execution; MIT. | Reproducible educational workflows and case-study framing. | QuantScientist packages the protocol as a testable CLI with immutable experiment registry and multiple-testing controls. |
| [Alphalens](https://github.com/quantopian/alphalens) | Factor returns, IC, turnover, and grouped analysis; Apache-2.0. | Factor evaluation should include IC and turnover, not just returns. | Adds leakage tests, FDR, block bootstrap, cost-aware portfolio accounting, and failed-candidate records. |
| [vectorbt](https://github.com/polakowo/vectorbt) | Vectorized research engine; Apache-2.0 with Commons Clause. | Vectorization supports bounded candidate scans. | Not used as a dependency because its license is not a simple permissive license for this repository; independent NumPy/pandas paths are easier to audit. |
| [Optuna](https://github.com/optuna/optuna) | Define-by-run hyperparameter search and persistent studies; MIT. | Search budgets and trial persistence are useful. | No optimizer dependency in the core; deterministic bounded grids avoid adaptive test-set tuning in the first release. |
| [MLflow](https://github.com/mlflow/mlflow) | Experiment tracking, metrics, model registry, deployment; Apache-2.0. | Track configs, metrics, and lineage. | SQLite registry plus JSON artifacts is proportionate for a single-user research repository; no service or model registry is needed. |
| [DuckDB](https://github.com/duckdb/duckdb) | In-process analytical database, MIT. | Query Parquet efficiently without a service. | Optional analytical adapter only; registry remains SQLite for simple migrations and inspectability. |
| [Polars](https://github.com/pola-rs/polars) | Rust, vectorized, multi-threaded DataFrame/SQL engine. | Columnar/vectorized processing is a valid performance direction. | pandas/NumPy are selected for broad scientific interoperability; benchmark results will identify whether a future Polars path is justified. |

## Improvement matrix

| Gap or risk observed | QuantScientist response | Evidence |
|---|---|---|
| Automated research can hide failed ideas or let an LLM decide validity. | Every attempt is recorded; acceptance is deterministic and reports include rejected candidates. | `quant_scientist/engine.py`, `tests/test_engine.py`, generated report |
| Backtests can execute at the same price used to form signals. | Features at close *t* map to next-session open-to-close returns. | `quant_scientist/backtest.py`, leakage tests |
| Factor tear sheets do not by themselves correct search multiplicity. | Benjamini–Hochberg FDR is applied across the candidate family. | `quant_scientist/statistics.py` |
| Small IID confidence intervals overstate certainty for time series. | Moving block bootstrap and HAC-style mean testing are included. | `tests/test_statistics.py` |
| Data source availability/licensing can be mistaken for redistribution permission. | Providers are adapters only; raw data is ignored, manifest records terms and limitations. | `references/LICENSE_REVIEW.md`, `.gitignore` |
| Academic return files are not OHLCV bars and should not be reverse-engineered into fabricated prices. | The French portfolio path evaluates genuine daily returns directly, preserves provider checksums, and commits only aggregate evidence and charts. | `quant_scientist/french_data.py`, `quant_scientist/returns_engine.py`, `reports/french-data-access.md` |
| Heavy platforms are difficult to reproduce locally. | No service, API key, GPU, or LLM is required for the core workflow. | `pyproject.toml`, CI smoke command |
