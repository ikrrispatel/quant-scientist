"""Point-in-time financial feature construction."""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pandas as pd

from .domain import ValidationError

FEATURE_NAMES = (
    "lag_return_1",
    "momentum_5",
    "sma_gap_20",
    "realized_vol_20",
    "volume_change_5",
)


def _grouped(data: pd.DataFrame, column: str) -> pd.core.groupby.SeriesGroupBy:
    return data.groupby("symbol", sort=False, group_keys=False)[column]


def build_point_in_time_features(
    frame: pd.DataFrame,
    *,
    horizon: int = 1,
    feature_names: Iterable[str] = FEATURE_NAMES,
) -> pd.DataFrame:
    """Build close-time features and next-session open-to-close targets.

    Every feature is computed from the current or earlier close/volume. The
    target is intentionally shifted forward and is never used in feature
    calculations. The resulting ``availability_timestamp`` is the close date
    at which a research decision is allowed to be made.
    """

    if horizon != 1:
        raise ValidationError("the daily execution model currently supports horizon=1 only")
    data = frame.sort_values(["symbol", "timestamp"], kind="stable").copy()
    requested = tuple(feature_names)
    unknown = sorted(set(requested) - set(FEATURE_NAMES))
    if unknown:
        raise ValidationError(f"unknown features: {', '.join(unknown)}")
    grouped = data.groupby("symbol", sort=False, group_keys=False)
    returns = grouped["close"].pct_change()
    close = data["close"]
    calculations: dict[str, pd.Series] = {
        "lag_return_1": returns,
        "momentum_5": grouped["close"].pct_change(5),
        "sma_gap_20": close
        / grouped["close"].transform(lambda values: values.rolling(20, min_periods=20).mean())
        - 1.0,
        "realized_vol_20": grouped["close"]
        .pct_change()
        .groupby(data["symbol"], sort=False)
        .transform(lambda values: values.rolling(20, min_periods=20).std(ddof=1)),
        "volume_change_5": grouped["volume"].pct_change(5),
    }
    for name in requested:
        data[name] = calculations[name].astype(float)
    next_open = grouped["open"].shift(-1)
    next_close = grouped["close"].shift(-1)
    data["target_return"] = next_close / next_open - 1.0
    data["availability_timestamp"] = data["timestamp"]
    data["execution_timestamp"] = grouped["timestamp"].shift(-1)
    data["target_available_after"] = data["execution_timestamp"]
    return data


def candidate_signal(features: pd.DataFrame, candidate: str, *, seed: int = 7) -> pd.Series:
    """Return a bounded candidate signal; no candidate can execute code."""

    if candidate == "momentum_5":
        return features["momentum_5"]
    if candidate == "mean_reversion_5":
        return -features["momentum_5"]
    if candidate == "trend_combo":
        return 0.5 * features["momentum_5"] + 0.5 * features["sma_gap_20"]
    if candidate == "random_control":
        rng = np.random.default_rng(seed)
        values = rng.normal(0.0, 1.0, len(features))
        return pd.Series(values, index=features.index, name=candidate)
    raise ValidationError(f"unsupported candidate signal: {candidate}")


def usable_rows(features: pd.DataFrame, feature_names: Iterable[str]) -> pd.DataFrame:
    names = [*list(feature_names), "target_return", "execution_timestamp"]
    missing = [name for name in names if name not in features]
    if missing:
        raise ValidationError(f"missing feature columns: {', '.join(missing)}")
    data = features.dropna(subset=names).copy()
    if data.empty:
        raise ValidationError("feature construction produced no usable rows")
    return data
