"""Durable, local experiment registry."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _now() -> str:
    return datetime.now(UTC).isoformat()


class ExperimentRegistry:
    """SQLite-backed run and candidate-attempt ledger."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS experiments (
                run_id TEXT PRIMARY KEY,
                config_hash TEXT NOT NULL,
                config_json TEXT NOT NULL,
                dataset_hash TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('running', 'completed', 'failed')),
                started_at TEXT NOT NULL,
                completed_at TEXT,
                result_json TEXT,
                error TEXT
            );
            CREATE TABLE IF NOT EXISTS attempts (
                attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL REFERENCES experiments(run_id),
                candidate TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('completed', 'failed')),
                result_json TEXT,
                error TEXT,
                recorded_at TEXT NOT NULL
            );
            """
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> ExperimentRegistry:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def start_run(
        self, run_id: str, config_hash: str, config: dict[str, Any], dataset_hash: str
    ) -> dict[str, Any] | None:
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            existing = self.connection.execute(
                "SELECT * FROM experiments WHERE run_id = ?", (run_id,)
            ).fetchone()
            if existing is not None:
                row = dict(existing)
                if row["status"] == "failed":
                    self.connection.execute(
                        "UPDATE experiments SET status = 'running', started_at = ?, completed_at = NULL, result_json = NULL, error = NULL WHERE run_id = ?",
                        (_now(), run_id),
                    )
                self.connection.commit()
                return row
            self.connection.execute(
                "INSERT INTO experiments(run_id, config_hash, config_json, dataset_hash, status, started_at) VALUES (?, ?, ?, ?, 'running', ?)",
                (run_id, config_hash, json.dumps(config, sort_keys=True), dataset_hash, _now()),
            )
            self.connection.commit()
            return None
        except Exception:
            self.connection.rollback()
            raise

    def record_attempt(
        self,
        run_id: str,
        candidate: str,
        *,
        status: str,
        result: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        self.connection.execute(
            "INSERT INTO attempts(run_id, candidate, status, result_json, error, recorded_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                run_id,
                candidate,
                status,
                json.dumps(result, sort_keys=True) if result is not None else None,
                error,
                _now(),
            ),
        )
        self.connection.commit()

    def list_attempts(self, run_id: str) -> list[dict[str, Any]]:
        return [
            dict(row)
            for row in self.connection.execute(
                "SELECT * FROM attempts WHERE run_id = ? ORDER BY attempt_id", (run_id,)
            )
        ]

    def complete_run(self, run_id: str, result: dict[str, Any]) -> None:
        self.connection.execute(
            "UPDATE experiments SET status = 'completed', completed_at = ?, result_json = ?, error = NULL WHERE run_id = ?",
            (_now(), json.dumps(result, sort_keys=True), run_id),
        )
        self.connection.commit()

    def fail_run(self, run_id: str, error: str) -> None:
        self.connection.execute(
            "UPDATE experiments SET status = 'failed', completed_at = ?, error = ? WHERE run_id = ?",
            (_now(), error[:4_000], run_id),
        )
        self.connection.commit()

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        row = self.connection.execute(
            "SELECT * FROM experiments WHERE run_id = ?", (run_id,)
        ).fetchone()
        return dict(row) if row is not None else None

    def list_runs(self) -> list[dict[str, Any]]:
        return [
            dict(row)
            for row in self.connection.execute("SELECT * FROM experiments ORDER BY started_at")
        ]
