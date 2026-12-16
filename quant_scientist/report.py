"""Generate inspectable research reports from stored experiment results."""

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


def render_report(result: dict[str, Any]) -> str:
    spec = result["spec"]
    dataset = result["dataset"]
    lines = [
        "# QuantScientist research report",
        "",
        "> This report is generated from an immutable experiment result. It is historical research evidence, not investment advice.",
        "",
        "## Abstract",
        "",
        f"Research question: {spec['research_question']}",
        "",
        f"Selected by validation-period net Sharpe: `{result['selected_candidate']}`. Held-out results are reported without retuning the candidate on the test period.",
        "",
        "## Provenance",
        "",
        f"- Experiment: `{result['experiment_id']}`",
        f"- Spec SHA-256: `{result['spec_hash']}`",
        f"- Dataset: {dataset['source']} ({dataset['row_count']} rows; {dataset['start']} to {dataset['end']})",
        f"- Dataset SHA-256: `{dataset['sha256']}`",
        f"- Symbols: {', '.join(dataset['symbols'])}",
        f"- License note: {dataset['license_note']}",
        "",
        "## Design",
        "",
        f"- Train rows: {result['split_counts']['train']}",
        f"- Validation rows: {result['split_counts']['validation']}",
        f"- Held-out test rows: {result['split_counts']['test']}",
        "- Signal availability: close of day t",
        "- Execution approximation: next-session open-to-close return",
        f"- Costs: {spec['transaction_cost_bps']} bps transaction + {spec['spread_bps']} bps spread + {spec['slippage_bps']} bps slippage per turnover unit",
        "",
        "## Candidate results",
        "",
        "| Candidate | Validation Sharpe | Test Sharpe | Test Pearson IC | FDR-adjusted p | FDR reject | Test max drawdown |",
        "|---|---:|---:|---:|---:|---|---:|",
    ]
    for item in result["candidate_results"]:
        if item.get("status") == "failed":
            lines.append(f"| {item['candidate']} | failed | failed | n/a | n/a | n/a | n/a |")
            continue
        validation = item["validation"]["backtest"]
        test = item["test"]
        lines.append(
            f"| {item['candidate']} | {_number(validation.get('sharpe'))} | {_number(test['backtest'].get('sharpe'))} | {_number(test.get('pearson_ic'))} | {_number(test.get('fdr_adjusted_p_value'))} | {test.get('fdr_rejected', False)} | {_number(test['backtest'].get('max_drawdown'))} |"
        )
    ridge = result["ridge"]
    lines.extend(
        [
            "",
            "## Model comparison",
            "",
            f"Ridge fit rows: {ridge['fit_rows']}; preprocessing: {ridge['preprocessing']}.",
            "",
            f"- Validation Sharpe: `{_number(ridge['validation']['backtest'].get('sharpe'))}`",
            f"- Held-out Sharpe: `{_number(ridge['test']['backtest'].get('sharpe'))}`",
            f"- Held-out max drawdown: `{_number(ridge['test']['backtest'].get('max_drawdown'))}`",
            f"- Historical-mean baseline held-out Sharpe: `{_number(ridge['historical_mean_baseline']['test']['backtest'].get('sharpe'))}`",
            "",
            "## Robustness",
            "",
            "The selected candidate is held fixed while costs and volatility regimes vary.",
            "",
            "| Cost multiplier | Net return total | Sharpe | Max drawdown |",
            "|---:|---:|---:|---:|",
        ]
    )
    for sensitivity in result["robustness"]["cost_sensitivity"]:
        metrics = sensitivity["metrics"]
        lines.append(
            f"| {_number(sensitivity['cost_multiplier'])} | {_number(metrics.get('net_return_total'))} | {_number(metrics.get('sharpe'))} | {_number(metrics.get('max_drawdown'))} |"
        )
    lines.extend(
        [
            "",
            f"Volatility regime result: `{result['robustness']['volatility_regimes']['status']}`.",
            "",
            "## Negative findings and limitations",
            "",
        ]
    )
    lines.extend(f"- {limitation}" for limitation in result["limitations"])
    lines.extend(
        [
            "",
            "## Reproducibility",
            "",
            "The JSON result, spec hash, dataset hash, seed, cost assumptions, and registry record are the reproducibility boundary. Re-run the same spec and dataset to retrieve the same experiment ID.",
            "",
        ]
    )
    return "\n".join(lines)


def write_report(result: dict[str, Any], path: str | Path) -> None:
    path_obj = Path(path)
    path_obj.parent.mkdir(parents=True, exist_ok=True)
    path_obj.write_text(render_report(result), encoding="utf-8")
    path_obj.with_suffix(".json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
