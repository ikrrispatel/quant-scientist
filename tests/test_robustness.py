from __future__ import annotations

from quant_scientist.features import build_point_in_time_features
from quant_scientist.robustness import cost_sensitivity, volatility_regime_sensitivity


def test_robustness_keeps_fixed_signal_and_changes_only_cost(market_frame, research_spec) -> None:
    features = build_point_in_time_features(market_frame).dropna(
        subset=["momentum_5", "target_return", "realized_vol_20"]
    )
    scored = features[["timestamp", "symbol", "target_return", "realized_vol_20"]].copy()
    scored["signal"] = features["momentum_5"]
    results = cost_sensitivity(scored, research_spec)
    assert [item["cost_multiplier"] for item in results] == [0.0, 1.0, 2.0]
    assert results[2]["metrics"]["total_cost"] > results[0]["metrics"]["total_cost"]
    assert volatility_regime_sensitivity(scored, research_spec)["status"] == "computed"
