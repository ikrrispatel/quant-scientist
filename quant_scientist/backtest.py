"""Cost-aware daily research backtest with explicit execution timing."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .domain import ValidationError
from .statistics import risk_metrics


@dataclass(frozen=True, slots=True)
class BacktestResult:
    returns: pd.DataFrame
    metrics: dict[str, float | int]


def _bounded_position(signal: pd.Series, *, long_short: bool) -> pd.Series:
    values = signal.astype(float).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    if long_short:
        return pd.Series(np.sign(values), index=signal.index, dtype=float)
    return pd.Series((values > 0).astype(float), index=signal.index)


def run_backtest(
    frame: pd.DataFrame,
    *,
    signal_column: str = "signal",
    long_short: bool = True,
    transaction_cost_bps: float = 5.0,
    spread_bps: float = 1.0,
    slippage_bps: float = 1.0,
) -> BacktestResult:
    """Backtest signals formed at close t using next-session open-to-close returns."""

    required = {"timestamp", "symbol", "target_return", signal_column}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValidationError(f"backtest missing columns: {', '.join(missing)}")
    if min(transaction_cost_bps, spread_bps, slippage_bps) < 0:
        raise ValidationError("cost assumptions cannot be negative")
    data = frame.sort_values(["symbol", "timestamp"], kind="stable").copy()
    data["position"] = data.groupby("symbol", sort=False)[signal_column].transform(
        lambda values: _bounded_position(values, long_short=long_short)
    )
    data["previous_position"] = data.groupby("symbol", sort=False)["position"].shift(1).fillna(0.0)
    data["turnover"] = (data["position"] - data["previous_position"]).abs()
    total_cost = (transaction_cost_bps + spread_bps + slippage_bps) / 10_000.0
    data["gross_return"] = data["position"] * data["target_return"]
    data["cost"] = data["turnover"] * total_cost
    data["net_return"] = data["gross_return"] - data["cost"]
    daily = (
        data.groupby("timestamp", as_index=False)
        .agg(
            gross_return=("gross_return", "mean"),
            cost=("cost", "mean"),
            net_return=("net_return", "mean"),
            turnover=("turnover", "mean"),
            gross_exposure=("position", lambda values: float(np.mean(np.abs(values)))),
        )
        .sort_values("timestamp")
    )
    metrics = risk_metrics(daily["net_return"])
    metrics.update(
        {
            "gross_return_total": float((1.0 + daily["gross_return"]).prod() - 1.0),
            "net_return_total": float((1.0 + daily["net_return"]).prod() - 1.0),
            "total_cost": float(daily["cost"].sum()),
            "average_turnover": float(daily["turnover"].mean()),
            "average_gross_exposure": float(daily["gross_exposure"].mean()),
            "trade_count": int((data["turnover"] > 0).sum()),
        }
    )
    return BacktestResult(returns=daily.reset_index(drop=True), metrics=metrics)
