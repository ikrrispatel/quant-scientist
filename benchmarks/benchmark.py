"""Bounded local benchmark for feature construction and backtesting."""

from __future__ import annotations

import argparse
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from quant_scientist.backtest import run_backtest
from quant_scientist.features import build_point_in_time_features


def make_data(rows_per_symbol: int = 5_000, symbols: int = 8) -> pd.DataFrame:
    rng = np.random.default_rng(123)
    dates = pd.bdate_range("2000-01-03", periods=rows_per_symbol, tz="UTC")
    chunks: list[pd.DataFrame] = []
    for index in range(symbols):
        returns = rng.normal(0.0002, 0.01, rows_per_symbol)
        close = 100.0 * np.cumprod(1.0 + returns)
        open_price = close / (1.0 + rng.normal(0.0, 0.002, rows_per_symbol))
        chunks.append(
            pd.DataFrame(
                {
                    "timestamp": dates,
                    "symbol": f"S{index:02d}",
                    "open": open_price,
                    "high": np.maximum(open_price, close) * 1.001,
                    "low": np.minimum(open_price, close) * 0.999,
                    "close": close,
                    "volume": 1_000_000 + rng.integers(0, 100_000, rows_per_symbol),
                }
            )
        )
    return pd.concat(chunks, ignore_index=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("reports/benchmark.md"))
    args = parser.parse_args()
    frame = make_data()
    start = time.perf_counter()
    features = build_point_in_time_features(frame)
    feature_seconds = time.perf_counter() - start
    scored = features.dropna(subset=["momentum_5", "target_return"])[
        ["timestamp", "symbol", "target_return", "momentum_5"]
    ].rename(columns={"momentum_5": "signal"})
    start = time.perf_counter()
    result = run_backtest(scored, transaction_cost_bps=5.0, spread_bps=1.0, slippage_bps=1.0)
    backtest_seconds = time.perf_counter() - start
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "\n".join(
            [
                "# QuantScientist benchmark",
                "",
                f"- Date: {pd.Timestamp.now(tz='UTC').isoformat()}",
                f"- Python: {sys.version.split()[0]}",
                f"- Platform: {platform.platform()}",
                f"- CPU count: {os.cpu_count()}",
                f"- Workload: {len(frame):,} synthetic OHLCV rows across {frame['symbol'].nunique()} symbols",
                f"- Feature construction: {feature_seconds:.6f} seconds",
                f"- Backtest: {backtest_seconds:.6f} seconds",
                f"- Backtest rows: {len(result.returns):,}",
                "",
                "This is a local synthetic benchmark, not a production-scale claim.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
