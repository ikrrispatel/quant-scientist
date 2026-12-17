from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from quant_scientist.registry import ExperimentRegistry
from quant_scientist.returns_engine import build_return_features, run_return_experiment
from quant_scientist.returns_report import render_return_report


def _return_panel() -> pd.DataFrame:
    rng = np.random.default_rng(12)
    dates = pd.bdate_range("2010-01-01", periods=220, tz="UTC")
    symbols = ("small_low", "small_2", "small_3")
    records = []
    for index, symbol in enumerate(symbols):
        returns = rng.normal(0.0002 * (index + 1), 0.01, len(dates))
        records.extend(
            {
                "timestamp": timestamp,
                "symbol": symbol,
                "asset_return": float(value),
            }
            for timestamp, value in zip(dates, returns, strict=True)
        )
    return pd.DataFrame.from_records(records)


def test_return_features_use_next_observation_as_target() -> None:
    features = build_return_features(_return_panel())
    usable = features.dropna(subset=["momentum_20", "target_return"])
    assert (usable["target_timestamp"] > usable["timestamp"]).all()
    assert np.isfinite(usable["target_return"]).all()


def test_return_engine_runs_realistic_panel_contract(research_spec, tmp_path) -> None:
    spec = replace(
        research_spec,
        research_universe=("small_low", "small_2", "small_3"),
        train_start="2010-01-01",
        validation_start="2010-06-01",
        test_start="2010-08-01",
        test_end="2010-11-01",
        candidate_signals=("momentum_5", "momentum_20", "random_control"),
    )
    frame = _return_panel()
    manifest = {
        "source": "test provider",
        "source_url": "https://example.invalid/data.zip",
        "local_file_sha256": "local-sha",
        "weighting": "value",
        "selected_data_sha256": "test-sha",
        "retrieved_at": "2010-01-01T00:00:00+00:00",
        "units": "decimal",
        "asset_count": 3,
        "observation_count": len(frame),
        "total_observation_slots": len(frame),
        "missing_observation_count": 0,
        "min_observations_per_asset": 220,
        "max_observations_per_asset": 220,
        "start": "2010-01-01",
        "end": "2010-11-05",
        "license_note": "test-only",
    }
    with ExperimentRegistry(tmp_path / "returns.sqlite3") as registry:
        result = run_return_experiment(frame, spec, manifest=manifest, registry=registry)
        rerun = run_return_experiment(frame, spec, manifest=manifest, registry=registry)
    assert result["experiment_id"] == rerun["experiment_id"]
    assert len(result["candidate_results"]) == 3
    assert result["multiple_testing"]["family_size"] == 3
    assert result["split_counts"]["test"] > 0
    assert "Cost, risk, and robustness" in render_return_report(result)
