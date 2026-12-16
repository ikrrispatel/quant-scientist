# Independent review — QuantScientist

Review date: 2026-12-16  
Review scope: source, tests, research protocol, persistence, data adapters, CI, and release evidence  
Reviewer: Dalton (read-only independent review agent)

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

## Residual limitations

- The backtest is an explicit sign-based daily long-short/long-only research
  approximation, not an execution simulator or live trading system.
- The committed smoke dataset is synthetic. The Stooq adapter reached a
  JavaScript verification page in this environment, so no real equity data is
  bundled or represented as validated market evidence.
- The universe is caller-supplied and therefore can be survivorship-biased;
  the report keeps this limitation attached to the results.
- The benchmark is a small local synthetic workload and is not a production
  capacity claim.
- External GitHub publication remains blocked by invalid local `gh` credentials;
  no credentials were added to the repository.

## Review conclusion

No unresolved critical or high-priority implementation finding remains in the
repository-local scope. The residual items above are explicit research or
environment limitations and are carried into release readiness rather than
silently presented as solved functionality.
