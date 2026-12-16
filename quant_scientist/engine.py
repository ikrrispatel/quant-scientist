"""Orchestrate a bounded, reproducible research experiment."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from .backtest import run_backtest
from .data import fingerprint, manifest_for, normalize_market_frame
from .domain import ResearchSpec, ValidationError
from .features import build_point_in_time_features, candidate_signal, usable_rows
from .models import historical_mean_predict, ridge_predict
from .registry import ExperimentRegistry
from .robustness import cost_sensitivity, volatility_regime_sensitivity
from .statistics import (
    benjamini_hochberg,
    hac_mean_test,
    moving_block_bootstrap_mean,
    pearson_ic,
    spearman_ic,
)

CODE_VERSION = "0.2.0"


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (np.integer, np.floating)):
        return value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return value


def _code_fingerprint() -> str:
    digest = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _run_id(
    spec: ResearchSpec,
    dataset_hash: str,
    *,
    source: str,
    source_url: str,
    license_note: str,
    adjusted_prices: bool,
) -> str:
    material = json.dumps(
        {
            "code_fingerprint": _code_fingerprint(),
            "code_version": CODE_VERSION,
            "spec_hash": spec.config_hash(),
            "dataset_hash": dataset_hash,
            "source": source,
            "source_url": source_url,
            "license_note": license_note,
            "adjusted_prices": adjusted_prices,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return hashlib.sha256(material).hexdigest()[:20]


def _split(data: pd.DataFrame, spec: ResearchSpec) -> dict[str, pd.DataFrame]:
    dates = data["timestamp"].dt.date.astype(str)
    execution_dates = data["execution_timestamp"].dt.date.astype(str)
    return {
        "train": data[
            (dates >= spec.train_start) & (execution_dates < spec.validation_start)
        ].copy(),
        "validation": data[
            (dates >= spec.validation_start)
            & (dates < spec.test_start)
            & (execution_dates >= spec.validation_start)
            & (execution_dates < spec.test_start)
        ].copy(),
        "test": data[
            (dates >= spec.test_start)
            & (dates <= spec.test_end)
            & (execution_dates >= spec.test_start)
            & (execution_dates <= spec.test_end)
        ].copy(),
    }


def _metrics_for_signal(
    data: pd.DataFrame, signal: pd.Series, spec: ResearchSpec
) -> dict[str, Any]:
    scored = data[["timestamp", "symbol", "target_return"]].copy()
    scored["signal"] = signal
    clean = scored.dropna(subset=["signal", "target_return"])
    if clean.empty:
        raise ValidationError("candidate has no finite signal/target pairs")
    pearson, pearson_p, n = pearson_ic(clean["signal"], clean["target_return"])
    spearman, spearman_p, _ = spearman_ic(clean["signal"], clean["target_return"])
    backtest = run_backtest(
        clean,
        transaction_cost_bps=spec.transaction_cost_bps,
        spread_bps=spec.spread_bps,
        slippage_bps=spec.slippage_bps,
    )
    bootstrap = moving_block_bootstrap_mean(backtest.returns["net_return"], seed=spec.seed)
    hac = hac_mean_test(backtest.returns["net_return"])
    daily_ic: list[float] = []
    for _, group in clean.groupby("timestamp", sort=True):
        if len(group) < 3:
            continue
        correlation, _, _ = pearson_ic(group["signal"], group["target_return"])
        if np.isfinite(correlation):
            daily_ic.append(correlation)
    if len(daily_ic) >= 3:
        dependence_aware = hac_mean_test(daily_ic)
        inference_unit = "date-level cross-sectional Pearson IC"
    else:
        dependence_aware = hac
        inference_unit = "daily portfolio net return fallback"
    return {
        "n": n,
        "pearson_ic": pearson,
        "pearson_p_value": pearson_p,
        "spearman_ic": spearman,
        "spearman_p_value": spearman_p,
        "dependence_aware_p_value": dependence_aware["p_value"],
        "dependence_aware_inference": inference_unit,
        "daily_ic_observations": len(daily_ic),
        "bootstrap_net_return": bootstrap,
        "hac_net_return": hac,
        "backtest": backtest.metrics,
    }


def _model_result(
    splits: dict[str, pd.DataFrame], feature_names: list[str], spec: ResearchSpec
) -> dict[str, Any]:
    train = splits["train"].dropna(subset=[*feature_names, "target_return"])
    validation = splits["validation"].dropna(subset=[*feature_names, "target_return"])
    test = splits["test"].dropna(subset=[*feature_names, "target_return"])
    if train.empty or validation.empty or test.empty:
        raise ValidationError(
            "ridge model requires non-empty train, validation, and test partitions"
        )
    validation_prediction = ridge_predict(
        train[feature_names], train["target_return"], validation[feature_names]
    )
    test_prediction = ridge_predict(
        train[feature_names], train["target_return"], test[feature_names]
    )
    validation_scored = validation[["timestamp", "symbol", "target_return"]].copy()
    validation_scored["signal"] = validation_prediction
    test_scored = test[["timestamp", "symbol", "target_return"]].copy()
    test_scored["signal"] = test_prediction
    historical_mean_scored = test[["timestamp", "symbol", "target_return"]].copy()
    historical_mean_scored["signal"] = historical_mean_predict(train["target_return"], len(test))
    return {
        "model": "ridge",
        "fit_rows": len(train),
        "historical_mean_baseline": {
            "test": _metrics_for_signal(
                historical_mean_scored, historical_mean_scored["signal"], spec
            )
        },
        "validation": _metrics_for_signal(validation_scored, validation_scored["signal"], spec),
        "test": _metrics_for_signal(test_scored, test_scored["signal"], spec),
        "preprocessing": "standardization means/scales fit on train only",
    }


def run_experiment(
    frame: pd.DataFrame,
    spec: ResearchSpec,
    *,
    registry: ExperimentRegistry,
    source: str = "local",
    source_url: str = "",
    license_note: str = "Source terms must be reviewed before redistribution.",
) -> dict[str, Any]:
    """Run candidate signals and a ridge baseline with an untouched test period."""

    data = normalize_market_frame(
        frame, adjusted_prices=bool(frame.attrs.get("adjusted_prices", False))
    )
    inherited_manifest = dict(data.attrs.get("manifest", {}))
    if source == "local" and inherited_manifest:
        source = str(inherited_manifest["source"])
        source_url = str(inherited_manifest["source_url"])
        license_note = str(inherited_manifest["license_note"])
    adjusted_prices = bool(data.attrs.get("adjusted_prices", False))
    if inherited_manifest and inherited_manifest.get("sha256") != fingerprint(data):
        raise ValidationError("dataset manifest checksum does not match the loaded dataset")
    available_symbols = set(data["symbol"].unique())
    requested_symbols = set(spec.research_universe)
    missing_symbols = sorted(requested_symbols - available_symbols)
    if missing_symbols:
        raise ValidationError(
            f"research universe symbols absent from dataset: {', '.join(missing_symbols)}"
        )
    data = data[data["symbol"].isin(requested_symbols)].copy()
    data.attrs["adjusted_prices"] = adjusted_prices
    if inherited_manifest:
        data.attrs["manifest"] = inherited_manifest
    dataset_hash = fingerprint(data)
    run_id = _run_id(
        spec,
        dataset_hash,
        source=source,
        source_url=source_url,
        license_note=license_note,
        adjusted_prices=adjusted_prices,
    )
    existing = registry.start_run(run_id, spec.config_hash(), spec.to_dict(), dataset_hash)
    if existing and existing["status"] == "completed" and existing["result_json"]:
        return cast(dict[str, Any], json.loads(existing["result_json"]))
    if existing and existing["status"] == "running":
        raise ValidationError(f"experiment {run_id} is already running")
    try:
        features = build_point_in_time_features(data, horizon=spec.prediction_horizon)
        usable = usable_rows(features, spec.predictors)
        splits = _split(usable, spec)
        if any(splits[name].empty for name in ("train", "validation", "test")):
            raise ValidationError("chronological partitions must all contain usable rows")
        manifest = manifest_for(
            data,
            source=source,
            source_url=source_url,
            license_note=license_note,
            adjusted_prices=bool(data.attrs.get("adjusted_prices", False)),
        )
        candidates: list[dict[str, Any]] = []
        for candidate in spec.candidate_signals:
            try:
                candidate_data = usable.copy()
                candidate_data["signal"] = candidate_signal(
                    candidate_data, candidate, seed=spec.seed
                )
                partition_results: dict[str, Any] = {}
                for name, partition in splits.items():
                    partition_signal = candidate_data.loc[partition.index, "signal"]
                    partition_results[name] = _metrics_for_signal(partition, partition_signal, spec)
                attempt = {"candidate": candidate, **partition_results}
                candidates.append(attempt)
                registry.record_attempt(run_id, candidate, status="completed", result=attempt)
            except Exception as exc:
                registry.record_attempt(run_id, candidate, status="failed", error=str(exc))
                candidates.append({"candidate": candidate, "status": "failed", "error": str(exc)})
        completed = [item for item in candidates if item.get("status") != "failed"]
        if not completed:
            raise ValidationError("all candidate experiments failed")
        validation_scores = [item["validation"]["backtest"]["sharpe"] for item in completed]
        selected = completed[int(np.nanargmax(np.asarray(validation_scores, dtype=float)))][
            "candidate"
        ]
        p_values = [float(item["test"]["dependence_aware_p_value"]) for item in completed]
        finite_p = [value if np.isfinite(value) else 1.0 for value in p_values]
        fdr = benjamini_hochberg(finite_p, q=spec.significance_level)
        for item, adjusted, rejected in zip(
            completed, fdr["adjusted_p_values"], fdr["rejected"], strict=True
        ):
            item["test"]["fdr_adjusted_p_value"] = adjusted
            item["test"]["fdr_rejected"] = rejected
        result: dict[str, Any] = {
            "experiment_id": run_id,
            "code_version": CODE_VERSION,
            "created_at": datetime.now(UTC).isoformat(),
            "spec": spec.to_dict(),
            "spec_hash": spec.config_hash(),
            "dataset": manifest.to_dict(),
            "split_counts": {name: len(partition) for name, partition in splits.items()},
            "selected_candidate": selected,
            "candidate_results": candidates,
            "multiple_testing": {
                "method": "Benjamini-Hochberg",
                "q": spec.significance_level,
                "family_size": len(completed),
                "p_value_source": "dependence-aware candidate inference",
            },
            "code_fingerprint": _code_fingerprint(),
            "ridge": _model_result(splits, list(spec.predictors), spec),
            "negative_controls": [
                item["candidate"] for item in completed if "control" in item["candidate"]
            ],
            "limitations": [
                "Daily bars are a survivorship-biased user-selected universe unless the caller supplies a point-in-time universe.",
                "Provider corporate-action and delisting treatment is inherited from the source and must be inspected.",
                "The test period is untouched for model selection, but exploratory family statistics are still subject to researcher's protocol.",
                "Results are historical simulations, not investment advice or a promise of future returns.",
            ],
        }
        selected_columns = [
            "timestamp",
            "symbol",
            "target_return",
            *dict.fromkeys(["realized_vol_20", *spec.predictors]),
        ]
        selected_frame = usable.loc[splits["test"].index, selected_columns].copy()
        selected_signals = candidate_signal(usable, selected, seed=spec.seed)
        selected_frame["signal"] = selected_signals.loc[selected_frame.index]
        result["robustness"] = {
            "selected_candidate": selected,
            "cost_sensitivity": cost_sensitivity(selected_frame, spec),
            "volatility_regimes": volatility_regime_sensitivity(selected_frame, spec),
        }
        safe_result = _json_safe(result)
        registry.complete_run(run_id, safe_result)
        return cast(dict[str, Any], safe_result)
    except Exception as exc:
        registry.fail_run(run_id, str(exc))
        raise
