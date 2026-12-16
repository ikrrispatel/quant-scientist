"""Typed research contracts and validation rules.

The domain layer intentionally uses JSON-compatible dataclasses instead of a
model provider or executable configuration. This keeps experiment definitions
reviewable, hashable, and safe to load in CI.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any


class ValidationError(ValueError):
    """Raised when a research contract would make an experiment invalid."""


DEFAULT_CANDIDATES = (
    "momentum_5",
    "mean_reversion_5",
    "trend_combo",
    "random_control",
)


def _date(value: str, field_name: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be an ISO date: {value!r}") from exc


def _tuple_strings(values: Any, field_name: str, *, required: bool = True) -> tuple[str, ...]:
    if not isinstance(values, (list, tuple)):
        raise ValidationError(f"{field_name} must be a list of strings")
    result = tuple(str(value).strip() for value in values)
    if required and (not result or any(not value for value in result)):
        raise ValidationError(f"{field_name} must contain non-empty strings")
    return result


@dataclass(frozen=True, slots=True)
class ResearchSpec:
    """Machine-readable research hypothesis and evaluation contract."""

    research_question: str
    rationale: str
    predictors: tuple[str, ...]
    target_variable: str
    prediction_horizon: int
    expected_relationship: str
    research_universe: tuple[str, ...]
    train_start: str
    validation_start: str
    test_start: str
    test_end: str
    null_hypothesis: str
    evaluation_metrics: tuple[str, ...]
    significance_level: float
    transaction_cost_bps: float
    spread_bps: float
    slippage_bps: float
    known_confounders: tuple[str, ...]
    rejection_criteria: tuple[str, ...]
    candidate_signals: tuple[str, ...] = field(default_factory=lambda: DEFAULT_CANDIDATES)
    seed: int = 7
    max_candidates: int = 32

    def __post_init__(self) -> None:
        required_text = {
            "research_question": self.research_question,
            "rationale": self.rationale,
            "target_variable": self.target_variable,
            "expected_relationship": self.expected_relationship,
            "null_hypothesis": self.null_hypothesis,
        }
        for field_name, value in required_text.items():
            if not isinstance(value, str) or not value.strip():
                raise ValidationError(f"{field_name} must be a non-empty string")
        if not isinstance(self.prediction_horizon, int) or isinstance(
            self.prediction_horizon, bool
        ):
            raise ValidationError("prediction_horizon must be an integer")
        if self.prediction_horizon < 1:
            raise ValidationError("prediction_horizon must be positive")
        dates = [
            _date(self.train_start, "train_start"),
            _date(self.validation_start, "validation_start"),
            _date(self.test_start, "test_start"),
            _date(self.test_end, "test_end"),
        ]
        if dates != sorted(dates) or len(set(dates)) != len(dates):
            raise ValidationError("research periods must be strictly chronological")
        if not isinstance(self.significance_level, (int, float)) or isinstance(
            self.significance_level, bool
        ):
            raise ValidationError("significance_level must be numeric")
        if not 0 < self.significance_level < 1:
            raise ValidationError("significance_level must be between 0 and 1")
        for field_name in ("transaction_cost_bps", "spread_bps", "slippage_bps"):
            value = getattr(self, field_name)
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValidationError(f"{field_name} must be numeric")
            if not math.isfinite(value) or value < 0:
                raise ValidationError(f"{field_name} must be a finite non-negative number")
        if not isinstance(self.max_candidates, int) or isinstance(self.max_candidates, bool):
            raise ValidationError("max_candidates must be an integer")
        if self.max_candidates < 1 or self.max_candidates > 256:
            raise ValidationError("max_candidates must be between 1 and 256")
        if len(self.candidate_signals) > self.max_candidates:
            raise ValidationError("candidate_signals exceed max_candidates")
        if self.seed < 0:
            raise ValidationError("seed must be non-negative")
        if not self.research_universe:
            raise ValidationError("research_universe cannot be empty")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> ResearchSpec:
        """Build and validate a spec from a JSON object."""

        if not isinstance(payload, dict):
            raise ValidationError("research specification must be a JSON object")
        required = {
            "research_question",
            "rationale",
            "predictors",
            "target_variable",
            "prediction_horizon",
            "expected_relationship",
            "research_universe",
            "train_start",
            "validation_start",
            "test_start",
            "test_end",
            "null_hypothesis",
            "evaluation_metrics",
            "significance_level",
            "transaction_cost_bps",
            "spread_bps",
            "slippage_bps",
            "known_confounders",
            "rejection_criteria",
        }
        allowed = required | {"candidate_signals", "seed", "max_candidates"}
        unknown = sorted(set(payload) - allowed)
        if unknown:
            raise ValidationError(f"unsupported fields: {', '.join(unknown)}")
        missing = sorted(required - payload.keys())
        if missing:
            raise ValidationError(f"missing required fields: {', '.join(missing)}")
        values = dict(payload)
        for key in (
            "predictors",
            "research_universe",
            "evaluation_metrics",
            "known_confounders",
            "rejection_criteria",
        ):
            values[key] = _tuple_strings(values[key], key)
        values["candidate_signals"] = _tuple_strings(
            values.get("candidate_signals", DEFAULT_CANDIDATES), "candidate_signals"
        )
        return cls(**values)

    def to_dict(self) -> dict[str, Any]:
        values = asdict(self)
        for key, value in values.items():
            if isinstance(value, tuple):
                values[key] = list(value)
        return values

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))

    def config_hash(self) -> str:
        return hashlib.sha256(self.canonical_json().encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class DatasetManifest:
    """Provenance and integrity metadata for a normalized dataset."""

    source: str
    source_url: str
    retrieved_at: str
    symbols: tuple[str, ...]
    row_count: int
    start: str
    end: str
    sha256: str
    adjusted_prices: bool
    license_note: str
    schema_version: str = "1"

    def to_dict(self) -> dict[str, Any]:
        values = asdict(self)
        if isinstance(values.get("symbols"), tuple):
            values["symbols"] = list(values["symbols"])
        return values


def load_spec(path: str | Path) -> ResearchSpec:
    """Load a bounded JSON spec without evaluating code or YAML tags."""

    spec_path = Path(path)
    if spec_path.stat().st_size > 1_000_000:
        raise ValidationError("research specification exceeds the 1 MiB safety limit")
    try:
        with spec_path.open(encoding="utf-8") as handle:
            payload = json.load(handle)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"invalid JSON research specification: {exc}") from exc
    return ResearchSpec.from_dict(payload)
