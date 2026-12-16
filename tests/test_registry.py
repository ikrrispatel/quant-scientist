from __future__ import annotations

from quant_scientist.registry import ExperimentRegistry


def test_registry_records_completed_and_failed_attempts(tmp_path) -> None:
    with ExperimentRegistry(tmp_path / "runs.sqlite3") as registry:
        assert registry.start_run("run-1", "hash", {"a": 1}, "data") is None
        registry.record_attempt("run-1", "candidate-a", status="completed", result={"sharpe": 1.0})
        registry.record_attempt("run-1", "candidate-b", status="failed", error="bad input")
        registry.complete_run("run-1", {"ok": True})
        row = registry.get_run("run-1")
        assert row is not None
        assert row["status"] == "completed"
        assert len(registry.list_runs()) == 1


def test_registry_keeps_append_only_attempt_history_on_retry(tmp_path) -> None:
    with ExperimentRegistry(tmp_path / "runs.sqlite3") as registry:
        registry.start_run("run-1", "hash", {"a": 1}, "data")
        registry.record_attempt("run-1", "candidate-a", status="failed", error="first")
        registry.fail_run("run-1", "first failure")
        registry.start_run("run-1", "hash", {"a": 1}, "data")
        registry.record_attempt("run-1", "candidate-a", status="completed", result={"ok": True})
        attempts = registry.list_attempts("run-1")
        assert len(attempts) == 2
        assert [item["status"] for item in attempts] == ["failed", "completed"]
