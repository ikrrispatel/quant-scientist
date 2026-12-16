from __future__ import annotations

import pandas as pd
import pytest

from quant_scientist.data import (
    FredClient,
    fingerprint,
    load_parquet,
    normalize_market_frame,
    save_parquet,
)
from quant_scientist.domain import ValidationError


def test_normalization_sorts_and_fingerprints(market_frame: pd.DataFrame) -> None:
    shuffled = market_frame.sample(frac=1.0, random_state=3)
    normalized = normalize_market_frame(shuffled)
    assert normalized.iloc[0]["symbol"] == "AAA"
    assert normalized.iloc[0]["timestamp"] < normalized.iloc[-1]["timestamp"]
    assert fingerprint(normalized) == fingerprint(market_frame)


def test_conflicting_duplicates_are_rejected(market_frame: pd.DataFrame) -> None:
    duplicate = market_frame.iloc[[0]].copy()
    duplicate["close"] = duplicate["close"] + 1.0
    with pytest.raises(ValidationError, match="duplicate"):
        normalize_market_frame(pd.concat([market_frame, duplicate], ignore_index=True))


def test_invalid_ohlc_is_rejected(market_frame: pd.DataFrame) -> None:
    invalid = market_frame.copy()
    invalid.loc[0, "high"] = invalid.loc[0, "low"] - 1.0
    with pytest.raises(ValidationError, match="high"):
        normalize_market_frame(invalid)


def test_fred_adapter_parses_observation_csv(monkeypatch) -> None:
    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self, _limit=-1):
            return b"observation_date,DGS10\n2020-01-01,1.5\n2020-01-02,1.6\n"

    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: Response())
    frame, url = FredClient().fetch_series("DGS10", start="2020-01-01")
    assert frame["value"].tolist() == [1.5, 1.6]
    assert "DGS10" in url


def test_parquet_sidecar_preserves_provenance(tmp_path, market_frame: pd.DataFrame) -> None:
    path = tmp_path / "prices.parquet"
    source = market_frame.copy()
    source.attrs["adjusted_prices"] = True
    manifest = save_parquet(source, path)
    assert (tmp_path / "prices.parquet.manifest.json").exists()
    loaded = load_parquet(path)
    assert loaded.attrs["manifest"]["sha256"] == manifest.sha256
    assert loaded.attrs["manifest"]["license_note"]
    assert loaded.attrs["adjusted_prices"] is True
