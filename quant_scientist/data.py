"""Data normalization, provenance, and bounded provider adapters."""

from __future__ import annotations

import hashlib
import io
import json
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow.parquet as parquet

from .domain import DatasetManifest, ValidationError

REQUIRED_COLUMNS = ("timestamp", "symbol", "open", "high", "low", "close", "volume")
PRICE_COLUMNS = ("open", "high", "low", "close")
MAX_FILE_BYTES = 512 * 1024 * 1024
MAX_ROWS = 5_000_000
CSV_CHUNK_ROWS = 100_000


def normalize_market_frame(frame: pd.DataFrame, *, adjusted_prices: bool = False) -> pd.DataFrame:
    """Normalize and validate OHLCV data without imputing prices."""

    data = frame.copy()
    aliases = {
        "date": "timestamp",
        "datetime": "timestamp",
        "Date": "timestamp",
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume",
        "Symbol": "symbol",
    }
    data = data.rename(columns={key: value for key, value in aliases.items() if key in data})
    missing = sorted(set(REQUIRED_COLUMNS) - set(data.columns))
    if missing:
        raise ValidationError(f"market data missing columns: {', '.join(missing)}")
    data = data.loc[:, list(REQUIRED_COLUMNS)].copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True, errors="coerce").dt.normalize()
    data["symbol"] = data["symbol"].astype(str).str.strip().str.upper()
    for column in (*PRICE_COLUMNS, "volume"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
    if data["timestamp"].isna().any() or (data["symbol"] == "").any():
        raise ValidationError("timestamps and symbols must be valid")
    if data.duplicated(["timestamp", "symbol"]).any():
        duplicate_rows = data[data.duplicated(["timestamp", "symbol"], keep=False)]
        varying = duplicate_rows.groupby(["timestamp", "symbol"], sort=False)[
            [*list(PRICE_COLUMNS), "volume"]
        ].nunique(dropna=False)
        if (varying > 1).any().any():
            raise ValidationError("conflicting duplicate timestamp/symbol rows")
        data = data.drop_duplicates(["timestamp", "symbol"], keep="last")
    if data[list(PRICE_COLUMNS)].isna().any().any():
        raise ValidationError("price columns cannot contain missing values")
    if not np.isfinite(data[[*list(PRICE_COLUMNS), "volume"]].to_numpy(dtype=float)).all():
        raise ValidationError("OHLCV values must be finite")
    if (data[list(PRICE_COLUMNS)] <= 0).any().any():
        raise ValidationError("prices must be strictly positive")
    if (data["volume"] < 0).any():
        raise ValidationError("volume cannot be negative")
    if (data["high"] < data[["open", "close", "low"]].max(axis=1)).any():
        raise ValidationError("high must be at least open, close, and low")
    if (data["low"] > data[["open", "close", "high"]].min(axis=1)).any():
        raise ValidationError("low must be at most open, close, and high")
    data = data.sort_values(["symbol", "timestamp"], kind="stable").reset_index(drop=True)
    data.attrs["adjusted_prices"] = adjusted_prices
    return data


def load_csv(path: str | Path, *, symbol: str | None = None) -> pd.DataFrame:
    """Load a local CSV and normalize it; a single-symbol file may omit symbol."""

    path_obj = Path(path)
    if path_obj.stat().st_size > MAX_FILE_BYTES:
        raise ValidationError("CSV exceeds the 512 MiB safety limit")
    data = _read_csv_bounded(path_obj)
    if "symbol" not in {column.lower() for column in data.columns}:
        if symbol is None:
            raise ValidationError("single-symbol CSV requires --symbol or a symbol column")
        data["symbol"] = symbol
    normalized = normalize_market_frame(data)
    _attach_sidecar(normalized, path_obj)
    return normalized


def canonical_bytes(frame: pd.DataFrame) -> bytes:
    """Serialize normalized data deterministically for a dataset fingerprint."""

    data = normalize_market_frame(frame)
    canonical = data.copy()
    canonical["timestamp"] = canonical["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    serialized = canonical.to_csv(index=False, float_format="%.12g", lineterminator="\n")
    return str(serialized).encode("utf-8")


def fingerprint(frame: pd.DataFrame) -> str:
    return hashlib.sha256(canonical_bytes(frame)).hexdigest()


def manifest_for(
    frame: pd.DataFrame,
    *,
    source: str,
    source_url: str,
    license_note: str,
    retrieved_at: str | None = None,
    adjusted_prices: bool = False,
) -> DatasetManifest:
    data = normalize_market_frame(frame, adjusted_prices=adjusted_prices)
    return DatasetManifest(
        source=source,
        source_url=source_url,
        retrieved_at=retrieved_at or datetime.now(UTC).isoformat(),
        symbols=tuple(sorted(data["symbol"].unique().tolist())),
        row_count=len(data),
        start=data["timestamp"].min().date().isoformat(),
        end=data["timestamp"].max().date().isoformat(),
        sha256=fingerprint(data),
        adjusted_prices=adjusted_prices,
        license_note=license_note,
    )


def save_parquet(frame: pd.DataFrame, path: str | Path) -> DatasetManifest:
    data = normalize_market_frame(
        frame, adjusted_prices=bool(frame.attrs.get("adjusted_prices", False))
    )
    path_obj = Path(path)
    path_obj.parent.mkdir(parents=True, exist_ok=True)
    data.to_parquet(path_obj, index=False)
    manifest = manifest_for(
        data,
        source="local-parquet",
        source_url=str(path_obj),
        license_note="Inherited from the source recorded by the downloader; inspect before redistribution.",
        adjusted_prices=bool(data.attrs.get("adjusted_prices", False)),
    )
    _write_manifest(path_obj, manifest)
    return manifest


def load_parquet(path: str | Path) -> pd.DataFrame:
    path_obj = Path(path)
    if path_obj.stat().st_size > MAX_FILE_BYTES:
        raise ValidationError("Parquet exceeds the 512 MiB safety limit")
    metadata = parquet.ParquetFile(path_obj).metadata
    if metadata is None or metadata.num_rows > MAX_ROWS:
        raise ValidationError("Parquet exceeds the 5,000,000 row safety limit")
    normalized = normalize_market_frame(pd.read_parquet(path_obj, columns=list(REQUIRED_COLUMNS)))
    _attach_sidecar(normalized, path_obj)
    return normalized


def _read_csv_bounded(source: Any) -> pd.DataFrame:
    chunks: list[pd.DataFrame] = []
    rows = 0
    for chunk in pd.read_csv(source, chunksize=CSV_CHUNK_ROWS):
        rows += len(chunk)
        if rows > MAX_ROWS:
            raise ValidationError("CSV exceeds the 5,000,000 row safety limit")
        chunks.append(chunk)
    return pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()


def _write_manifest(path: Path, manifest: DatasetManifest) -> None:
    sidecar = Path(f"{path}.manifest.json")
    sidecar.write_text(
        json.dumps(manifest.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _attach_sidecar(frame: pd.DataFrame, path: Path) -> None:
    sidecar = Path(f"{path}.manifest.json")
    if not sidecar.is_file():
        return
    if sidecar.stat().st_size > 1_000_000:
        raise ValidationError("dataset manifest exceeds the 1 MiB safety limit")
    try:
        payload = json.loads(sidecar.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValidationError("dataset manifest is not valid JSON") from exc
    required = {"source", "source_url", "retrieved_at", "sha256", "license_note", "adjusted_prices"}
    if not isinstance(payload, dict) or not required.issubset(payload):
        raise ValidationError("dataset manifest is missing required provenance fields")
    frame.attrs["manifest"] = payload
    frame.attrs["adjusted_prices"] = bool(payload["adjusted_prices"])


class StooqClient:
    """Fetch daily bars for local research; Stooq files are not redistributed."""

    base_url = "https://stooq.com/q/d/l/"

    def fetch(
        self,
        symbol: str,
        *,
        start: str | None = None,
        end: str | None = None,
        retries: int = 3,
        timeout: float = 20.0,
    ) -> tuple[pd.DataFrame, str]:
        if retries < 1 or retries > 5:
            raise ValidationError("retries must be between 1 and 5")
        query: dict[str, str] = {"s": symbol.lower(), "i": "d"}
        if start:
            query["d1"] = start.replace("-", "")
        if end:
            query["d2"] = end.replace("-", "")
        url = f"{self.base_url}?{urllib.parse.urlencode(query)}"
        request = urllib.request.Request(url, headers={"User-Agent": "QuantScientist/0.1 research"})
        last_error: Exception | None = None
        for attempt in range(retries):
            try:
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    payload = response.read(64 * 1024 * 1024 + 1)
                if len(payload) > 64 * 1024 * 1024:
                    raise ValidationError("provider response exceeds 64 MiB safety limit")
                parsed = _read_csv_bounded(io.BytesIO(payload))
                parsed["symbol"] = symbol
                return normalize_market_frame(parsed), url
            except Exception as exc:  # provider failures are recorded by the caller
                last_error = exc
                if attempt + 1 < retries:
                    time.sleep(0.5 * (2**attempt))
        raise RuntimeError(f"Stooq download failed for {symbol}: {last_error}") from last_error


class FredClient:
    """Fetch a FRED graph CSV series without requiring an API key."""

    base_url = "https://fred.stlouisfed.org/graph/fredgraph.csv"

    def fetch_series(
        self,
        series_id: str,
        *,
        start: str | None = None,
        end: str | None = None,
        timeout: float = 20.0,
    ) -> tuple[pd.DataFrame, str]:
        normalized = series_id.strip().upper()
        if not normalized.isalnum() or len(normalized) > 32:
            raise ValidationError("series_id must be alphanumeric and at most 32 characters")
        query: dict[str, str] = {"id": normalized}
        if start:
            query["cosd"] = start
        if end:
            query["coed"] = end
        url = f"{self.base_url}?{urllib.parse.urlencode(query)}"
        request = urllib.request.Request(url, headers={"User-Agent": "QuantScientist/0.1 research"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = response.read(32 * 1024 * 1024 + 1)
        except Exception as exc:
            raise RuntimeError(f"FRED download failed for {normalized}: {exc}") from exc
        if len(payload) > 32 * 1024 * 1024:
            raise ValidationError("FRED response exceeds 32 MiB safety limit")
        raw = _read_csv_bounded(io.BytesIO(payload))
        if "observation_date" not in raw or normalized not in raw:
            raise ValidationError("FRED response did not contain the requested series")
        result = pd.DataFrame(
            {
                "timestamp": pd.to_datetime(
                    raw["observation_date"], utc=True, errors="coerce"
                ).dt.normalize(),
                "series_id": normalized,
                "value": pd.to_numeric(raw[normalized], errors="coerce"),
            }
        )
        return result.dropna(subset=["timestamp"]).reset_index(drop=True), url


def fetch_stooq_to_parquet(
    symbols: list[str],
    *,
    output: str | Path,
    start: str | None = None,
    end: str | None = None,
) -> DatasetManifest:
    if not symbols or len(symbols) > 16:
        raise ValidationError("symbols must contain between 1 and 16 values")
    client = StooqClient()
    frames: list[pd.DataFrame] = []
    urls: list[str] = []
    for symbol in symbols:
        frame, url = client.fetch(symbol, start=start, end=end)
        frames.append(frame)
        urls.append(url)
        if sum(len(item) for item in frames) > MAX_ROWS:
            raise ValidationError("combined provider data exceeds the 5,000,000 row safety limit")
    combined = normalize_market_frame(pd.concat(frames, ignore_index=True))
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_parquet(path, index=False)
    manifest = manifest_for(
        combined,
        source="stooq",
        source_url=", ".join(urls),
        license_note="Provider data is not bundled or redistributed; review current Stooq terms before use.",
    )
    _write_manifest(path, manifest)
    return manifest


def frame_from_records(records: list[dict[str, Any]]) -> pd.DataFrame:
    """Small explicit helper for deterministic fixtures and examples."""

    return normalize_market_frame(pd.DataFrame.from_records(records))
