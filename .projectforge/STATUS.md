# Project status

- Phase: core kernel implemented
- Current objective: implement a reproducible quantitative research kernel and deterministic end-to-end workflow
- Classification: flagship quantitative research / ML research
- Last validation: core kernel commit `75e83e0`; `uv run pytest -q` passed with 21 tests; Ruff and mypy passed on production code; Graphify rebuilt 243 nodes / 563 edges
- Open blockers: GitHub CLI token is invalid; external historical-data download and publication require authenticated/network-enabled release execution; Stooq/FRED terms constrain redistribution
- Next action: validate the end-to-end engine, registry, CLI report, and provider adapters
- Activated tools: Serena (instructions read), native web research, uv, Ruff, pytest, Semgrep, Gitleaks, Trivy, Hyperfine, GitHub CLI (auth remediation pending)
