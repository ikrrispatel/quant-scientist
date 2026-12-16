from __future__ import annotations

import json

from quant_scientist.cli import main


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
