# QuantScientist genuine-data research report

> This report contains aggregate research evidence from a restricted provider dataset. It is not investment advice and does not redistribute raw observations.

## Research hypotheses

- Do pre-registered momentum, reversal, volatility, and cross-sectional signals predict next-session returns across 25 Kenneth French characteristic portfolios?
- Expected relationship: Short-horizon momentum and cross-sectional ranking may be unstable; volatility scaling may improve risk-adjusted performance but is not expected to guarantee positive returns.
- Null hypothesis: Each candidate has zero next-session predictive value after chronological evaluation and multiple-testing correction.
- Pre-registered candidate family: momentum_5, momentum_20, mean_reversion_5, volatility_scaled_momentum, cross_sectional_momentum_60, low_volatility, random_control

## Dataset provenance

- Source: Kenneth French Data Library
- Source URL: https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/ftp/25_Portfolios_5x5_Daily_TXT.zip
- Weighting: value
- Date range: 2010-01-04 to 2025-12-31
- Assets: 25 characteristic portfolios
- Observations: 100600 non-missing return observations out of 100600 slots
- Missing observations: 0
- Observations per asset: 4024 to 4024
- Local archive SHA-256: `f27c6901569669e4d28c6e0a050c36dd107c2576adc39db0cf6905e8017ceeea`
- Selected data SHA-256: `f3cb662ea7ba5c4928311359d1c8d0031ee50ebd89ac6b6f7848d02c85a729be`
- Usage restriction: Provider permits academic-style summaries, charts, and figures but forbids redistribution of the data; raw files remain user-held and are not committed.

## Mathematical methodology

For portfolio i on date t, the target is the next observed daily simple return r(i,t+1). Signals are formed only from returns through t.

- Momentum(w): sum of the previous w daily returns.
- Mean reversion(5): -Momentum(5).
- Volatility-scaled momentum: Momentum(20) / rolling standard deviation(20).
- Cross-sectional momentum: the within-date percentile rank of Momentum(60), centered at zero.
- Positions: sign(signal), with daily turnover costs of 5.0 + 1.0 + 1.0 bps.
- Predictors are the specification's declared features: momentum_5, momentum_20, momentum_60, realized_vol_20, volatility_scaled_momentum, rank_momentum_60, rank_low_volatility.
- Inference: date-level cross-sectional information coefficients with HAC mean tests; confidence intervals use moving-block bootstrap; candidate p-values use Benjamini-Hochberg FDR.
- BH caveat: the fixed candidate family contains related signals; arbitrary dependence among candidate p-values is not modeled.
- Partition convention: each train/validation/test backtest starts flat, so initial entry turnover is charged; borrow, financing, and market impact are excluded.

## Experimental design

- Experiment ID: `545553b66fe20a163cbe`
- Spec SHA-256: `b50336ed08477447fbbf02305d0c2c2a5d90da922638ecf8d2fdbb5623e5a0af`
- Train / validation / held-out rows: 42550 / 25150 / 31350
- Number of evaluated candidates: 7
- Candidate selected only on validation: `momentum_20`

## Candidate results

| Candidate | Validation Sharpe | Held-out Sharpe | Held-out net return | Held-out max drawdown | Bootstrap 95% mean interval | Dependence-aware p | FDR-adjusted p | Reject |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| momentum_5 | 0.209188 | -0.401463 | -0.332444 | -0.424469 | [-0.000776486, 0.000230331] | 0.594856 | 0.697973 | False |
| momentum_20 | 0.253298 | -0.277243 | -0.264837 | -0.405485 | [-0.000752379, 0.000390545] | 0.849143 | 0.849143 | False |
| mean_reversion_5 | -0.826301 | -0.463801 | -0.367087 | -0.396351 | [-0.000776494, 0.000173363] | 0.594856 | 0.697973 | False |
| volatility_scaled_momentum | 0.253298 | -0.277243 | -0.264837 | -0.405485 | [-0.000752379, 0.000390545] | 0.398267 | 0.697973 | False |
| cross_sectional_momentum_60 | -0.188613 | -0.687707 | -0.153622 | -0.215372 | [-0.000287023, 4.99848e-05] | 0.598262 | 0.697973 | False |
| low_volatility | 0.0610236 | -0.209333 | -0.0663373 | -0.112246 | [-0.000242865, 0.000141388] | 0.169948 | 0.594817 | False |
| random_control | -3.45564 | -3.66502 | -0.574029 | -0.580693 | [-0.00084551, -0.000514347] | 0.0335351 | 0.234746 | False |

## Baselines and model comparison

- Equal-weight long baseline held-out Sharpe: `0.59498`; net return: `0.656792`.
- Ridge fit rows: `42550`; preprocessing: standardization means/scales fit on train only.
- Ridge validation Sharpe: `-0.150146`.
- Ridge held-out Sharpe: `0.254111`.
- Ridge held-out max drawdown: `-0.21975`.

## Cost, risk, and robustness

The selected candidate is held fixed while cost assumptions and volatility regimes vary.

| Cost multiplier | Net return | Sharpe | Max drawdown | Total cost |
|---:|---:|---:|---:|---:|
| 0 | -0.134977 | -0.0855246 | -0.343136 | 0 |
| 1 | -0.264837 | -0.277243 | -0.405485 | 0.162652 |
| 2 | -0.375243 | -0.468871 | -0.47931 | 0.325304 |

Volatility regime status: `computed`.

## Rejected hypotheses and negative findings

- `momentum_5` did not reject the zero-predictive-value null after FDR correction.
- `momentum_20` did not reject the zero-predictive-value null after FDR correction.
- `mean_reversion_5` did not reject the zero-predictive-value null after FDR correction.
- `volatility_scaled_momentum` did not reject the zero-predictive-value null after FDR correction.
- `cross_sectional_momentum_60` did not reject the zero-predictive-value null after FDR correction.
- `low_volatility` did not reject the zero-predictive-value null after FDR correction.
- `random_control` did not reject the zero-predictive-value null after FDR correction.
- The source contains portfolio returns, not individual security OHLCV bars; results are asset-pricing portfolio evidence.
- French Data Library portfolios inherit CRSP/Compustat construction, delisting, and formation rules described by the provider.
- The source forbids redistribution; only aggregate results, charts, provenance, and checksums are committed.
- The sign-based daily backtest is a research approximation and does not model market impact, borrow fees, or intraday execution.
- Each chronological partition starts from a flat position, so the first held-out entry incurs turnover cost; borrow, financing, and market-impact costs are not modeled.
- Benjamini-Hochberg is applied to a fixed family of related candidate p-values; arbitrary candidate dependence is not modeled beyond the date-level HAC inference.
- Historical portfolio returns are not a promise of future returns or investment advice.

## Visualizations and reproducibility

- Visualizations: `reports/french-research-artifacts/held-out-equity-curves.svg` and `reports/french-research-artifacts/held-out-sharpe-by-hypothesis.svg`.
- Download the provider archive with `uv run qs fetch-french --output /tmp/qs-25-portfolios.zip`, then rerun the documented `qs run-french` command. The raw archive is intentionally not committed.
- Code fingerprint: `3e587f4409f11abaa4d6541e25b7d83e1d1724a7aee72791a63e0274546b3464`.
