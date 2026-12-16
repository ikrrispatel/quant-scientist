"""Create a deterministic synthetic OHLCV fixture; never presented as market data."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def make_fixture() -> pd.DataFrame:
    rng = np.random.default_rng(42)
    dates = pd.bdate_range("2018-01-01", periods=320, tz="UTC")
    records: list[dict[str, object]] = []
    for symbol_index, symbol in enumerate(("AAA", "BBB", "CCC")):
        previous_close = 100.0 + symbol_index * 20.0
        for timestamp in dates:
            open_price = previous_close * (1.0 + rng.normal(0.0001, 0.002))
            close_price = open_price * (1.0 + rng.normal(0.0003, 0.008))
            high = max(open_price, close_price) * (1.0 + abs(rng.normal(0.0, 0.001)))
            low = min(open_price, close_price) * (1.0 - abs(rng.normal(0.0, 0.001)))
            records.append(
                {
                    "timestamp": timestamp,
                    "symbol": symbol,
                    "open": open_price,
                    "high": high,
                    "low": low,
                    "close": close_price,
                    "volume": 1_000_000.0 + abs(rng.normal(0.0, 100_000.0)),
                }
            )
            previous_close = close_price
    return pd.DataFrame.from_records(records)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    make_fixture().to_csv(args.output, index=False)
    print(f"wrote deterministic synthetic fixture: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
