from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from quant_scientist.domain import ResearchSpec


@pytest.fixture
def market_frame() -> pd.DataFrame:
    rng = np.random.default_rng(42)
    dates = pd.bdate_range("2018-01-01", periods=320, tz="UTC")
    records: list[dict[str, object]] = []
    for symbol_index, symbol in enumerate(("AAA", "BBB", "CCC")):
        previous_close = 100.0 + symbol_index * 20.0
        for timestamp in dates:
            open_price = previous_close * (1.0 + rng.normal(0.0001, 0.002))
            close_price = open_price * (1.0 + rng.normal(0.0003, 0.008))
            high = max(open_price, close_price) * (1.0 + abs(rng.normal(0.0, 0.001)))
            low = min(open_price, close_price) * (1.0 - abs(rng.normal(0.0, 0.001)))
            records.append(
                {
                    "timestamp": timestamp,
                    "symbol": symbol,
                    "open": open_price,
                    "high": high,
                    "low": low,
                    "close": close_price,
                    "volume": 1_000_000.0 + abs(rng.normal(0.0, 100_000.0)),
                }
            )
            previous_close = close_price
    return pd.DataFrame.from_records(records)


@pytest.fixture
def research_spec() -> ResearchSpec:
    return ResearchSpec(
        research_question="Do interpretable close-time signals predict the next session?",
        rationale="Momentum and mean reversion are simple, falsifiable baselines.",
        predictors=(
            "lag_return_1",
            "momentum_5",
            "sma_gap_20",
            "realized_vol_20",
            "volume_change_5",
        ),
        target_variable="next_open_to_close_return",
        prediction_horizon=1,
        expected_relationship="Signals may have weak and unstable predictive value.",
        research_universe=("AAA", "BBB", "CCC"),
        train_start="2018-01-01",
        validation_start="2018-08-01",
        test_start="2018-11-01",
        test_end="2019-03-31",
        null_hypothesis="The candidate signal has zero out-of-sample predictive value.",
        evaluation_metrics=("pearson_ic", "spearman_ic", "sharpe", "max_drawdown", "turnover"),
        significance_level=0.05,
        transaction_cost_bps=5.0,
        spread_bps=1.0,
        slippage_bps=1.0,
        known_confounders=("market regime", "survivorship bias"),
        rejection_criteria=(
            "test FDR-adjusted p-value above q",
            "cost-adjusted performance is unstable",
        ),
    )
