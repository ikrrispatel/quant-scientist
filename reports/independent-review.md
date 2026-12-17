# Independent review — QuantScientist

Review date: 2026-12-16/17 UTC  
Review scope: source, tests, research protocol, persistence, data adapters, CI, restricted-data licensing, and release evidence  
Reviewers: Dalton and Feynman (read-only independent review agents)

The review was performed against the implemented repository rather than the
planning documents alone. The reviewer did not edit the repository. Findings
were reproduced or checked by the primary agent, then remediated before the
portfolio gate.

## Findings and disposition

| Finding | Risk | Disposition | Evidence |
|---|---|---|---|
| Chronological splits used signal timestamps without fully purging execution timestamps. | High | Remediated. Train, validation, and test partitions now constrain both signal and next-session execution dates. | `quant_scientist/engine.py`, `tests/test_engine.py::test_split_purges_targets_at_period_boundaries` |
| `train_start` and `research_universe` were not enforced. | High | Remediated. Missing requested symbols fail validation and extra symbols are excluded before fingerprinting and modeling. | `quant_scientist/engine.py`, `quant_scientist/domain.py` |
| Candidate FDR used IID pooled observations for dependent panel/time-series data. | High | Remediated. Candidate inference now uses date-level cross-sectional IC with HAC testing when available, with a documented daily-return fallback. | `quant_scientist/engine.py`, `quant_scientist/statistics.py`, `quant_scientist/report.py` |
| Cache identity omitted provenance and could remain stale after code changes. | High | Remediated. Run identity includes a package code fingerprint, source metadata, license note, adjusted-price flag, spec hash, and dataset hash. | `quant_scientist/engine.py`, `tests/test_engine.py::test_provenance_is_part_of_cached_run_identity` |
| Candidate-attempt persistence overwrote prior failures and concurrent starts were not serialized. | High | Remediated. Attempts are append-only and `BEGIN IMMEDIATE` serializes run creation; an existing running run is rejected. | `quant_scientist/registry.py`, `tests/test_registry.py::test_registry_keeps_append_only_attempt_history_on_retry` |
| Data adapters lacked explicit aggregate resource bounds. | High | Remediated. File, response, row, symbol-count, manifest-size, and chunked CSV limits are enforced. | `quant_scientist/data.py`, `tests/test_data.py` |
| Saved Parquet artifacts did not durably carry provider provenance. | Medium | Remediated. Parquet artifacts write a bounded JSON sidecar and loaders validate and attach it. Adjusted-price metadata is preserved. | `quant_scientist/data.py`, `tests/test_data.py::test_parquet_sidecar_preserves_provenance` |
| Random-control robustness regenerated a different signal on the test subset. | Medium | Remediated. Robustness reuses the signal generated on the full usable frame. | `quant_scientist/engine.py`, `tests/test_engine.py::test_random_control_robustness_reuses_original_signal` |
| CI used an unavailable remote Semgrep pack and omitted filesystem vulnerability scanning. | Medium | Remediated. CI uses repository-local Semgrep rules and adds Trivy filesystem scanning; the local ProjectForge gate runs both as well. | `.github/workflows/ci.yml`, `semgrep.yml`, `reports/security-scan.md` |
| Quality manifest remained at initializer defaults. | Medium | Remediated. It is now classified as flagship quantitative research with project-specific portfolio evidence. | `.projectforge/quality.json` |
| French return-panel code ignored declared predictors/target semantics in favor of hidden hardcoded features. | High | Remediated. The return engine validates the declared target, requires candidate features to appear in `spec.predictors`, uses those predictors for row usability and ridge fitting, and derives report hypotheses from the specification. | `quant_scientist/returns_engine.py`, `examples/french_hypothesis.json`, `tests/test_returns_engine.py::test_return_spec_predictors_are_authoritative` |
| Duplicate symbol/date rows could shift a same-day target into the signal row. | High | Remediated. The French parser and return feature builder reject duplicate dates/rows and require target timestamps to be strictly later. | `quant_scientist/french_data.py`, `quant_scientist/returns_engine.py`, `tests/test_returns_engine.py::test_return_features_reject_duplicate_symbol_dates` |
| Malformed provider tokens were silently coerced to missing values. | Medium | Remediated. Only the documented numeric sentinel values are treated as missing; malformed tokens fail parsing. | `quant_scientist/french_data.py`, `tests/test_french_data.py` |
| Parser depended on a fixed three-line provider header. | Medium | Remediated. Parsing now locates the first date-shaped row after the section marker and validates subsequent row widths. | `quant_scientist/french_data.py`, `tests/test_french_data.py` |
| Genuine-data CLI path lacked integration coverage. | Medium | Remediated. The CLI test runs `run-french` end-to-end against a local provider-shaped fixture and checks report/chart artifacts. | `tests/test_cli.py::test_cli_runs_french_return_panel` |
| BH correction did not model arbitrary dependence among related candidates. | Medium | Remediated by explicit disclosure. The fixed-family BH assumption and its limitation are included in the machine-readable result, report, and limitations. | `quant_scientist/returns_engine.py`, `quant_scientist/returns_report.py` |
| Partition-reset and omitted-cost conventions were not explicit in the genuine-data report. | Medium | Remediated. The report states that partitions start flat and charge initial entry turnover, and that borrow, financing, and market impact are excluded. | `quant_scientist/returns_report.py`, `reports/french-research-report.md` |
| French extension had an unformatted source line. | Low | Remediated. Ruff format and the full suite pass. | `quant_scientist/french_data.py`, final gate output |

## Residual limitations

- The backtest is an explicit sign-based daily long-short/long-only research
  approximation, not an execution simulator or live trading system.
- The committed smoke dataset is synthetic, while the genuine-data result uses
  restricted daily characteristic-portfolio returns rather than individual
  security OHLCV bars.
- The universe is caller-supplied and therefore can be survivorship-biased;
  the report keeps this limitation attached to the results.
- The benchmark is a small local synthetic workload and is not a production
  capacity claim.
- The French provider forbids redistribution, so the raw archive remains
  user-held; no restricted data or credentials are committed.

## Review conclusion

No unresolved critical or high-priority implementation finding remains in the
repository-local scope. The residual items above are explicit research or
licensing limitations and are carried into release readiness rather than
silently presented as solved functionality.
