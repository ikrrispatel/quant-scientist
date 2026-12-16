# Architecture

## Boundaries

```text
CLI / JSON specs
      │
      ▼
domain.py ─── data.py ─── features.py ─── engine.py
                                            │
                  ┌─────────────────────────┼──────────────────────┐
                  ▼                         ▼                      ▼
             statistics.py             backtest.py             models.py
                  │                         │                      │
                  └─────────────────────────┴──────────────────────┘
                                            ▼
                                   registry.py + report.py
```

- `domain.py` validates the research contract before any data processing. Its
  canonical JSON hash is part of the run identity.
- `data.py` normalizes OHLCV rows, rejects invalid prices/conflicting
  duplicates, fingerprints datasets, and contains provider adapters. It never
  imputes missing prices.
- `features.py` calculates close-time features and an explicitly shifted
  next-open-to-close target. Feature availability is preserved in the output.
- `engine.py` freezes the validated config, applies chronological splits,
  executes a bounded candidate family, records both successes and failures,
  applies FDR across candidate p-values, and evaluates a train-only ridge
  baseline.
- `statistics.py` separates signal quality (IC) from financial usefulness
  (cost-aware portfolio metrics). Moving-block bootstrap and HAC-style tests
  avoid presenting IID intervals as time-series evidence.
- `backtest.py` applies positions formed at close t to the next-session target
  and charges turnover-based costs. It does not simulate live order routing.
- `registry.py` is a small SQLite research memory: an experiment row is
  immutable by run ID/config/data fingerprint, while each candidate attempt is
  retained.
- `report.py` renders only values from the stored result; it does not generate
  numerical findings or ask a model to interpret them.

## Research lifecycle

1. Validate a JSON hypothesis and hash it.
2. Normalize data and compute a dataset checksum/manifest.
3. Build features using only information available at close t.
4. Split by dates into train, validation, and untouched test periods.
5. Evaluate interpretable candidate signals and a train-only ridge model.
6. Select candidates using validation only; correct the exploratory test family.
7. Backtest next-open-to-close with explicit transaction costs.
8. Persist success/failure and render a provenance-rich report.

## Deliberate limitations

The first release is a daily research approximation. It does not model order
books, market impact, intraday corporate actions, delistings, point-in-time
membership, or live broker execution. Those are limitations, not hidden
assumptions. The report surfaces survivorship and source limitations for every
run.
