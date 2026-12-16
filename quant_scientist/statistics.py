"""Time-series-aware statistical summaries and multiple-testing controls."""

from __future__ import annotations

import math
from collections.abc import Iterable

import numpy as np
from scipy import stats


def _pairs(x: Iterable[float], y: Iterable[float]) -> tuple[np.ndarray, np.ndarray]:
    left = np.asarray(list(x), dtype=float)
    right = np.asarray(list(y), dtype=float)
    if left.shape != right.shape:
        raise ValueError("paired samples must have equal length")
    mask = np.isfinite(left) & np.isfinite(right)
    return left[mask], right[mask]


def pearson_ic(x: Iterable[float], y: Iterable[float]) -> tuple[float, float, int]:
    left, right = _pairs(x, y)
    if len(left) < 3 or np.isclose(np.std(left), 0.0) or np.isclose(np.std(right), 0.0):
        return float("nan"), float("nan"), len(left)
    result = stats.pearsonr(left, right)
    return float(result.statistic), float(result.pvalue), len(left)


def spearman_ic(x: Iterable[float], y: Iterable[float]) -> tuple[float, float, int]:
    left, right = _pairs(x, y)
    if len(left) < 3 or np.isclose(np.std(left), 0.0) or np.isclose(np.std(right), 0.0):
        return float("nan"), float("nan"), len(left)
    result = stats.spearmanr(left, right)
    return float(result.statistic), float(result.pvalue), len(left)


def moving_block_bootstrap_mean(
    values: Iterable[float],
    *,
    block_size: int = 10,
    n_bootstrap: int = 1_000,
    seed: int = 7,
) -> dict[str, float | int]:
    """Estimate a mean interval while preserving local serial dependence."""

    sample = np.asarray(list(values), dtype=float)
    sample = sample[np.isfinite(sample)]
    if len(sample) < 3:
        return {
            "mean": float("nan"),
            "lower": float("nan"),
            "upper": float("nan"),
            "n": len(sample),
        }
    if block_size < 1 or n_bootstrap < 100:
        raise ValueError("block_size must be positive and n_bootstrap must be at least 100")
    block_size = min(block_size, len(sample))
    starts = np.arange(len(sample))
    rng = np.random.default_rng(seed)
    means = np.empty(n_bootstrap, dtype=float)
    for index in range(n_bootstrap):
        selected: list[float] = []
        while len(selected) < len(sample):
            start = int(rng.choice(starts))
            selected.extend(sample[(start + np.arange(block_size)) % len(sample)].tolist())
        means[index] = float(np.mean(selected[: len(sample)]))
    return {
        "mean": float(np.mean(sample)),
        "lower": float(np.quantile(means, 0.025)),
        "upper": float(np.quantile(means, 0.975)),
        "n": len(sample),
    }


def hac_mean_test(values: Iterable[float], *, max_lag: int | None = None) -> dict[str, float | int]:
    """Newey-West-style test of a time-series mean against zero."""

    sample = np.asarray(list(values), dtype=float)
    sample = sample[np.isfinite(sample)]
    n = len(sample)
    if n < 3:
        return {"mean": float("nan"), "t_stat": float("nan"), "p_value": float("nan"), "n": n}
    lag = min(max_lag if max_lag is not None else int(n**0.25), n - 1)
    centered = sample - sample.mean()
    gamma0 = float(np.dot(centered, centered) / n)
    variance = gamma0
    for j in range(1, lag + 1):
        covariance = float(np.dot(centered[j:], centered[:-j]) / n)
        variance += 2.0 * (1.0 - j / (lag + 1.0)) * covariance
    variance_of_mean = max(variance / n, np.finfo(float).eps)
    t_stat = float(sample.mean() / math.sqrt(variance_of_mean))
    p_value = float(2.0 * stats.norm.sf(abs(t_stat)))
    return {"mean": float(sample.mean()), "t_stat": t_stat, "p_value": p_value, "n": n}


def benjamini_hochberg(
    p_values: Iterable[float], *, q: float = 0.05
) -> dict[str, list[float] | list[bool]]:
    """Return FDR-adjusted p-values and rejections in original order."""

    values = np.asarray(list(p_values), dtype=float)
    if not np.isfinite(values).all() or (values < 0).any() or (values > 1).any():
        raise ValueError("p_values must be finite and within [0, 1]")
    if not 0 < q < 1:
        raise ValueError("q must be between 0 and 1")
    order = np.argsort(values, kind="stable")
    ranked = values[order]
    adjusted_ranked = np.minimum.accumulate(
        (ranked * len(values) / np.arange(1, len(values) + 1))[::-1]
    )[::-1]
    adjusted = np.empty_like(adjusted_ranked)
    adjusted[order] = np.minimum(adjusted_ranked, 1.0)
    rejected = adjusted <= q
    return {"adjusted_p_values": adjusted.tolist(), "rejected": rejected.tolist()}


def risk_metrics(
    returns: Iterable[float], *, periods_per_year: int = 252
) -> dict[str, float | int]:
    sample = np.asarray(list(returns), dtype=float)
    sample = sample[np.isfinite(sample)]
    if len(sample) == 0:
        return {
            "n": 0,
            "annualized_return": float("nan"),
            "annualized_volatility": float("nan"),
            "sharpe": float("nan"),
            "sortino": float("nan"),
            "max_drawdown": float("nan"),
        }
    equity = np.cumprod(1.0 + sample)
    years = len(sample) / periods_per_year
    annualized_return = float(equity[-1] ** (1.0 / years) - 1.0) if equity[-1] > 0 else -1.0
    volatility = (
        float(np.std(sample, ddof=1) * np.sqrt(periods_per_year))
        if len(sample) > 1
        else float("nan")
    )
    sharpe = (
        float(np.mean(sample) / np.std(sample, ddof=1) * np.sqrt(periods_per_year))
        if len(sample) > 1 and np.std(sample, ddof=1) > 0
        else float("nan")
    )
    downside = sample[sample < 0]
    downside_dev = (
        float(np.sqrt(np.mean(downside**2)) * np.sqrt(periods_per_year))
        if len(downside)
        else float("nan")
    )
    sortino = (
        float(np.mean(sample) * periods_per_year / downside_dev)
        if downside_dev > 0
        else float("nan")
    )
    drawdown = equity / np.maximum.accumulate(equity) - 1.0
    return {
        "n": len(sample),
        "annualized_return": annualized_return,
        "annualized_volatility": volatility,
        "sharpe": sharpe,
        "sortino": sortino,
        "max_drawdown": float(np.min(drawdown)),
    }
