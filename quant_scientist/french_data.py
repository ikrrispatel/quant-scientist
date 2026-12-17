"""Bounded ingestion for the non-redistributable Kenneth French daily files."""

from __future__ import annotations

import hashlib
import io
import json
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .domain import ValidationError

FRENCH_ARCHIVE_URL = (
    "https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/ftp/25_Portfolios_5x5_Daily_TXT.zip"
)
MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
PORTFOLIO_NAMES = tuple(
    f"{size}_{bucket}"
    for size in ("small", "2", "3", "4", "big")
    for bucket in ("low", "2", "3", "4", "high")
)


@dataclass(frozen=True, slots=True)
class ReturnDatasetManifest:
    source: str
    source_url: str
    local_file_sha256: str
    selected_data_sha256: str
    retrieved_at: str
    weighting: str
    units: str
    asset_count: int
    observation_count: int
    total_observation_slots: int
    missing_observation_count: int
    min_observations_per_asset: int
    max_observations_per_asset: int
    start: str
    end: str
    license_note: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_french_archive(
    output: str | Path, *, url: str = FRENCH_ARCHIVE_URL, timeout: float = 60.0
) -> dict[str, str | int]:
    """Download the provider archive without bypassing access controls."""

    request = urllib.request.Request(url, headers={"User-Agent": "QuantScientist/0.2 research"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read(MAX_ARCHIVE_BYTES + 1)
    except Exception as exc:
        raise RuntimeError(f"Kenneth French download failed: {exc}") from exc
    if len(payload) > MAX_ARCHIVE_BYTES:
        raise ValidationError("Kenneth French archive exceeds the 64 MiB safety limit")
    if not zipfile.is_zipfile(io.BytesIO(payload)):
        raise ValidationError("Kenneth French response is not a ZIP archive")
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(payload)
    return {
        "output": str(output_path),
        "source_url": url,
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def _source_text(path: Path) -> tuple[str, str]:
    if path.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValidationError("Kenneth French input exceeds the 64 MiB safety limit")
    local_sha256 = sha256_file(path)
    if path.suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(path) as archive:
                candidates = [
                    name
                    for name in archive.namelist()
                    if name.endswith("25_Portfolios_5x5_Daily.txt")
                ]
                if len(candidates) != 1:
                    raise ValidationError("ZIP does not contain one 25-portfolio daily file")
                info = archive.getinfo(candidates[0])
                if info.file_size > MAX_ARCHIVE_BYTES:
                    raise ValidationError(
                        "Kenneth French text file exceeds the 64 MiB safety limit"
                    )
                payload = archive.read(candidates[0])
        except zipfile.BadZipFile as exc:
            raise ValidationError("Kenneth French input is not a valid ZIP archive") from exc
        if len(payload) > MAX_ARCHIVE_BYTES:
            raise ValidationError("Kenneth French text file exceeds the 64 MiB safety limit")
        return payload.decode("utf-8"), local_sha256
    return path.read_text(encoding="utf-8"), local_sha256


def _parse_section(lines: list[str], marker: str) -> list[list[str]]:
    try:
        marker_index = next(index for index, line in enumerate(lines) if marker in line)
    except StopIteration as exc:
        raise ValidationError(f"Kenneth French file missing section: {marker}") from exc
    rows: list[list[str]] = []
    for line in lines[marker_index + 1 :]:
        if not line.strip():
            if rows:
                break
            continue
        fields = line.split()
        if not rows and len(fields) == len(PORTFOLIO_NAMES) + 1 and fields[0].isdigit():
            rows.append(fields)
            continue
        if not rows:
            continue
        if len(fields) != len(PORTFOLIO_NAMES) + 1:
            raise ValidationError("Kenneth French daily row has an unexpected column count")
        rows.append(fields)
    if not rows:
        raise ValidationError("Kenneth French section contains no observations")
    return rows


def load_french_daily_portfolios(
    path: str | Path,
    *,
    start: str,
    end: str,
    weighting: str = "value",
    source_url: str = FRENCH_ARCHIVE_URL,
) -> tuple[pd.DataFrame, ReturnDatasetManifest]:
    """Load a bounded daily French 5x5 portfolio panel as decimal returns."""

    if weighting not in {"value", "equal"}:
        raise ValidationError("weighting must be 'value' or 'equal'")
    start_date = pd.Timestamp(start, tz="UTC")
    end_date = pd.Timestamp(end, tz="UTC")
    if start_date >= end_date:
        raise ValidationError("French data start must precede end")
    text, local_sha256 = _source_text(Path(path))
    marker = f"Average {'Value' if weighting == 'value' else 'Equal'} Weighted Returns -- Daily"
    rows = _parse_section(text.splitlines(), marker)
    wide = pd.DataFrame(rows, columns=["timestamp", *PORTFOLIO_NAMES])
    wide["timestamp"] = pd.to_datetime(wide["timestamp"], format="%Y%m%d", utc=True)
    if wide["timestamp"].duplicated().any():
        raise ValidationError("Kenneth French daily section contains duplicate dates")
    wide = wide[(wide["timestamp"] >= start_date) & (wide["timestamp"] <= end_date)].copy()
    if wide.empty:
        raise ValidationError("French data selection contains no observations")
    for name in PORTFOLIO_NAMES:
        raw_values = wide[name].astype(str)
        values = pd.to_numeric(raw_values, errors="coerce")
        if values.isna().any():
            raise ValidationError(f"Kenneth French column {name} contains malformed values")
        missing_mask = values.isin((-99.99, -999.0))
        wide[name] = values.mask(missing_mask) / 100.0
    missing = int(wide[list(PORTFOLIO_NAMES)].isna().sum().sum())
    long = wide.melt(id_vars=["timestamp"], var_name="symbol", value_name="asset_return")
    long = long.dropna(subset=["asset_return"]).sort_values(["symbol", "timestamp"], kind="stable")
    long = long.reset_index(drop=True)
    counts = long.groupby("symbol", sort=True).size()
    selected_data_sha256 = hashlib.sha256(
        long.to_csv(index=False, float_format="%.12g", lineterminator="\n").encode("utf-8")
    ).hexdigest()
    manifest = ReturnDatasetManifest(
        source="Kenneth French Data Library",
        source_url=source_url,
        local_file_sha256=local_sha256,
        selected_data_sha256=selected_data_sha256,
        retrieved_at=datetime.now(UTC).isoformat(),
        weighting=weighting,
        units="daily simple returns in decimal form; source values are percent",
        asset_count=int(long["symbol"].nunique()),
        observation_count=len(long),
        total_observation_slots=len(wide) * len(PORTFOLIO_NAMES),
        missing_observation_count=missing,
        min_observations_per_asset=int(counts.min()),
        max_observations_per_asset=int(counts.max()),
        start=long["timestamp"].min().date().isoformat(),
        end=long["timestamp"].max().date().isoformat(),
        license_note=(
            "Provider permits academic-style summaries, charts, and figures but forbids "
            "redistribution of the data; raw files remain user-held and are not committed."
        ),
    )
    long.attrs["manifest"] = manifest.to_dict()
    if not np.isfinite(long["asset_return"].to_numpy(dtype=float)).all():
        raise ValidationError("French returns must be finite after missing-value handling")
    return long, manifest


def save_manifest(manifest: ReturnDatasetManifest, path: str | Path) -> None:
    Path(path).write_text(json.dumps(manifest.to_dict(), indent=2, sort_keys=True) + "\n")
