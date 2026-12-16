from __future__ import annotations

import pytest

from quant_scientist.domain import ResearchSpec, ValidationError, load_spec


def test_spec_hash_is_deterministic(research_spec: ResearchSpec) -> None:
    assert research_spec.config_hash() == research_spec.config_hash()
    assert research_spec.to_dict()["candidate_signals"] == [
        "momentum_5",
        "mean_reversion_5",
        "trend_combo",
        "random_control",
    ]


def test_spec_rejects_non_chronological_periods(research_spec: ResearchSpec) -> None:
    payload = research_spec.to_dict()
    payload["test_start"] = "2018-01-02"
    with pytest.raises(ValidationError, match="chronological"):
        ResearchSpec.from_dict(payload)


def test_spec_loader_does_not_evaluate_code(tmp_path) -> None:
    path = tmp_path / "spec.json"
    path.write_text("__import__('os').system('touch /tmp/should-not-exist')", encoding="utf-8")
    with pytest.raises(ValidationError, match="invalid JSON"):
        load_spec(path)


def test_spec_rejects_unbounded_candidate_budget(research_spec: ResearchSpec) -> None:
    payload = research_spec.to_dict()
    payload["max_candidates"] = 257
    with pytest.raises(ValidationError, match="max_candidates"):
        ResearchSpec.from_dict(payload)


def test_spec_rejects_unknown_and_wrongly_typed_fields(research_spec: ResearchSpec) -> None:
    payload = research_spec.to_dict()
    payload["unexpected"] = "not part of the contract"
    with pytest.raises(ValidationError, match="unsupported"):
        ResearchSpec.from_dict(payload)
    payload = research_spec.to_dict()
    payload["prediction_horizon"] = "1"
    with pytest.raises(ValidationError, match="integer"):
        ResearchSpec.from_dict(payload)
