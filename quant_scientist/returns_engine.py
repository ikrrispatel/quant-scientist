"""Research engine for daily portfolio-return panels with no fabricated prices."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from .backtest import run_backtest
from .domain import ResearchSpec, ValidationError
from .engine import _code_fingerprint, _json_safe
from .features import usable_rows
from .models import ridge_predict
from .registry import ExperimentRegistry
from .robustness import cost_sensitivity, volatility_regime_sensitivity
from .statistics import (
    benjamini_hochberg,
    hac_mean_test,
    moving_block_bootstrap_mean,
    pearson_ic,
    spearman_ic,
)

RETURN_FEATURES = (
    "momentum_5",
    "momentum_20",
    "momentum_60",
    "realized_vol_20",
    "volatility_scaled_momentum",
    "rank_momentum_60",
    "rank_low_volatility",
)
DEFAULT_RETURN_CANDIDATES = (
    "momentum_5",
    "momentum_20",
    "mean_reversion_5",
    "volatility_scaled_momentum",
    "cross_sectional_momentum_60",
    "low_volatility",
    "random_control",
)
CANDIDATE_FEATURE_REQUIREMENTS = {
    "momentum_5": {"momentum_5"},
    "momentum_20": {"momentum_20"},
    "mean_reversion_5": {"momentum_5"},
    "volatility_scaled_momentum": {"volatility_scaled_momentum"},
    "cross_sectional_momentum_60": {"rank_momentum_60"},
    "low_volatility": {"rank_low_volatility"},
    "random_control": set(),
}


def build_return_features(
    frame: pd.DataFrame,
    *,
    feature_names: Iterable[str] = RETURN_FEATURES,
    seed: int = 7,
) -> pd.DataFrame:
    """Build lagged return features and a next-session target."""

    required = {"timestamp", "symbol", "asset_return"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValidationError(f"return panel missing columns: {', '.join(missing)}")
    data = frame.loc[:, ["timestamp", "symbol", "asset_return"]].copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True).dt.normalize()
    data["symbol"] = data["symbol"].astype(str).str.strip().str.upper()
    data["asset_return"] = pd.to_numeric(data["asset_return"], errors="coerce")
    if data.isna().any().any() or not np.isfinite(data["asset_return"].to_numpy()).all():
        raise ValidationError("return panel contains invalid values")
    data = data.sort_values(["symbol", "timestamp"], kind="stable").reset_index(drop=True)
    if data.duplicated(["timestamp", "symbol"]).any():
        raise ValidationError("return panel contains duplicate symbol/date rows")
    requested = tuple(feature_names)
    unknown_features = sorted(set(requested) - set(RETURN_FEATURES))
    if unknown_features:
        raise ValidationError(f"unsupported return features: {', '.join(unknown_features)}")
    grouped = data.groupby("symbol", sort=False)["asset_return"]
    data["target_timestamp"] = data.groupby("symbol", sort=False)["timestamp"].shift(-1)
    data["execution_timestamp"] = data["target_timestamp"]
    data["target_return"] = grouped.shift(-1)
    if (data["target_timestamp"].notna() & (data["target_timestamp"] <= data["timestamp"])).any():
        raise ValidationError("return target timestamp must be strictly after signal timestamp")
    for window in (5, 20, 60):
        data[f"momentum_{window}"] = grouped.transform(
            lambda values, size=window: values.rolling(size, min_periods=size).sum()
        )
    data["realized_vol_20"] = grouped.transform(
        lambda values: values.rolling(20, min_periods=20).std(ddof=1)
    )
    data["volatility_scaled_momentum"] = data["momentum_20"].div(
        data["realized_vol_20"].replace(0.0, np.nan)
    )
    data["rank_momentum_60"] = (
        data.groupby("timestamp", sort=False)["momentum_60"].rank(pct=True) - 0.5
    )
    volatility_rank = data.groupby("timestamp", sort=False)["realized_vol_20"].rank(pct=True)
    data["rank_low_volatility"] = 0.5 - volatility_rank
    data["random_control"] = np.random.default_rng(seed).normal(size=len(data))
    return data


def candidate_signal(data: pd.DataFrame, candidate: str) -> pd.Series:
    signals: dict[str, pd.Series] = {
        "momentum_5": data["momentum_5"],
        "momentum_20": data["momentum_20"],
        "mean_reversion_5": -data["momentum_5"],
        "volatility_scaled_momentum": data["volatility_scaled_momentum"],
        "cross_sectional_momentum_60": data["rank_momentum_60"],
        "low_volatility": data["rank_low_volatility"],
        "random_control": data["random_control"],
    }
    try:
        return signals[candidate]
    except KeyError as exc:
        raise ValidationError(f"unsupported return candidate: {candidate}") from exc


def _split(data: pd.DataFrame, spec: ResearchSpec) -> dict[str, pd.DataFrame]:
    train_start = pd.Timestamp(spec.train_start, tz="UTC")
    validation_start = pd.Timestamp(spec.validation_start, tz="UTC")
    test_start = pd.Timestamp(spec.test_start, tz="UTC")
    test_end = pd.Timestamp(spec.test_end, tz="UTC")
    dates = data["timestamp"]
    targets = data["target_timestamp"]
    return {
        "train": data[
            (dates >= train_start) & (targets < validation_start) & targets.notna()
        ].copy(),
        "validation": data[
            (dates >= validation_start)
            & (dates < test_start)
            & (targets >= validation_start)
            & (targets < test_start)
        ].copy(),
        "test": data[
            (dates >= test_start)
            & (dates <= test_end)
            & (targets >= test_start)
            & (targets <= test_end)
        ].copy(),
    }


def _metrics_for_signal(
    data: pd.DataFrame, signal: pd.Series, spec: ResearchSpec
) -> dict[str, Any]:
    scored = data[["timestamp", "symbol", "target_return"]].copy()
    scored["signal"] = signal
    clean = scored.dropna(subset=["signal", "target_return"])
    if clean.empty:
        raise ValidationError("return candidate has no finite signal/target pairs")
    pearson, pearson_p, n = pearson_ic(clean["signal"], clean["target_return"])
    spearman, spearman_p, _ = spearman_ic(clean["signal"], clean["target_return"])
    backtest = run_backtest(
        clean,
        transaction_cost_bps=spec.transaction_cost_bps,
        spread_bps=spec.spread_bps,
        slippage_bps=spec.slippage_bps,
    )
    daily_ic: list[float] = []
    for _, group in clean.groupby("timestamp", sort=True):
        if len(group) < 3:
            continue
        correlation, _, _ = pearson_ic(group["signal"], group["target_return"])
        if np.isfinite(correlation):
            daily_ic.append(correlation)
    dependence_aware = (
        hac_mean_test(daily_ic)
        if len(daily_ic) >= 3
        else hac_mean_test(backtest.returns["net_return"])
    )
    return {
        "n": n,
        "pearson_ic": pearson,
        "pearson_p_value": pearson_p,
        "spearman_ic": spearman,
        "spearman_p_value": spearman_p,
        "daily_ic_mean": float(np.mean(daily_ic)) if daily_ic else float("nan"),
        "daily_ic_observations": len(daily_ic),
        "dependence_aware_p_value": dependence_aware["p_value"],
        "dependence_aware_inference": (
            "date-level cross-sectional Pearson IC"
            if len(daily_ic) >= 3
            else "daily portfolio net return fallback"
        ),
        "bootstrap_net_return": moving_block_bootstrap_mean(
            backtest.returns["net_return"], seed=spec.seed
        ),
        "hac_net_return": hac_mean_test(backtest.returns["net_return"]),
        "backtest": backtest.metrics,
    }


def _ridge_result(splits: dict[str, pd.DataFrame], spec: ResearchSpec) -> dict[str, Any]:
    feature_names = list(spec.predictors)
    train = splits["train"].dropna(subset=[*feature_names, "target_return"])
    validation = splits["validation"].dropna(subset=[*feature_names, "target_return"])
    test = splits["test"].dropna(subset=[*feature_names, "target_return"])
    if train.empty or validation.empty or test.empty:
        raise ValidationError("return ridge model requires non-empty partitions")
    validation_scored = validation[["timestamp", "symbol", "target_return"]].copy()
    validation_scored["signal"] = ridge_predict(
        train[feature_names], train["target_return"], validation[feature_names]
    )
    test_scored = test[["timestamp", "symbol", "target_return"]].copy()
    test_scored["signal"] = ridge_predict(
        train[feature_names], train["target_return"], test[feature_names]
    )
    equal_weight = test[["timestamp", "symbol", "target_return"]].copy()
    equal_weight["signal"] = 1.0
    return {
        "model": "ridge",
        "fit_rows": len(train),
        "preprocessing": "standardization means/scales fit on train only",
        "validation": _metrics_for_signal(validation_scored, validation_scored["signal"], spec),
        "test": _metrics_for_signal(test_scored, test_scored["signal"], spec),
        "equal_weight_baseline": _metrics_for_signal(equal_weight, equal_weight["signal"], spec),
    }


def _run_id(spec: ResearchSpec, manifest: dict[str, Any]) -> str:
    material = json.dumps(
        {
            "code_fingerprint": _code_fingerprint(),
            "spec_hash": spec.config_hash(),
            "selected_data_sha256": manifest["selected_data_sha256"],
            "source_url": manifest["source_url"],
            "weighting": manifest["weighting"],
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return hashlib.sha256(material).hexdigest()[:20]


def _write_svg_charts(
    result: dict[str, Any], curves: dict[str, pd.Series], artifact_dir: Path
) -> dict[str, str]:
    artifact_dir.mkdir(parents=True, exist_ok=True)

    def points(series: pd.Series, width: int = 900, height: int = 420) -> str:
        values = np.asarray(series, dtype=float)
        if len(values) == 0:
            return ""
        minimum = float(np.min(values))
        maximum = float(np.max(values))
        span = maximum - minimum or 1.0
        coordinates = []
        for index, value in enumerate(values):
            x = 40.0 + (width - 60.0) * index / max(len(values) - 1, 1)
            y = height - 30.0 - (height - 60.0) * (value - minimum) / span
            coordinates.append(f"{x:.2f},{y:.2f}")
        return " ".join(coordinates)

    palette = ("#1f77b4", "#d62728", "#2ca02c", "#9467bd")
    width, height = 900, 420
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" role="img" aria-label="Held-out equity curves">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="40" y="24" font-family="sans-serif" font-size="16">French portfolio panel — held-out cumulative net returns</text>',
        '<line x1="40" y1="390" x2="880" y2="390" stroke="#999"/>',
    ]
    for color, (label, series) in zip(palette, curves.items(), strict=False):
        lines.append(
            f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{points(series)}"/>'
        )
        lines.append(
            f'<text x="{50 + 190 * list(curves).index(label)}" y="410" fill="{color}" font-family="sans-serif" font-size="12">{label}</text>'
        )
    lines.append("</svg>")
    equity_path = artifact_dir / "held-out-equity-curves.svg"
    equity_path.write_text("\n".join(lines), encoding="utf-8")

    candidates = [item for item in result["candidate_results"] if item.get("status") != "failed"]
    max_value = max(
        [abs(float(item["test"]["backtest"].get("sharpe") or 0.0)) for item in candidates] + [1.0]
    )
    bar_lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="420" role="img" aria-label="Candidate held-out Sharpe ratios">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="40" y="24" font-family="sans-serif" font-size="16">French portfolio panel — held-out Sharpe by hypothesis</text>',
        '<line x1="440" y1="50" x2="440" y2="370" stroke="#999"/>',
    ]
    for index, item in enumerate(candidates):
        value = float(item["test"]["backtest"].get("sharpe") or 0.0)
        y = 65 + index * 40
        bar_width = 330.0 * value / max_value
        x = 440.0 if value >= 0 else 440.0 + bar_width
        color = "#2ca02c" if value >= 0 else "#d62728"
        bar_lines.append(
            f'<rect x="{x:.2f}" y="{y}" width="{abs(bar_width):.2f}" height="20" fill="{color}"/>'
        )
        bar_lines.append(
            f'<text x="40" y="{y + 15}" font-family="sans-serif" font-size="12">{item["candidate"]}: {value:.3f}</text>'
        )
    bar_lines.append("</svg>")
    sharpe_path = artifact_dir / "held-out-sharpe-by-hypothesis.svg"
    sharpe_path.write_text("\n".join(bar_lines), encoding="utf-8")
    return {
        "held_out_equity_curves": str(equity_path),
        "held_out_sharpe_by_hypothesis": str(sharpe_path),
    }


def run_return_experiment(
    frame: pd.DataFrame,
    spec: ResearchSpec,
    *,
    manifest: dict[str, Any],
    registry: ExperimentRegistry,
    artifact_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Evaluate pre-registered signals on a genuine daily return panel."""

    available_symbols = set(frame["symbol"].unique())
    requested_symbols = set(spec.research_universe)
    missing_symbols = sorted(requested_symbols - available_symbols)
    if missing_symbols:
        raise ValidationError(
            f"research universe symbols absent from return panel: {', '.join(missing_symbols)}"
        )
    data = frame[frame["symbol"].isin(requested_symbols)].copy()
    if spec.prediction_horizon != 1:
        raise ValidationError("return-panel execution currently supports prediction_horizon=1 only")
    if spec.target_variable != "next_daily_portfolio_return":
        raise ValidationError("return-panel target_variable must be 'next_daily_portfolio_return'")
    requested_features = tuple(spec.predictors)
    required_features = set().union(
        *(
            CANDIDATE_FEATURE_REQUIREMENTS.get(candidate, set())
            for candidate in spec.candidate_signals
        )
    )
    missing_features = sorted(required_features - set(requested_features))
    if missing_features:
        raise ValidationError(
            "spec.predictors must include candidate features: " + ", ".join(missing_features)
        )
    run_id = _run_id(spec, manifest)
    existing = registry.start_run(
        run_id, spec.config_hash(), spec.to_dict(), manifest["selected_data_sha256"]
    )
    if existing and existing["status"] == "completed" and existing["result_json"]:
        return cast(dict[str, Any], json.loads(existing["result_json"]))
    if existing and existing["status"] == "running":
        raise ValidationError(f"experiment {run_id} is already running")
    try:
        features = build_return_features(data, feature_names=requested_features, seed=spec.seed)
        usable = usable_rows(features, requested_features)
        splits = _split(usable, spec)
        if any(splits[name].empty for name in ("train", "validation", "test")):
            raise ValidationError("return experiment partitions must all contain usable rows")
        candidates: list[dict[str, Any]] = []
        for candidate in spec.candidate_signals:
            try:
                candidate_data = usable.copy()
                candidate_data["signal"] = candidate_signal(candidate_data, candidate)
                partition_results: dict[str, Any] = {}
                for name, partition in splits.items():
                    signal = candidate_data.loc[partition.index, "signal"]
                    partition_results[name] = _metrics_for_signal(partition, signal, spec)
                attempt = {"candidate": candidate, **partition_results}
                candidates.append(attempt)
                registry.record_attempt(run_id, candidate, status="completed", result=attempt)
            except Exception as exc:
                registry.record_attempt(run_id, candidate, status="failed", error=str(exc))
                candidates.append({"candidate": candidate, "status": "failed", "error": str(exc)})
        completed = [item for item in candidates if item.get("status") != "failed"]
        if not completed:
            raise ValidationError("all return candidates failed")
        validation_scores = np.asarray(
            [item["validation"]["backtest"]["sharpe"] for item in completed], dtype=float
        )
        if not np.isfinite(validation_scores).any():
            raise ValidationError("return candidates have no finite validation Sharpe")
        selected = completed[int(np.nanargmax(validation_scores))]["candidate"]
        p_values = [float(item["test"]["dependence_aware_p_value"]) for item in completed]
        fdr = benjamini_hochberg(
            [value if np.isfinite(value) else 1.0 for value in p_values],
            q=spec.significance_level,
        )
        for item, adjusted, rejected in zip(
            completed, fdr["adjusted_p_values"], fdr["rejected"], strict=True
        ):
            item["test"]["fdr_adjusted_p_value"] = adjusted
            item["test"]["fdr_rejected"] = rejected

        selected_signal = candidate_signal(usable, selected)
        selected_frame = usable.loc[
            splits["test"].index, ["timestamp", "symbol", "target_return", "realized_vol_20"]
        ].copy()
        selected_frame["signal"] = selected_signal.loc[selected_frame.index]
        baseline_frame = selected_frame.copy()
        baseline_frame["signal"] = 1.0
        selected_backtest = run_backtest(
            selected_frame,
            transaction_cost_bps=spec.transaction_cost_bps,
            spread_bps=spec.spread_bps,
            slippage_bps=spec.slippage_bps,
        )
        baseline_backtest = run_backtest(
            baseline_frame,
            transaction_cost_bps=spec.transaction_cost_bps,
            spread_bps=spec.spread_bps,
            slippage_bps=spec.slippage_bps,
        )
        result: dict[str, Any] = {
            "experiment_type": "daily-return-panel",
            "experiment_id": run_id,
            "code_version": "0.3.0",
            "code_fingerprint": _code_fingerprint(),
            "spec": spec.to_dict(),
            "spec_hash": spec.config_hash(),
            "predictors": list(spec.predictors),
            "dataset": manifest,
            "split_counts": {name: len(partition) for name, partition in splits.items()},
            "selected_candidate": selected,
            "candidate_results": candidates,
            "hypotheses": [
                spec.research_question,
                f"Expected relationship: {spec.expected_relationship}",
                f"Null hypothesis: {spec.null_hypothesis}",
                f"Pre-registered candidate family: {', '.join(spec.candidate_signals)}",
            ],
            "multiple_testing": {
                "method": "Benjamini-Hochberg",
                "q": spec.significance_level,
                "family_size": len(completed),
                "p_value_source": "date-level cross-sectional IC HAC tests",
                "dependence_assumption": "BH is applied to the fixed candidate family; arbitrary dependence among related candidates is not modeled.",
            },
            "baseline": {
                "name": "equal_weight_long",
                "test": _metrics_for_signal(baseline_frame, baseline_frame["signal"], spec),
            },
            "ridge": _ridge_result(splits, spec),
            "robustness": {
                "selected_candidate": selected,
                "cost_sensitivity": cost_sensitivity(selected_frame, spec),
                "volatility_regimes": volatility_regime_sensitivity(selected_frame, spec),
                "parameter_sensitivity": {
                    "pre_registered_candidates": [
                        "momentum_5",
                        "momentum_20",
                        "cross_sectional_momentum_60",
                    ],
                    "interpretation": "Window variation is evaluated as a fixed candidate family; the test period is not retuned.",
                },
            },
            "limitations": [
                "The source contains portfolio returns, not individual security OHLCV bars; results are asset-pricing portfolio evidence.",
                "French Data Library portfolios inherit CRSP/Compustat construction, delisting, and formation rules described by the provider.",
                "The source forbids redistribution; only aggregate results, charts, provenance, and checksums are committed.",
                "The sign-based daily backtest is a research approximation and does not model market impact, borrow fees, or intraday execution.",
                "Each chronological partition starts from a flat position, so the first held-out entry incurs turnover cost; borrow, financing, and market-impact costs are not modeled.",
                "Benjamini-Hochberg is applied to a fixed family of related candidate p-values; arbitrary candidate dependence is not modeled beyond the date-level HAC inference.",
                "Historical portfolio returns are not a promise of future returns or investment advice.",
            ],
        }
        if artifact_dir is not None:
            result["visualizations"] = _write_svg_charts(
                result,
                {
                    selected: pd.Series(np.cumprod(1.0 + selected_backtest.returns["net_return"])),
                    "equal_weight_long": pd.Series(
                        np.cumprod(1.0 + baseline_backtest.returns["net_return"])
                    ),
                },
                Path(artifact_dir),
            )
        safe_result = _json_safe(result)
        registry.complete_run(run_id, safe_result)
        return cast(dict[str, Any], safe_result)
    except Exception as exc:
        registry.fail_run(run_id, str(exc))
        raise
