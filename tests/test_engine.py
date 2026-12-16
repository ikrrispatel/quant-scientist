from __future__ import annotations

import json

from quant_scientist.engine import run_experiment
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
        assert len(registry.list_runs()) == 1
    report = render_report(result)
    assert "Negative findings and limitations" in report
    assert "held-out" in report.lower()
    json.dumps(result)
