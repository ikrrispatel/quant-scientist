# Project status

- Phase: portfolio validation complete; publication blocked by external credentials/data access
- Current objective: preserve a safe local delivery and hand off exact release blockers
- Classification: flagship quantitative research / ML research
- Last validation: commits `d0cf3a5`, `b5fb245`, `75e83e0`, `e91ec0c`, `486953d`, `e4aae7b`, `da91be2`, `edef56f`, `7a74ff3`, `42e8221`, `5300c5a`, and `920a09f`; `uv run pytest -q` passed with 29 tests; Ruff, format check, and mypy passed; coverage is 79%; Gitleaks, Trivy, and repository-local Semgrep passed; fixture report and benchmark are committed; Graphify rebuilt 367 nodes / 786 edges; independent review remediation and release-readiness evidence are recorded
- Open blockers: GitHub CLI token is invalid; Stooq returned a JavaScript verification page so no real equity dataset was available in this environment; remote Semgrep pack URL returned 404; publication requires authenticated GitHub execution
- Next action: run the strict ProjectForge portfolio gate from the clean tree and hand off the documented GitHub authentication and real-data blockers
- Activated tools: Serena (instructions read), native web research, uv, Ruff, pytest, Semgrep, Gitleaks, Trivy, Hyperfine, GitHub CLI (auth remediation pending)
