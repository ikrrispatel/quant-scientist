# Engineering milestone plan

Complete this plan after scope classification and before implementation. Mark
each row `not_applicable`, `planned`, `in_progress`, `validated`, `committed`,
or `blocked`. Select only milestones justified by this project's actual scope;
do not create work to fill a contribution target.

| ID | Milestone | Applicable | Validation command/evidence | Commit | Status | Commit rationale |
|---|---|---|---|---|---|---|
| M01 | Architecture and specification | yes | `references/REFERENCE_ANALYSIS.md`, `references/LICENSE_REVIEW.md`, `.projectforge/PLAN.md` | `d0cf3a5` | committed | shared: scope docs and reference analysis are inseparable |
| M02 | Core data structures | yes | `tests/test_domain.py` (`21 passed` full kernel run) | `75e83e0` | committed | shared: core contracts and their tests are inseparable |
| M03 | Domain models and invariants | yes | `tests/test_domain.py`, `tests/test_features.py` (`future mutation` regression) | `75e83e0` | committed | shared: invariants are inseparable from typed contracts |
| M04 | Algorithms and analytical methods | yes | `tests/test_features.py`, `tests/test_statistics.py`, `tests/test_backtest.py` (`21 passed` full kernel run) | `75e83e0` | committed | shared: algorithms and reference tests are inseparable |
| M05 | Core implementation | yes | `tests/test_engine.py`, `tests/test_cli.py` (`23 passed`) | `e91ec0c` | committed | shared: engine, CLI, and report are one end-to-end workflow |
| M06 | Persistence and migrations | yes | `tests/test_registry.py` (`23 passed`) | `e91ec0c` | committed | shared: registry is inseparable from engine run identity |
| M07 | API contracts and schemas | yes | `tests/test_domain.py`, `docs/USAGE.md` | `e91ec0c` | committed | shared: JSON contract is validated at the CLI boundary |
| M08 | External integrations | yes | `tests/test_data.py`, `reports/data-access.md`, `references/LICENSE_REVIEW.md`; Stooq smoke blocked by provider JS challenge | `486953d` | committed | shared: adapters and provenance limitations are inseparable |
| M09 | Error handling and observability | yes | `tests/test_registry.py`, `tests/test_engine.py` (`23 passed`) | `e91ec0c` | committed | shared: failed-attempt persistence is part of orchestration |
| M10 | Security controls and threat remediation | yes | `tests/test_security.py`, `reports/security-scan.md`, `semgrep.yml` | `e4aae7b` | committed | shared: security evidence and CI enforcement are inseparable |
| M11 | Unit testing | yes | `pytest -q` (`29 passed`), coverage result in `reports/release-readiness.md` | `e4aae7b` | committed | shared: test evidence and release docs are inseparable |
| M12 | Integration testing | yes | `tests/test_cli.py` (`23 passed`) | `e91ec0c` | committed | shared: CLI integration is inseparable from the engine |
| M13 | Property-based testing | yes | `tests/test_properties.py` (`21 passed`) | `75e83e0` | committed | shared: property checks ship with the numerical core |
| M14 | Failure recovery and idempotency | yes | `tests/test_registry.py`, `tests/test_engine.py` | `e91ec0c` | committed | shared: deterministic rerun identity is part of persistence |
| M15 | Performance optimization | yes | `benchmarks/benchmark.py` | `e4aae7b` | committed | shared: benchmark is the measured optimization evidence |
| M16 | Reproducible benchmarking | yes | `reports/benchmark.md` | `e4aae7b` | committed | shared: benchmark script and report are inseparable |
| M17 | Frontend functionality | not_applicable | `docs/USAGE.md` |  | not_applicable |
| M18 | Accessibility and browser validation | not_applicable | `.projectforge/PLAN.md` |  | not_applicable |
| M19 | Documentation and architecture guide | yes | `README.md`, `docs/ARCHITECTURE.md`, `docs/WORKING_PAPER.md`, `reports/resume-evidence.md` | `e4aae7b` | committed | shared: documentation and verified fixture evidence ship together |
| M20 | CI/CD and release automation | yes | `.github/workflows/ci.yml` | `e4aae7b` | committed | shared: CI and security enforcement ship together |
| M21 | Independent review remediation | yes | `reports/independent-review.md` | `5300c5a` | committed | shared: scientific, persistence, resource, and CI remediation are reviewed together |
| M22 | Release preparation and publication evidence | yes | `.projectforge/quality.json`, `reports/release-readiness.md` | `920a09f` | committed | release evidence records portfolio readiness and safe publication deferral |
| M23 | Genuine financial data integration | yes | `quant_scientist/french_data.py`, `tests/test_french_data.py`, `reports/french-data-access.md` | `c64457d` | committed | provider parser, bounded ZIP handling, sentinel/missingness checks, and tests are inseparable |
| M24 | Genuine-data experiment and research evidence | yes | `quant_scientist/returns_engine.py`, `tests/test_returns_engine.py`, `reports/french-research-report.md`, `reports/french-research-report.json` | `a76a949` | committed | return-panel engine, charts, machine-readable aggregate evidence, CLI, and reproducibility spec are inseparable |
| M26 | Genuine-data independent review remediation | yes | `reports/independent-review.md`, `tests/test_cli.py`, `tests/test_returns_engine.py`, final gate output | `9899660` | committed | review findings on specification integrity, duplicate dates, parsing, assumptions, and CLI coverage are remediated together |
| M25 | Public publication and profile synchronization | yes | `reports/profile-sync/`, GitHub repository, release, and contribution report | `160d90d` | committed | public repository, v0.3.0 release, profile README synchronization, and contribution evidence are recorded together |

## Commit contract

Each terminal row must name one coherent commit and link to focused test,
security, benchmark, review, or documentation evidence. A commit may cover
multiple rows only when the changes are inseparable and independently
explainable; record `shared: ...` or `inseparable: ...` in the final column.
Never split trivial edits, create empty commits, backdate work, or commit a
milestone whose required validation is absent.

## Session handoff

Update `.projectforge/STATUS.md` after each committed milestone with the phase,
validation result, commit, remaining blockers, and next milestone. Update
`.projectforge/DECISIONS.md` when the milestone changes architecture, scope,
dependencies, or risk.
