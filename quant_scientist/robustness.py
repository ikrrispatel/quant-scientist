"""Sensitivity checks that do not retune the held-out candidate."""

from __future__ import annotations

from typing import Any

import pandas as pd

from .backtest import run_backtest
from .domain import ResearchSpec


def cost_sensitivity(
    scored: pd.DataFrame,
    spec: ResearchSpec,
    *,
    multipliers: tuple[float, ...] = (0.0, 1.0, 2.0),
) -> list[dict[str, Any]]:
    """Re-score a fixed signal under lower and higher costs."""

    results: list[dict[str, Any]] = []
    for multiplier in multipliers:
        if multiplier < 0:
            raise ValueError("cost multipliers cannot be negative")
        backtest = run_backtest(
            scored,
            transaction_cost_bps=spec.transaction_cost_bps * multiplier,
            spread_bps=spec.spread_bps * multiplier,
            slippage_bps=spec.slippage_bps * multiplier,
        )
        results.append({"cost_multiplier": multiplier, "metrics": backtest.metrics})
    return results


def volatility_regime_sensitivity(
    scored: pd.DataFrame,
    spec: ResearchSpec,
    *,
    volatility_column: str = "realized_vol_20",
) -> dict[str, Any]:
    """Evaluate a fixed signal in low/high volatility slices by median split."""

    if volatility_column not in scored:
        return {"status": "unavailable", "reason": f"missing {volatility_column}"}
    data = scored.dropna(subset=[volatility_column]).copy()
    if len(data) < 20:
        return {"status": "unavailable", "reason": "fewer than 20 usable regime rows"}
    threshold = float(data[volatility_column].median())
    results: dict[str, Any] = {"status": "computed", "median_threshold": threshold}
    regimes = (
        ("low_volatility", data[data[volatility_column] <= threshold]),
        ("high_volatility", data[data[volatility_column] > threshold]),
    )
    for name, subset in regimes:
        if len(subset) < 5:
            results[name] = {"status": "insufficient_rows", "rows": len(subset)}
        else:
            results[name] = {
                "rows": len(subset),
                "metrics": run_backtest(
                    subset,
                    transaction_cost_bps=spec.transaction_cost_bps,
                    spread_bps=spec.spread_bps,
                    slippage_bps=spec.slippage_bps,
                ).metrics,
            }
    return results
