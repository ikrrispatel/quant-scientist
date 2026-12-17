from __future__ import annotations

import zipfile

from quant_scientist.french_data import PORTFOLIO_NAMES, load_french_daily_portfolios


def _sample_text() -> str:
    rows = [
        "Average Value Weighted Returns -- Daily",
        "                        Small                                 2                                  3                                  4                                Big",
        "            Low     2      3      4    High    Low     2      3      4    High    Low     2      3      4    High    Low     2      3      4    High    Low     2      3      4    High",
        "20100104 " + " ".join(["1.0"] * len(PORTFOLIO_NAMES)),
        "20100105 " + " ".join(["-99.99"] + ["2.0"] * (len(PORTFOLIO_NAMES) - 1)),
        "20100106 " + " ".join(["3.0"] * len(PORTFOLIO_NAMES)),
        "",
    ]
    return "\n".join(rows)


def test_french_parser_records_missing_values_and_provenance(tmp_path) -> None:
    path = tmp_path / "25_Portfolios_5x5_Daily.txt"
    path.write_text(_sample_text(), encoding="utf-8")
    frame, manifest = load_french_daily_portfolios(path, start="2010-01-01", end="2010-01-06")
    assert len(frame) == 74
    assert manifest.asset_count == 25
    assert manifest.total_observation_slots == 75
    assert manifest.missing_observation_count == 1
    assert manifest.min_observations_per_asset == 2
    assert frame["asset_return"].max() == 0.03


def test_french_parser_accepts_provider_zip(tmp_path) -> None:
    archive_path = tmp_path / "french.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("25_Portfolios_5x5_Daily.txt", _sample_text())
    frame, manifest = load_french_daily_portfolios(
        archive_path, start="2010-01-01", end="2010-01-06"
    )
    assert len(frame) == 74
    assert manifest.local_file_sha256
