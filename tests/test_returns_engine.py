from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from quant_scientist.domain import ValidationError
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


def test_return_features_reject_duplicate_symbol_dates() -> None:
    frame = _return_panel()
    duplicated = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValidationError, match="duplicate"):
        build_return_features(duplicated)


def test_return_engine_runs_realistic_panel_contract(research_spec, tmp_path) -> None:
    spec = replace(
        research_spec,
        research_universe=("small_low", "small_2", "small_3"),
        train_start="2010-01-01",
        validation_start="2010-06-01",
        test_start="2010-08-01",
        test_end="2010-11-01",
        predictors=("momentum_5", "momentum_20"),
        target_variable="next_daily_portfolio_return",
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
        result = run_return_experiment(
            frame,
            spec,
            manifest=manifest,
            registry=registry,
            artifact_dir=tmp_path / "artifacts",
        )
        rerun = run_return_experiment(frame, spec, manifest=manifest, registry=registry)
    assert result["experiment_id"] == rerun["experiment_id"]
    assert len(result["candidate_results"]) == 3
    assert result["multiple_testing"]["family_size"] == 3
    assert result["split_counts"]["test"] > 0
    assert (tmp_path / "artifacts/held-out-equity-curves.svg").exists()
    assert (tmp_path / "artifacts/held-out-sharpe-by-hypothesis.svg").exists()
    assert "Cost, risk, and robustness" in render_return_report(result)


def test_return_spec_predictors_are_authoritative(research_spec, tmp_path) -> None:
    spec = replace(
        research_spec,
        research_universe=("small_low", "small_2", "small_3"),
        train_start="2010-01-01",
        validation_start="2010-06-01",
        test_start="2010-08-01",
        test_end="2010-11-01",
        predictors=("momentum_5",),
        candidate_signals=("momentum_20",),
        target_variable="next_daily_portfolio_return",
    )
    manifest = {
        "source": "test",
        "source_url": "https://example.invalid/data.zip",
        "selected_data_sha256": "test-sha",
        "weighting": "value",
    }
    with ExperimentRegistry(tmp_path / "invalid-spec.sqlite3") as registry:
        with pytest.raises(ValidationError, match="candidate features"):
            run_return_experiment(_return_panel(), spec, manifest=manifest, registry=registry)
