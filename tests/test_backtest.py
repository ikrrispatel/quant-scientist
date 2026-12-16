from __future__ import annotations

import pandas as pd
import pytest

from quant_scientist.backtest import run_backtest


def test_backtest_charges_turnover_and_keeps_cash_when_flat() -> None:
    frame = pd.DataFrame(
        {
            "timestamp": pd.date_range("2020-01-01", periods=4, tz="UTC"),
            "symbol": ["AAA"] * 4,
            "target_return": [0.10, -0.05, 0.02, 0.00],
            "signal": [1.0, 0.0, -1.0, 0.0],
        }
    )
    result = run_backtest(frame, transaction_cost_bps=100, spread_bps=0, slippage_bps=0)
    assert result.metrics["trade_count"] == 4
    assert result.metrics["total_cost"] > 0
    assert result.returns["gross_return"].iloc[1] == 0.0
    assert result.returns["net_return"].iloc[1] < 0.0


def test_backtest_is_explicitly_long_only_when_requested() -> None:
    frame = pd.DataFrame(
        {
            "timestamp": pd.date_range("2020-01-01", periods=2, tz="UTC"),
            "symbol": ["AAA", "AAA"],
            "target_return": [-0.10, 0.10],
            "signal": [-1.0, 1.0],
        }
    )
    result = run_backtest(
        frame, long_short=False, transaction_cost_bps=0, spread_bps=0, slippage_bps=0
    )
    assert result.metrics["gross_return_total"] == pytest.approx(0.10)
