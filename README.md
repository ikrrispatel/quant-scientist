# QuantScientist

QuantScientist is a reproducible quantitative research platform for testing a
structured financial hypothesis without allowing a model, a backtest shortcut,
or a polished chart to decide whether the evidence is valid.

The core workflow is:

```text
JSON hypothesis → validated OHLCV or return-panel data → point-in-time features
→ chronological train/validation/test → interpretable candidates
→ cost-aware next-session backtest → IC/HAC/bootstrap/FDR analysis
→ immutable SQLite run record + Markdown/JSON report
```

The repository contains no market data and does not execute live trades. A
deterministic synthetic fixture is available for CI and smoke tests; real
provider downloads are written to user-selected ignored paths and carry a
source URL, retrieval timestamp, checksum, and licensing note.

## Quick start

Requires Python 3.13–3.15 and `uv`.

```bash
uv sync --extra dev
uv run qs validate examples/hypothesis.json
uv run python examples/make_fixture.py --output /tmp/quant-scientist-fixture.csv
uv run qs run \
  --data /tmp/quant-scientist-fixture.csv \
  --spec examples/hypothesis.json \
  --registry /tmp/quant-scientist.sqlite3 \
  --output /tmp/quant-scientist-report.md \
  --source synthetic-fixture
```

For provider data, review the current terms first and keep the output outside
the repository:

```bash
uv run qs fetch-stooq --symbol spy.us --start 2015-01-01 --output /tmp/spy.us.parquet
```

Stooq data is not bundled or redistributed. The generated report is a
historical research artifact, not investment advice or a claim of future
returns.

## Genuine-data validation

The repository also contains a returns-panel adapter for Kenneth French's
25 value-weighted size/book-to-market portfolios. The raw provider archive is
not committed because the provider permits academic summaries, charts, and
figures but forbids redistribution of the data. Reproduce the local run with:

```bash
uv run qs fetch-french --output /tmp/qs-25-portfolios.zip
uv run qs run-french \
  --data /tmp/qs-25-portfolios.zip \
  --spec examples/french_hypothesis.json \
  --start 2010-01-01 \
  --end 2025-12-31 \
  --registry /tmp/qs-french-research.sqlite3 \
  --output reports/french-research-report.md
```

The validated aggregate result is in
[reports/french-research-report.md](reports/french-research-report.md), with
machine-readable metrics and SVG visualizations beside it. It covers 25
portfolios and 100,600 non-missing observations from 2010-01-04 through
2025-12-31. The raw archive remains user-held.

## What is tested

- strict machine-readable hypothesis validation and deterministic hashes;
- OHLCV schema, chronology, duplicate, finite-value, and price invariants;
- point-in-time feature availability and future-data leakage regression;
- next-open-to-close execution timing, cash/position accounting, turnover, and costs;
- Pearson/Spearman IC, HAC mean tests, moving-block bootstrap, and BH-FDR;
- train-only model standardization, immutable run IDs, failed-attempt retention,
  CLI integration, and resource-limited config loading;
- restricted-provider return-panel ingestion, next-session portfolio signals,
  dependence-aware FDR results, aggregate charts, and real-data reproducibility;
- property-based risk-metric invariants and a reproducible local benchmark.

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy quant_scientist
uv run python benchmarks/benchmark.py --output reports/benchmark.md
```

## Research integrity boundaries

The first release deliberately uses interpretable daily signals and a bounded
candidate family. Validation selects a candidate; the held-out test period is
not used for retuning. Test-family p-values are corrected with
Benjamini–Hochberg, uncertainty uses serial-dependence-aware methods, and the
report lists rejected candidates and known dataset limitations. A positive
historical result is not treated as proof of an investable strategy.

See [the architecture guide](docs/ARCHITECTURE.md), [usage and data
provenance](docs/USAGE.md), and [the working-paper template](docs/WORKING_PAPER.md).

## License and attribution

Project-owned code is MIT licensed. Reference repositories, data-provider
terms, and reuse decisions are recorded in
[references/REFERENCE_ANALYSIS.md](references/REFERENCE_ANALYSIS.md) and
[references/LICENSE_REVIEW.md](references/LICENSE_REVIEW.md). No upstream code
was copied.
