"""Aggregate report rendering for restricted real-data return experiments."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _number(value: Any) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


def render_return_report(result: dict[str, Any]) -> str:
    dataset = result["dataset"]
    spec = result["spec"]
    lines = [
        "# QuantScientist genuine-data research report",
        "",
        "> This report contains aggregate research evidence from a restricted provider dataset. It is not investment advice and does not redistribute raw observations.",
        "",
        "## Research hypotheses",
        "",
    ]
    lines.extend(f"- {hypothesis}" for hypothesis in result["hypotheses"])
    lines.extend(
        [
            "",
            "## Dataset provenance",
            "",
            f"- Source: {dataset['source']}",
            f"- Source URL: {dataset['source_url']}",
            f"- Weighting: {dataset['weighting']}",
            f"- Date range: {dataset['start']} to {dataset['end']}",
            f"- Assets: {dataset['asset_count']} characteristic portfolios",
            f"- Observations: {dataset['observation_count']} non-missing return observations out of {dataset['total_observation_slots']} slots",
            f"- Missing observations: {dataset['missing_observation_count']}",
            f"- Observations per asset: {dataset['min_observations_per_asset']} to {dataset['max_observations_per_asset']}",
            f"- Local archive SHA-256: \x60{dataset['local_file_sha256']}\x60",
            f"- Selected data SHA-256: \x60{dataset['selected_data_sha256']}\x60",
            f"- Usage restriction: {dataset['license_note']}",
            "",
            "## Mathematical methodology",
            "",
            "For portfolio i on date t, the target is the next observed daily simple return r(i,t+1). Signals are formed only from returns through t.",
            "",
            "- Momentum(w): sum of the previous w daily returns.",
            "- Mean reversion(5): -Momentum(5).",
            "- Volatility-scaled momentum: Momentum(20) / rolling standard deviation(20).",
            "- Cross-sectional momentum: the within-date percentile rank of Momentum(60), centered at zero.",
            "- Positions: sign(signal), with daily turnover costs of "
            f"{spec['transaction_cost_bps']} + {spec['spread_bps']} + {spec['slippage_bps']} bps.",
            f"- Predictors are the specification's declared features: {', '.join(result['predictors'])}.",
            "- Inference: date-level cross-sectional information coefficients with HAC mean tests; confidence intervals use moving-block bootstrap; candidate p-values use Benjamini-Hochberg FDR.",
            "- BH caveat: the fixed candidate family contains related signals; arbitrary dependence among candidate p-values is not modeled.",
            "- Partition convention: each train/validation/test backtest starts flat, so initial entry turnover is charged; borrow, financing, and market impact are excluded.",
            "",
            "## Experimental design",
            "",
            f"- Experiment ID: \x60{result['experiment_id']}\x60",
            f"- Spec SHA-256: \x60{result['spec_hash']}\x60",
            f"- Train / validation / held-out rows: {result['split_counts']['train']} / {result['split_counts']['validation']} / {result['split_counts']['test']}",
            f"- Number of evaluated candidates: {len(result['candidate_results'])}",
            f"- Candidate selected only on validation: \x60{result['selected_candidate']}\x60",
            "",
            "## Candidate results",
            "",
            "| Candidate | Validation Sharpe | Held-out Sharpe | Held-out net return | Held-out max drawdown | Bootstrap 95% mean interval | Dependence-aware p | FDR-adjusted p | Reject |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for item in result["candidate_results"]:
        if item.get("status") == "failed":
            lines.append(
                f"| {item['candidate']} | failed | failed | n/a | n/a | n/a | n/a | n/a | n/a |"
            )
            continue
        validation = item["validation"]["backtest"]
        test = item["test"]
        test_backtest = test["backtest"]
        bootstrap = test["bootstrap_net_return"]
        lines.append(
            f"| {item['candidate']} | {_number(validation.get('sharpe'))} | {_number(test_backtest.get('sharpe'))} | {_number(test_backtest.get('net_return_total'))} | {_number(test_backtest.get('max_drawdown'))} | [{_number(bootstrap.get('lower'))}, {_number(bootstrap.get('upper'))}] | {_number(test.get('dependence_aware_p_value'))} | {_number(test.get('fdr_adjusted_p_value'))} | {test.get('fdr_rejected', False)} |"
        )
    ridge = result["ridge"]
    baseline = result["baseline"]["test"]
    lines.extend(
        [
            "",
            "## Baselines and model comparison",
            "",
            f"- Equal-weight long baseline held-out Sharpe: \x60{_number(baseline['backtest'].get('sharpe'))}\x60; net return: \x60{_number(baseline['backtest'].get('net_return_total'))}\x60.",
            f"- Ridge fit rows: \x60{ridge['fit_rows']}\x60; preprocessing: {ridge['preprocessing']}.",
            f"- Ridge validation Sharpe: \x60{_number(ridge['validation']['backtest'].get('sharpe'))}\x60.",
            f"- Ridge held-out Sharpe: \x60{_number(ridge['test']['backtest'].get('sharpe'))}\x60.",
            f"- Ridge held-out max drawdown: \x60{_number(ridge['test']['backtest'].get('max_drawdown'))}\x60.",
            "",
            "## Cost, risk, and robustness",
            "",
            "The selected candidate is held fixed while cost assumptions and volatility regimes vary.",
            "",
            "| Cost multiplier | Net return | Sharpe | Max drawdown | Total cost |",
            "|---:|---:|---:|---:|---:|",
        ]
    )
    for sensitivity in result["robustness"]["cost_sensitivity"]:
        metrics = sensitivity["metrics"]
        lines.append(
            f"| {_number(sensitivity['cost_multiplier'])} | {_number(metrics.get('net_return_total'))} | {_number(metrics.get('sharpe'))} | {_number(metrics.get('max_drawdown'))} | {_number(metrics.get('total_cost'))} |"
        )
    regimes = result["robustness"]["volatility_regimes"]
    lines.extend(
        [
            "",
            f"Volatility regime status: \x60{regimes['status']}\x60.",
            "",
            "## Rejected hypotheses and negative findings",
            "",
        ]
    )
    rejected = [
        item["candidate"]
        for item in result["candidate_results"]
        if item.get("status") != "failed" and not item["test"].get("fdr_rejected", False)
    ]
    lines.extend(
        f"- \x60{candidate}\x60 did not reject the zero-predictive-value null after FDR correction."
        for candidate in rejected
    )
    lines.extend(f"- {limitation}" for limitation in result["limitations"])
    lines.extend(
        [
            "",
            "## Visualizations and reproducibility",
            "",
            f"- Visualizations: \x60{result.get('visualizations', {}).get('held_out_equity_curves', 'not generated')}\x60 and \x60{result.get('visualizations', {}).get('held_out_sharpe_by_hypothesis', 'not generated')}\x60.",
            "- Download the provider archive with \x60uv run qs fetch-french --output /tmp/qs-25-portfolios.zip\x60, then rerun the documented \x60qs run-french\x60 command. The raw archive is intentionally not committed.",
            f"- Code fingerprint: \x60{result['code_fingerprint']}\x60.",
            "",
        ]
    )
    return "\n".join(lines)


def write_return_report(result: dict[str, Any], path: str | Path) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_return_report(result), encoding="utf-8")
    output.with_suffix(".json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
