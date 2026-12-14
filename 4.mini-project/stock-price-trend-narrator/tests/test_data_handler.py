"""Unit tests for CSV validation, pandas metrics, and edge cases."""

from __future__ import annotations

from datetime import date
import io
from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.data_handler import (  # noqa: E402
    DataValidationError,
    add_technical_metrics,
    compute_period_summary,
    filter_symbol_range,
    load_and_validate_csv,
    summary_to_dataframe,
)


class TestDataHandler(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sample_csv = PROJECT_ROOT / "data" / "stock_prices.csv"
        cls.raw_df = load_and_validate_csv(cls.sample_csv)
        cls.enriched_df = add_technical_metrics(cls.raw_df)

    def test_sample_csv_loads_with_min_rows(self) -> None:
        self.assertGreaterEqual(len(self.raw_df), 250)
        self.assertEqual(set(self.raw_df["symbol"].unique()), {"ALPH", "VOLT", "NOVA"})

    def test_empty_csv_raises_validation_error(self) -> None:
        with self.assertRaises(DataValidationError):
            load_and_validate_csv(io.StringIO(""))

    def test_missing_columns_raises_validation_error(self) -> None:
        bad_csv = io.StringIO("date,symbol,close\n2025-01-02,ALPH,120.5\n")
        with self.assertRaises(DataValidationError) as ctx:
            load_and_validate_csv(bad_csv)
        self.assertIn("Missing required column", str(ctx.exception))

    def test_bad_date_raises_validation_error(self) -> None:
        bad_csv = io.StringIO(
            "date,symbol,open,high,low,close,volume\n"
            "not-a-date,ALPH,100,105,99,102,1000\n"
        )
        with self.assertRaises(DataValidationError) as ctx:
            load_and_validate_csv(bad_csv)
        self.assertIn("date", str(ctx.exception))

    def test_weekend_range_returns_zero_trading_days(self) -> None:
        weekend_df = filter_symbol_range(
            self.enriched_df, "ALPH", date(2025, 7, 12), date(2025, 7, 13)
        )
        summary = compute_period_summary(
            weekend_df, "ALPH", date(2025, 7, 12), date(2025, 7, 13)
        )
        self.assertTrue(weekend_df.empty)
        self.assertEqual(summary["trading_days"], 0)

    def test_stock_split_edge_case_detected(self) -> None:
        nova_july = filter_symbol_range(
            self.enriched_df, "NOVA", date(2025, 7, 1), date(2025, 7, 31)
        )
        summary = compute_period_summary(
            nova_july, "NOVA", date(2025, 7, 1), date(2025, 7, 31)
        )
        self.assertEqual(len(summary["split_events"]), 1)
        self.assertEqual(summary["split_events"][0]["date"], "2025-07-15")
        self.assertLessEqual(summary["split_events"][0]["daily_return_pct"], -40.0)

    def test_summary_to_dataframe_formats_two_symbols(self) -> None:
        s1 = compute_period_summary(
            filter_symbol_range(self.enriched_df, "ALPH", date(2025, 3, 1), date(2025, 6, 30)),
            "ALPH",
            date(2025, 3, 1),
            date(2025, 6, 30),
        )
        s2 = compute_period_summary(
            filter_symbol_range(self.enriched_df, "VOLT", date(2025, 3, 1), date(2025, 6, 30)),
            "VOLT",
            date(2025, 3, 1),
            date(2025, 6, 30),
        )
        table = summary_to_dataframe([s1, s2])
        self.assertEqual(len(table), 2)
        self.assertIsNotNone(s1["latest_ma_20"])
        self.assertGreater(s1["annualized_volatility_pct"], 0)


if __name__ == "__main__":
    unittest.main()
