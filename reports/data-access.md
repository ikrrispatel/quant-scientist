# Data-access and licensing evidence

Validation date: 2026-12-16.

## Deterministic evidence

- `examples/make_fixture.py` generated 960 synthetic OHLCV rows across three
  symbols for the committed fixture report. It is explicitly synthetic and is
  not presented as market history.
- The generated report records experiment ID
  `54123051b8028270f63e`, spec SHA-256
  `55834cfb896beafab77e227c5abfcbb3fe71266ca2568557afe0f23574034394`, and
  dataset SHA-256
  `b2819ff1721a96eccf0ae7c9ea2fc0a988c6342ec45f00183d6ee6ca4f192abf`.

## Real-provider smoke checks

- Stooq adapter: attempted `spy.us`, 2015-01-01 through 2025-12-31, output
  target `/tmp/qs-spy.us.parquet`. The provider returned a JavaScript browser
  verification page rather than CSV, so the adapter rejected it as missing
  OHLCV columns. No provider data was written or committed.
- FRED adapter: implemented and tested against a deterministic CSV response.
  A live FRED download was not used as a committed experiment dataset because
  FRED series may contain revisions and can have series-specific ownership.

## Interpretation

Historical equity-data accessibility is an external limitation in this
environment, not a fabricated result. The repository supports user-owned
downloads, records source URL/retrieval/checksum/licensing metadata, and keeps
raw provider files outside version control. It does not claim survivorship-bias
free, point-in-time, or redistribution-cleared data.
