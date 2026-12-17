# Usage and data provenance

## Deterministic local run

```bash
uv sync --locked --extra dev
uv run python examples/make_fixture.py --output /tmp/qs-fixture.csv
uv run qs run --data /tmp/qs-fixture.csv \
  --spec examples/hypothesis.json \
  --registry /tmp/qs.sqlite3 \
  --output /tmp/qs-report.md \
  --source synthetic-fixture
```

The fixture is generated from a seeded random process and is not historical
financial data. It proves the workflow, not signal quality.

## Provider download

The Stooq adapter accepts bounded daily downloads and writes Parquet to an
explicit output path:

```bash
uv run qs fetch-stooq \
  --symbol spy.us \
  --start 2015-01-01 \
  --end 2025-12-31 \
  --output /tmp/spy.us.parquet
```

The manifest printed by the command includes source URL, retrieval time,
symbols, row count, date range, adjusted-price flag, and SHA-256. Do not place
the file under the repository or publish it without reviewing the provider's
current terms. Stooq is a provider adapter, not a redistribution license.

## Restricted real-data return panel

The genuine-data validation uses the Kenneth French Data Library's
`25_Portfolios_5x5_Daily_TXT.zip`. The provider's page states that academic
users may produce summary statistics, charts, and figures but may not
redistribute the data. Keep the archive outside the repository:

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

This path evaluates daily returns directly; it does not fabricate OHLCV bars.
The report records the raw archive checksum, selected-data checksum, asset
count, date range, missingness, split sizes, aggregate metrics, and charts.

## Input contract

Local CSV/Parquet data must contain:

`timestamp, symbol, open, high, low, close, volume`

Timestamps are normalized to UTC day boundaries. Prices must be positive,
high/low must bracket open and close, volume must be non-negative, and
conflicting duplicate symbol/date rows are rejected. Missing prices are not
silently filled.

## Interpreting results

The validation period determines the selected candidate. The held-out test
period is evaluated after selection. FDR-adjusted p-values describe the tested
candidate family; they do not turn an exploratory analysis into a guarantee.
Review the dataset limitations, transaction costs, drawdown, turnover, and
negative controls before drawing any conclusion.
