# QuantScientist release readiness

Validation date: 2026-12-16/17 UTC  
Release scope: genuine-data portfolio research; v0.3.0 public publication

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
| Portfolio manifest | `python3 ../../scripts/validate_quality_manifest.py . --stage publication` | PASS |
| ProjectForge publication gate | `scripts/project_quality_gate.sh projects/quant-scientist --stage publication` | PASS after the publication ledger was closed; all applicable milestones terminal |

The genuine-data report selected `momentum_20` on validation. On the held-out
2021–2025 period it produced a -0.277 Sharpe, -26.5% net return, and -40.5%
maximum drawdown at stated costs. The equal-weight long baseline produced a
0.595 Sharpe and the train-only ridge model 0.254. None of the seven
pre-registered candidates rejected the zero-predictive-value null after FDR
correction; this is the central negative research conclusion.

## Publication decision

Publication approval is **approved** for v0.3.0. The authenticated GitHub
identity is `ikrrispatel`, and the repository, release, profile synchronization,
and contribution evidence are all recorded below:

- Repository: [ikrrispatel/quant-scientist](https://github.com/ikrrispatel/quant-scientist)
- Release: [v0.3.0](https://github.com/ikrrispatel/quant-scientist/releases/tag/v0.3.0)
- Passing Actions run for the validated code and workflow: [49983867597](https://github.com/ikrrispatel/quant-scientist/actions/runs/49983867597)
- CI remediation: commit `53a078e` gives the Gitleaks job full history so multi-commit push ranges are scanned rather than failing on a shallow checkout.
- Profile README synchronization: [ikrrispatel/ikrrispatel](https://github.com/ikrrispatel/ikrrispatel), commit `dfe5fa7`
- Contribution evidence: `../../reports/contributions/2026-12-16.md`; GitHub calendar reports 46 today, 39 yesterday, 175 in the seven-day window, and 511 in the trailing year.

The restricted French archive remains outside Git. Only aggregate results,
charts, source metadata, checksums, and the reproducibility specification are
published.

## Final safety status

- Genuine-data portfolio implementation: validated and published.
- Publication approval: approved for v0.3.0.
- Critical findings: none.
- Remaining limitations: provider portfolio construction and licensing
  constraints, sign-based backtest approximation, arbitrary candidate
  dependence beyond BH's fixed-family correction, and omitted borrow/financing/
  market-impact costs. GitHub Actions also reports non-failing Node.js 20
  deprecation annotations for third-party actions.
