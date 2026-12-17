from __future__ import annotations

import json

import numpy as np
import pandas as pd

from quant_scientist.cli import main
from quant_scientist.french_data import PORTFOLIO_NAMES


def test_cli_validate_and_run(market_frame, research_spec, tmp_path, capsys) -> None:
    data_path = tmp_path / "prices.csv"
    spec_path = tmp_path / "spec.json"
    report_path = tmp_path / "report.md"
    market_frame.to_csv(data_path, index=False)
    spec_path.write_text(json.dumps(research_spec.to_dict()), encoding="utf-8")
    assert main(["validate", str(spec_path)]) == 0
    assert (
        main(
            [
                "run",
                "--data",
                str(data_path),
                "--spec",
                str(spec_path),
                "--registry",
                str(tmp_path / "runs.db"),
                "--output",
                str(report_path),
            ]
        )
        == 0
    )
    assert report_path.exists()
    assert "experiment_id" in capsys.readouterr().out


def test_cli_runs_french_return_panel(tmp_path, research_spec, capsys) -> None:
    rng = np.random.default_rng(10)
    dates = pd.bdate_range("2010-01-01", periods=220)
    rows = [
        "Average Value Weighted Returns -- Daily",
        "header",
        "header",
    ]
    rows.extend(
        f"{timestamp:%Y%m%d} " + " ".join(f"{value:.6f}" for value in rng.normal(0, 1, 25))
        for timestamp in dates
    )
    data_path = tmp_path / "french.txt"
    data_path.write_text("\n".join(rows) + "\n\n", encoding="utf-8")
    spec = research_spec.to_dict()
    spec.update(
        {
            "research_universe": list(PORTFOLIO_NAMES),
            "predictors": [
                "momentum_5",
                "momentum_20",
                "momentum_60",
                "realized_vol_20",
                "volatility_scaled_momentum",
                "rank_momentum_60",
                "rank_low_volatility",
            ],
            "target_variable": "next_daily_portfolio_return",
            "train_start": "2010-01-01",
            "validation_start": "2010-06-01",
            "test_start": "2010-08-01",
            "test_end": "2010-11-01",
            "candidate_signals": ["momentum_5", "random_control"],
        }
    )
    spec_path = tmp_path / "french-spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    report_path = tmp_path / "french-report.md"
    assert (
        main(
            [
                "run-french",
                "--data",
                str(data_path),
                "--spec",
                str(spec_path),
                "--start",
                "2010-01-01",
                "--end",
                "2010-11-01",
                "--registry",
                str(tmp_path / "french.db"),
                "--output",
                str(report_path),
            ]
        )
        == 0
    )
    assert report_path.exists()
    assert (tmp_path / "french-research-artifacts/held-out-equity-curves.svg").exists()
    assert "experiment_id" in capsys.readouterr().out
