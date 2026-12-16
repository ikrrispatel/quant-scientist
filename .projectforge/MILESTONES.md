# Engineering milestone plan

Complete this plan after scope classification and before implementation. Mark
each row `not_applicable`, `planned`, `in_progress`, `validated`, `committed`,
or `blocked`. Select only milestones justified by this project's actual scope;
do not create work to fill a contribution target.

| ID | Milestone | Applicability rationale | Validation command/evidence | Commit | Status | Commit rationale |
|---|---|---|---|---|---|---|
| M01 | Architecture and specification | Flagship quantitative-research platform needs explicit scope, non-goals, data limits, and acceptance evidence. | `references/REFERENCE_ANALYSIS.md`, `references/LICENSE_REVIEW.md`, `.projectforge/PLAN.md` | `d0cf3a5` | committed | shared: scope docs and reference analysis are inseparable |
| M02 | Core data structures | Hypotheses, splits, costs, dataset manifests, and result records are the platform's typed contracts. | `tests/test_domain.py` (`21 passed` full kernel run) | `75e83e0` | committed |
| M03 | Domain models and invariants | Research validity depends on chronology, availability timestamps, immutable configurations, and bounded search. | `tests/test_domain.py`, `tests/test_features.py` (`future mutation` regression) | `75e83e0` | committed | shared: invariants are inseparable from typed contracts |
| M04 | Algorithms and analytical methods | Feature engineering, baselines, ridge modeling, IC statistics, FDR, bootstrap, risk, and cost-aware backtests are core behavior. | `tests/test_features.py`, `tests/test_statistics.py`, `tests/test_backtest.py` (`21 passed` full kernel run) | `75e83e0` | committed |
| M05 | Core implementation | End-to-end hypothesis-to-report workflow is the primary deliverable. | `tests/test_engine.py`, `tests/test_cli.py` |  | planned |
| M06 | Persistence and migrations | SQLite registry and versioned dataset manifests make attempts and reruns durable. | `tests/test_registry.py` |  | planned |
| M07 | API contracts and schemas | CLI/config JSON schema is the public contract; no network service is in scope. | `tests/test_domain.py`, `docs/USAGE.md` |  | planned |
| M08 | External integrations | Stooq/FRED-compatible download adapters are optional, provenance-first integrations with no committed data. | `tests/test_data.py`, `references/LICENSE_REVIEW.md`; live provider smoke deferred to network-enabled validation |  | in_progress |
| M09 | Error handling and observability | Failed experiments remain recorded with structured errors and logs. | `tests/test_registry.py`, `tests/test_engine.py` |  | planned |
| M10 | Security controls and threat remediation | Safe config parsing, bounded workloads, no arbitrary code execution, artifact-path controls, and secret scans are required. | `tests/test_security.py`, Semgrep/Gitleaks reports |  | planned |
| M11 | Unit testing | Numerical and financial invariants need focused deterministic tests. | `pytest -q` |  | planned |
| M12 | Integration testing | A deterministic CLI run must create a registry record and report from fixture data. | `tests/test_cli.py` |  | planned |
| M13 | Property-based testing | Portfolio accounting and split invariants benefit from generated-array tests; Hypothesis remains a test-only dependency. | `tests/test_properties.py` (`21 passed`) | `75e83e0` | committed |
| M14 | Failure recovery and idempotency | Run identifiers/config hashes and recorded failures support safe reruns without silent loss. | `tests/test_registry.py`, `tests/test_engine.py` |  | planned |
| M15 | Performance optimization | Vectorized feature and backtest paths are required; no premature accelerator dependency is required. | `benchmarks/benchmark.py` |  | planned |
| M16 | Reproducible benchmarking | Benchmarks record hardware, software, scale, and command; claims stay local and bounded. | `reports/benchmark.md` |  | planned |
| M17 | Frontend functionality | Not applicable: the project differentiates through a reproducible research CLI and generated analytical report, not a dashboard. | `docs/USAGE.md` |  | not_applicable |
| M18 | Accessibility and browser validation | Not applicable: no browser UI is shipped; Markdown/CSV artifacts remain text-accessible. | `.projectforge/PLAN.md` |  | not_applicable |
| M19 | Documentation and architecture guide | Research integrity, assumptions, limitations, sources, and interview evidence must be inspectable. | `README.md`, `docs/ARCHITECTURE.md`, `docs/WORKING_PAPER.md`, `reports/resume-evidence.md` |  | planned |
| M20 | CI/CD and release automation | CI must run tests, lint, typing, security, and deterministic smoke research with least privilege. | `.github/workflows/ci.yml` |  | planned |
| M21 | Independent review remediation | Scientific, engineering, security, and licensing review findings must be recorded and fixed before release. | `reports/independent-review.md` |  | planned |
| M22 | Release preparation and publication evidence | Strict ProjectForge gate, clean history, license review, contribution report, and publication decision are required. | `.projectforge/quality.json`, `reports/release-readiness.md` |  | planned |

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
