# Genuine data access evidence

Validation date: 2026-12-16/17 UTC.

## Selected source

- Provider: Kenneth R. French Data Library.
- File: `25_Portfolios_5x5_Daily_TXT.zip`.
- URL: `https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/ftp/25_Portfolios_5x5_Daily_TXT.zip`.
- Local archive SHA-256: `f27c6901569669e4d28c6e0a050c36dd107c2576adc39db0cf6905e8017ceeea`.
- Source section: Average Value Weighted Returns -- Daily.
- Raw archive location: `/tmp/qs-25-portfolios.zip` during validation; not committed.

The provider page says the data may be used like academic colleagues use it for
summary statistics, charts, and figures, but does not permit redistribution in
any form. The project follows that restriction: only aggregate report values,
checksums, and charts are committed.

## Selected panel

The run selected 2010-01-04 through 2025-12-31 inclusive, with 25 value-weighted
size/book-to-market portfolios. It contained 4,024 trading dates, 100,600
portfolio-date slots, 100,600 non-missing observations, and zero missing values
after the provider sentinel check. Each portfolio contributed 4,024 observations.
The selected-data SHA-256 is
`f3cb662ea7ba5c4928311359d1c8d0031ee50ebd89ac6b6f7848d02c85a729be`.

## Reproduction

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

The experiment result is `545553b66fe20a163cbe` and the aggregate artifact is
`reports/french-research-report.json`. No raw observations are stored in that
artifact.
