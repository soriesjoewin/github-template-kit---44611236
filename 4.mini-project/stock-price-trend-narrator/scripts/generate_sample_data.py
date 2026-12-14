"""Generate a deterministic synthetic stock_prices.csv dataset for AI-48.

Produces 1 year of weekday trading data (~261 trading days) for 3 synthetic
symbols (ALPH, VOLT, NOVA), totaling >750 rows and including a simulated
2-for-1 stock split (sudden ~50% drop) on NOVA for edge-case testing.
"""

from __future__ import annotations

import csv
from datetime import date, timedelta
from pathlib import Path
import random


OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "stock_prices.csv"

SYMBOLS = {
    # Steady upward trend, moderate volatility
    "ALPH": {"start_price": 120.0, "drift": 0.0008, "volatility": 0.014, "base_volume": 1_200_000},
    # Sideways / volatile swing profile
    "VOLT": {"start_price": 85.0, "drift": 0.0002, "volatility": 0.028, "base_volume": 2_400_000},
    # Growth profile with a simulated 2-for-1 split (~50% drop) mid-year
    "NOVA": {"start_price": 210.0, "drift": 0.0010, "volatility": 0.018, "base_volume": 950_000},
}


def iter_weekdays(start: date, end: date) -> list[date]:
    """Return all Monday-Friday dates between start and end inclusive."""
    days: list[date] = []
    current = start
    while current <= end:
        if current.weekday() < 5:
            days.append(current)
        current += timedelta(days=1)
    return days


def generate_rows(seed: int = 42) -> list[dict[str, str | float | int]]:
    """Generate synthetic OHLCV rows for all configured symbols."""
    rng = random.Random(seed)
    trading_days = iter_weekdays(date(2025, 1, 1), date(2025, 12, 31))
    split_date = date(2025, 7, 15)  # Simulated 2-for-1 stock split for NOVA

    rows: list[dict[str, str | float | int]] = []
    for symbol, cfg in SYMBOLS.items():
        price = float(cfg["start_price"])
        for trading_day in trading_days:
            if symbol == "NOVA" and trading_day == split_date:
                # Simulate an unadjusted 2-for-1 split (~50% drop overnight)
                open_price = round(price * 0.50, 2)
                daily_move = rng.gauss(0.001, cfg["volatility"] * 0.6)
                close_price = round(open_price * (1 + daily_move), 2)
                volume_multiplier = 2.6
            else:
                gap = rng.gauss(0.0, cfg["volatility"] * 0.25)
                open_price = round(max(1.0, price * (1 + gap)), 2)
                daily_move = rng.gauss(cfg["drift"], cfg["volatility"])
                close_price = round(max(1.0, open_price * (1 + daily_move)), 2)
                volume_multiplier = 1.0 + min(1.5, abs(daily_move) * 25)

            intraday_spread = abs(rng.gauss(0.006, 0.004))
            high_price = round(max(open_price, close_price) * (1 + intraday_spread), 2)
            low_price = round(max(0.5, min(open_price, close_price) * (1 - intraday_spread)), 2)
            volume = int(cfg["base_volume"] * volume_multiplier * rng.uniform(0.8, 1.25))

            rows.append(
                {
                    "date": trading_day.isoformat(),
                    "symbol": symbol,
                    "open": open_price,
                    "high": high_price,
                    "low": low_price,
                    "close": close_price,
                    "volume": volume,
                }
            )
            price = close_price

    rows.sort(key=lambda r: (str(r["date"]), str(r["symbol"])))
    return rows


def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows = generate_rows()
    fieldnames = ["date", "symbol", "open", "high", "low", "close", "volume"]
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to data/{OUTPUT_PATH.name}")


if __name__ == "__main__":
    main()
