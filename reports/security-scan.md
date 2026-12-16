# Security scan evidence

Validation date: 2026-12-16.

| Check | Command | Result |
|---|---|---|
| Secret scan | `gitleaks dir --no-banner --redact --exit-code 1 .` | PASS — no leaks found; `.gitleaks.toml` excludes only ignored generated Graphify/virtualenv directories |
| Dependency/filesystem scan | `trivy fs --scanners vuln,secret,misconfig --quiet .` | PASS — `uv.lock`: 0 vulnerabilities; no secrets/misconfigurations reported |
| Static security rules | `semgrep scan --config semgrep.yml --error --metrics off quant_scientist tests examples benchmarks` | PASS — 3 repository-local rules, 0 findings |
| Remote Semgrep pack | `p/python.security` | Not usable in this environment: the current pack URL returned HTTP 404; local rules cover dynamic Python, subprocess, and pickle-loading hazards |

The code contains no arbitrary configuration execution, model-artifact loading,
live-trading integration, broker credential path, or shell subprocess. Configs
are bounded JSON and provider responses are size-limited.
