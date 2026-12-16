from __future__ import annotations

import numpy as np
import pytest

from quant_scientist.statistics import (
    benjamini_hochberg,
    hac_mean_test,
    moving_block_bootstrap_mean,
    pearson_ic,
    risk_metrics,
)


def test_ic_detects_monotone_relationship() -> None:
    correlation, p_value, n = pearson_ic(range(10), range(10))
    assert correlation == pytest.approx(1.0)
    assert p_value < 1e-6
    assert n == 10


def test_fdr_preserves_order() -> None:
    result = benjamini_hochberg([0.001, 0.2, 0.01], q=0.05)
    assert result["rejected"] == [True, False, True]
    assert result["adjusted_p_values"][0] < result["adjusted_p_values"][1]


def test_block_bootstrap_and_hac_are_deterministic() -> None:
    values = np.sin(np.arange(100) / 5.0) * 0.01 + 0.001
    first = moving_block_bootstrap_mean(values, seed=19, n_bootstrap=200)
    second = moving_block_bootstrap_mean(values, seed=19, n_bootstrap=200)
    assert first == second
    assert hac_mean_test(values)["n"] == 100


def test_risk_metrics_include_cost_relevant_fields() -> None:
    result = risk_metrics([0.01, -0.005, 0.002])
    assert result["n"] == 3
    assert result["max_drawdown"] < 0
