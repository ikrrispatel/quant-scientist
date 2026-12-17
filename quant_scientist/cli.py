"""Command-line entry point for QuantScientist."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .data import fetch_stooq_to_parquet, load_csv, load_parquet
from .domain import ValidationError, load_spec
from .engine import run_experiment
from .french_data import download_french_archive, load_french_daily_portfolios
from .registry import ExperimentRegistry
from .report import write_report
from .returns_engine import run_return_experiment
from .returns_report import write_return_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qs", description="Reproducible quantitative research")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="validate a JSON research specification")
    validate.add_argument("spec", type=Path)

    run = subparsers.add_parser("run", help="run a chronological experiment")
    run.add_argument("--data", required=True, type=Path, help="CSV or Parquet market data")
    run.add_argument("--spec", required=True, type=Path)
    run.add_argument("--registry", type=Path, default=Path("data/quant_scientist.sqlite3"))
    run.add_argument("--output", type=Path, default=Path("reports/generated/research.md"))
    run.add_argument("--source", default="local")
    run.add_argument("--source-url", default="")
    run.add_argument(
        "--license-note", default="Source terms must be reviewed before redistribution."
    )

    fetch = subparsers.add_parser(
        "fetch-stooq", help="fetch provider data to a user-owned Parquet file"
    )
    fetch.add_argument("--symbol", action="append", required=True)
    fetch.add_argument("--start")
    fetch.add_argument("--end")
    fetch.add_argument("--output", required=True, type=Path)

    fetch_french = subparsers.add_parser(
        "fetch-french", help="download the restricted Kenneth French daily portfolio archive"
    )
    fetch_french.add_argument("--output", required=True, type=Path)

    run_french = subparsers.add_parser(
        "run-french", help="run a return-panel experiment on a local French archive"
    )
    run_french.add_argument("--data", required=True, type=Path, help="French TXT or ZIP archive")
    run_french.add_argument("--spec", required=True, type=Path)
    run_french.add_argument("--registry", type=Path, default=Path("data/quant_scientist.sqlite3"))
    run_french.add_argument("--output", type=Path, default=Path("reports/french-research.md"))
    run_french.add_argument("--start", required=True)
    run_french.add_argument("--end", required=True)
    run_french.add_argument("--weighting", choices=("value", "equal"), default="value")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            spec = load_spec(args.spec)
            print(json.dumps({"valid": True, "spec_hash": spec.config_hash()}, sort_keys=True))
            return 0
        if args.command == "fetch-stooq":
            manifest = fetch_stooq_to_parquet(
                args.symbol, output=args.output, start=args.start, end=args.end
            )
            print(json.dumps(manifest.to_dict(), sort_keys=True))
            return 0
        if args.command == "fetch-french":
            print(json.dumps(download_french_archive(args.output), sort_keys=True))
            return 0
        if args.command == "run-french":
            spec = load_spec(args.spec)
            frame, french_manifest = load_french_daily_portfolios(
                args.data,
                start=args.start,
                end=args.end,
                weighting=args.weighting,
            )
            with ExperimentRegistry(args.registry) as registry:
                result = run_return_experiment(
                    frame,
                    spec,
                    manifest=french_manifest.to_dict(),
                    registry=registry,
                    artifact_dir=args.output.parent / "french-research-artifacts",
                )
            write_return_report(result, args.output)
            print(
                json.dumps(
                    {"experiment_id": result["experiment_id"], "report": str(args.output)},
                    sort_keys=True,
                )
            )
            return 0
        spec = load_spec(args.spec)
        frame = (
            load_parquet(args.data)
            if args.data.suffix.lower() == ".parquet"
            else load_csv(args.data)
        )
        with ExperimentRegistry(args.registry) as registry:
            result = run_experiment(
                frame,
                spec,
                registry=registry,
                source=args.source,
                source_url=args.source_url,
                license_note=args.license_note,
            )
        write_report(result, args.output)
        print(
            json.dumps(
                {"experiment_id": result["experiment_id"], "report": str(args.output)},
                sort_keys=True,
            )
        )
        return 0
    except (ValidationError, OSError, RuntimeError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
