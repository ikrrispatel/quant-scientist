# License and data review

Research date: 2026-12-16. This is a source and dependency review, not legal advice. The project does not copy upstream source code or redistribute provider data.

## Reference repositories

| Source | Observed license/status | Reuse decision |
|---|---|---|
| `wu-yc/paper2skill` | MIT | Ideas only; no source copied. |
| `wu-yc/LabClaw` | MIT | Ideas only; no source or skill copied. |
| `microsoft/qlib` | MIT | Ideas only; no source copied. |
| `microsoft/RD-Agent` | MIT | Ideas only; no source copied. |
| `SakanaAI/AI-Scientist` | Repository exposes a `LICENSE` file; verify exact terms before any reuse. | No code, templates, or assets copied. |
| `AI4Finance-Foundation/FinRL` | MIT with a trademark notice for FinRL name/logo. | No source or branding reused. |
| `quantopian/zipline` | Apache-2.0 | No source copied. |
| `stefan-jansen/machine-learning-for-trading` | MIT | No source copied. |
| `quantopian/alphalens` | Apache-2.0 | No source copied. |
| `polakowo/vectorbt` | Apache-2.0 with Commons Clause; optional dependencies may have different licenses. | Not a dependency; no source copied. |
| `optuna/optuna` | MIT with third-party notices. | Not a dependency in the core; no source copied. |
| `mlflow/mlflow` | Apache-2.0 | Not a dependency; no source copied. |
| `duckdb/duckdb` | MIT | Used only through its published Python package if enabled; no source copied. |
| `pola-rs/polars` | Repository license must be checked at dependency lock time. | Not a dependency in the first release; no source copied. |

## Data providers

- Stooq is useful for a personal/research fetch adapter, but third-party summaries of its terms indicate personal-use and redistribution restrictions. The repository therefore never commits Stooq files, does not bundle a dataset, and labels any downloaded result as user-held/provider-restricted. Users must review the provider's current terms before non-personal use.
- FRED permits viewing/downloading and provides API terms, but individual series may have different owners/rights. The adapter records series IDs and source URLs, and the repository does not publish raw FRED observations.
- Yahoo Finance is not used because provider terms and redistribution limits are difficult to reconcile with a public reproducibility repository. No `yfinance` dependency is added.
- Kenneth French's Data Library explicitly permits academic-style summary statistics, charts, and figures but forbids redistribution of the data in any form. The repository therefore adds a local-only parser, records the source and checksums, commits only aggregate research results and charts, and never commits the archive or row-level observations.
- SEC EDGAR public APIs are a future extension for fundamentals; point-in-time/restatement semantics and rate-limit compliance would require a separate release.

## Project-owned code and dependencies

The repository is MIT-licensed. Direct dependencies are selected for permissive licensing and are pinned by `uv.lock` at release. No credentials, model weights, proprietary data, or restricted artifacts are committed.
