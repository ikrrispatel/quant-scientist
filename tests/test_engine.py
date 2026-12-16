from __future__ import annotations

import json
from dataclasses import replace

from quant_scientist.engine import _split, run_experiment
from quant_scientist.features import build_point_in_time_features, usable_rows
from quant_scientist.registry import ExperimentRegistry
from quant_scientist.report import render_report


def test_engine_runs_candidates_and_persists_result(market_frame, research_spec, tmp_path) -> None:
    with ExperimentRegistry(tmp_path / "runs.sqlite3") as registry:
        result = run_experiment(market_frame, research_spec, registry=registry, source="fixture")
        rerun = run_experiment(market_frame, research_spec, registry=registry, source="fixture")
        assert result["experiment_id"] == rerun["experiment_id"]
        assert len(result["candidate_results"]) == 4
        assert result["split_counts"]["test"] > 0
        assert result["negative_controls"] == ["random_control"]
        assert (
            result["multiple_testing"]["p_value_source"] == "dependence-aware candidate inference"
        )
        assert result["candidate_results"][0]["test"]["daily_ic_observations"] > 0
        assert "robustness" in result
        assert len(registry.list_runs()) == 1
    report = render_report(result)
    assert "Negative findings and limitations" in report
    assert "held-out" in report.lower()
    json.dumps(result)


def test_split_purges_targets_at_period_boundaries(market_frame, research_spec) -> None:
    usable = usable_rows(build_point_in_time_features(market_frame), research_spec.predictors)
    splits = _split(usable, research_spec)
    for partition in splits.values():
        assert (
            partition["execution_timestamp"].dt.date.astype(str) >= research_spec.train_start
        ).all()
    assert (
        splits["train"]["execution_timestamp"].dt.date.astype(str).max()
        < research_spec.validation_start
    )
    assert (
        splits["validation"]["execution_timestamp"].dt.date.astype(str).max()
        < research_spec.test_start
    )
    assert splits["test"]["execution_timestamp"].dt.date.astype(str).max() <= research_spec.test_end
    assert splits["train"]["timestamp"].dt.date.astype(str).min() >= research_spec.train_start


def test_provenance_is_part_of_cached_run_identity(market_frame, research_spec, tmp_path) -> None:
    with ExperimentRegistry(tmp_path / "runs.sqlite3") as registry:
        first = run_experiment(
            market_frame,
            research_spec,
            registry=registry,
            source="provider-a",
            source_url="https://a.example/data",
            license_note="A terms",
        )
        second = run_experiment(
            market_frame,
            research_spec,
            registry=registry,
            source="provider-b",
            source_url="https://b.example/data",
            license_note="B terms",
        )
        assert first["experiment_id"] != second["experiment_id"]


def test_random_control_robustness_reuses_original_signal(
    research_spec, market_frame, tmp_path
) -> None:
    spec = replace(research_spec, candidate_signals=("random_control",))
    with ExperimentRegistry(tmp_path / "runs.sqlite3") as registry:
        result = run_experiment(market_frame, spec, registry=registry, source="fixture")
    candidate_test = result["candidate_results"][0]["test"]["backtest"]["net_return_total"]
    fixed_cost = result["robustness"]["cost_sensitivity"][1]["metrics"]["net_return_total"]
    assert candidate_test == fixed_cost
