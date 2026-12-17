# QuantScientist release readiness

Validation date: 2026-12-16/17 UTC  
Release scope: genuine-data portfolio research; publication preparation

## Implemented release surface

QuantScientist now provides a provenance-first, deterministic hypothesis-to-
report workflow for daily OHLCV and direct return-panel research. The release
surface includes typed specifications, chronology-safe features and execution
dates, train-only model preprocessing, cost-aware backtests, block
bootstrap/HAC statistics, dependence-aware candidate inference with FDR
correction, negative controls, robustness analysis, Parquet provenance
sidecars, restricted-provider checksums, aggregate SVG visualizations, and an
append-only SQLite experiment registry.

## Validation evidence

| Gate | Command or artifact | Result |
|---|---|---|
| Unit/integration/property tests | `UV_CACHE_DIR=/tmp/qs-uv-cache uv run pytest -q` | PASS — 36 tests |
| Coverage | `uv run pytest -q --cov=quant_scientist --cov-report=term-missing --cov-report=xml` | PASS — 76% total line coverage; durable result recorded here |
| Lint/format/types | `uv run ruff check .`; `uv run ruff format --check .`; `uv run mypy quant_scientist` | PASS |
| Security | Gitleaks, repository-local Semgrep, and Trivy filesystem scan | PASS — no leaks, 0 Semgrep findings, 0 Trivy vulnerabilities/secrets/misconfigurations |
| Fixture domain validation | `uv run qs run ... --source synthetic-fixture` | PASS — 4 candidates, 960 rows, 3 symbols, 393/195/303 chronological partitions |
| Genuine-data domain validation | `uv run qs run-french --data /tmp/qs-25-portfolios.zip --spec examples/french_hypothesis.json --start 2010-01-01 --end 2025-12-31` | PASS — 25 portfolios, 100,600 observations, zero missing values, 42,550/25,150/31,350 partitions |
| Benchmark | `uv run python benchmarks/benchmark.py --output reports/benchmark.md` | PASS — 40,000 synthetic rows; feature construction 0.014089s; backtest 0.081938s |
| Independent review | `reports/independent-review.md` | PASS — specification integrity, duplicate-date leakage, malformed-token handling, CLI coverage, and assumption disclosures remediated |
| Portfolio manifest | `python3 ../../scripts/validate_quality_manifest.py . --stage portfolio` | PASS |
| ProjectForge portfolio gate | `scripts/project_quality_gate.sh projects/quant-scientist --stage portfolio` | PASS before genuine-data extension; rerun required after final publication commit |

The genuine-data report selected `momentum_20` on validation. On the held-out
2021–2025 period it produced a -0.277 Sharpe, -26.5% net return, and -40.5%
maximum drawdown at stated costs. The equal-weight long baseline produced a
0.595 Sharpe and the train-only ridge model 0.254. None of the seven
pre-registered candidates rejected the zero-predictive-value null after FDR
correction; this is the central negative research conclusion.

## Publication decision

The documented macOS keyring environment now authenticates as `ikrrispatel`
without exposing a token. The public repository does not yet exist; publication
is the next release-stage action after the final independent-review commit and
complete gate. The restricted French archive remains outside Git, and only
aggregate results, charts, source metadata, and checksums are eligible for
publication.

## Final safety status

- Genuine-data portfolio implementation: ready for final publication gate.
- Publication approval: pending.
- Critical findings: none.
- Remaining limitations: provider portfolio construction and licensing
  constraints, sign-based backtest approximation, arbitrary candidate
  dependence beyond BH's fixed-family correction, and omitted borrow/financing/
  market-impact costs.
