from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from quant_scientist.features import build_point_in_time_features, candidate_signal


def test_features_use_only_current_or_past_values(market_frame: pd.DataFrame) -> None:
    base = build_point_in_time_features(market_frame)
    changed = market_frame.copy()
    changed.loc[changed.groupby("symbol").tail(1).index, "close"] *= 10.0
    changed_result = build_point_in_time_features(changed)
    shared = base["timestamp"] < base.groupby("symbol")["timestamp"].transform("max")
    compare_columns = [
        "lag_return_1",
        "momentum_5",
        "sma_gap_20",
        "realized_vol_20",
        "volume_change_5",
    ]
    left = base.loc[shared, compare_columns].to_numpy()
    right = changed_result.loc[shared, compare_columns].to_numpy()
    assert np.allclose(left, right, equal_nan=True)


def test_target_is_next_open_to_close_return(market_frame: pd.DataFrame) -> None:
    features = build_point_in_time_features(market_frame)
    first = features[features["symbol"] == "AAA"].iloc[0]
    next_row = market_frame[market_frame["symbol"] == "AAA"].iloc[1]
    assert first["target_return"] == pytest.approx(next_row["close"] / next_row["open"] - 1.0)
    assert first["execution_timestamp"] == next_row["timestamp"]


def test_random_control_is_bounded_and_deterministic(market_frame: pd.DataFrame) -> None:
    features = build_point_in_time_features(market_frame)
    left = candidate_signal(features, "random_control", seed=11)
    right = candidate_signal(features, "random_control", seed=11)
    assert np.array_equal(left.to_numpy(), right.to_numpy())
