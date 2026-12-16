# QuantScientist release readiness

Validation date: 2026-12-16  
Release scope: portfolio-stage local delivery; publication intentionally deferred

## Implemented release surface

QuantScientist now provides a provenance-first, deterministic hypothesis-to-
report workflow for daily OHLCV research. The release surface includes typed
specifications, chronology-safe features and execution dates, train-only model
preprocessing, cost-aware backtests, block bootstrap/HAC statistics,
dependence-aware candidate inference with FDR correction, negative controls,
robustness analysis, Parquet provenance sidecars, and an append-only SQLite
experiment registry.

## Validation evidence

| Gate | Command or artifact | Result |
|---|---|---|
| Unit/integration/property tests | `UV_CACHE_DIR=/tmp/qs-uv-cache uv run pytest -q` | PASS — 29 tests |
| Coverage | `uv run pytest -q --cov=quant_scientist --cov-report=term-missing --cov-report=xml` | PASS — 79% total line coverage; `coverage.xml` committed |
| Lint/format/types | `uv run ruff check .`; `uv run ruff format --check .`; `uv run mypy quant_scientist` | PASS |
| Security | Gitleaks, repository-local Semgrep, and Trivy filesystem scan | PASS — no leaks, 0 Semgrep findings, 0 Trivy vulnerabilities/secrets/misconfigurations |
| Fixture domain validation | `uv run qs run ... --source synthetic-fixture` | PASS — 4 candidates, 960 rows, 3 symbols, 393/195/303 chronological partitions |
| Benchmark | `uv run python benchmarks/benchmark.py --output reports/benchmark.md` | PASS — 40,000 synthetic rows; feature construction 0.014089s; backtest 0.081938s |
| Independent review | `reports/independent-review.md` | PASS — high and critical implementation findings remediated |
| Portfolio manifest | `python3 ../../scripts/validate_quality_manifest.py . --stage portfolio` | PASS |
| ProjectForge portfolio gate | `scripts/project_quality_gate.sh projects/quant-scientist --stage portfolio` | PASS — `quality_gate_failures=0` |

The generated fixture report selected `mean_reversion_5` on validation but it
did not survive the held-out test period; no candidate passed the 0.05 FDR
threshold. The historical-mean baseline outperformed the ridge model on the
synthetic test fixture. These are reproducibility and negative-result signals,
not market claims.

## External blockers and publication decision

Publication is deferred for two concrete reasons:

1. The real-data smoke attempt reached a Stooq JavaScript verification page,
   so no real equity dataset was validated or bundled. The repository makes no
   claim that the synthetic fixture represents market behavior.
2. `gh auth status` reports that the cached `ikrrispatel` token is invalid, and
   this checkout has no configured Git remote. GitHub push, Actions verification,
   release creation, and profile synchronization cannot be performed safely
   without the owner re-authenticating and choosing the destination repository.

No credentials, provider data, or unsupported performance claims were added to
the repository. Once the owner supplies valid GitHub authentication and a
permitted real-data source, rerun the release gate and complete the publication
protocol; do not reinterpret this local portfolio gate as publication approval.

## Final safety status

- Portfolio-stage local implementation: ready.
- Publication approval: pending.
- Critical findings: none.
- Remaining limitations: synthetic-only domain evidence, provider licensing and
  survivorship constraints, sign-based backtest approximation, and external
  GitHub authentication.
