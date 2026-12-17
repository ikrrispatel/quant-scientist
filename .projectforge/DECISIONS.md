# Engineering decisions

## D001 — Independent, deterministic core

The numerical core does not require an LLM or paid API. Optional hypothesis suggestion is outside the first release; machine-checked validation and statistical code remain authoritative.

## D002 — SQLite registry, Parquet artifacts

SQLite provides durable local run state with no service dependency. Parquet is the portable columnar data artifact, while DuckDB can query it when installed. MLflow was not selected because the flagship scope is a small reproducible research tool rather than a multi-user model-serving platform.

## D003 — Next-session execution model

Signals formed at close on day *t* are executed using day *t+1* open-to-close returns. This makes execution timing explicit and avoids same-close execution leakage.

## D004 — FDR and block bootstrap

Candidate-level screening uses Benjamini–Hochberg false-discovery-rate control. Confidence intervals use moving block bootstrap for serial dependence; results are descriptive and do not imply a guarantee of future returns.

## D005 — Provider data is never committed

The repository ships only tiny synthetic fixtures labeled as smoke tests. Real-source downloads write to a user-selected ignored directory, with source URL, retrieval time, license note, and SHA-256 in the manifest.

## D006 — Direct return-panel path for restricted academic data

The Kenneth French daily portfolio file contains genuine returns but not
OHLCV bars and forbids redistribution. QuantScientist therefore evaluates the
returns directly instead of fabricating prices, stores only aggregate results,
charts, source metadata, and checksums, and leaves the raw archive in a
user-selected path.
