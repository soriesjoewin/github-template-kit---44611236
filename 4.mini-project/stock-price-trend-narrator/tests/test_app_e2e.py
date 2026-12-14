"""End-to-end and edge-case tests across pandas logic, AI guardrails, and Streamlit UI."""

from __future__ import annotations

from datetime import date
import io
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.ai_narrator import generate_trend_narrative, load_prompt  # noqa: E402
from src.data_handler import (  # noqa: E402
    DataValidationError,
    add_technical_metrics,
    compute_period_summary,
    filter_symbol_range,
    load_and_validate_csv,
)


class TestAppEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_df = load_and_validate_csv(PROJECT_ROOT / "data" / "stock_prices.csv")
        cls.enriched_df = add_technical_metrics(cls.raw_df)

    def test_negative_price_and_volume_rejected(self) -> None:
        bad_price = io.StringIO(
            "date,symbol,open,high,low,close,volume\n"
            "2025-01-02,ALPH,100,105,99,-10,1000\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_csv(bad_price)

        bad_vol = io.StringIO(
            "date,symbol,open,high,low,close,volume\n"
            "2025-01-02,ALPH,100,105,99,102,-5\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_csv(bad_vol)

    def test_inverted_date_range_raises_validation_error(self) -> None:
        with self.assertRaises(DataValidationError):
            filter_symbol_range(
                self.enriched_df, "ALPH", date(2025, 6, 1), date(2025, 5, 1)
            )

    def test_early_january_range_has_null_ma20(self) -> None:
        jan_df = filter_symbol_range(
            self.enriched_df, "ALPH", date(2025, 1, 1), date(2025, 1, 15)
        )
        summary = compute_period_summary(
            jan_df, "ALPH", date(2025, 1, 1), date(2025, 1, 15)
        )
        self.assertGreater(summary["trading_days"], 0)
        self.assertIsNone(summary["latest_ma_20"])

    def test_missing_api_key_returns_clear_error(self) -> None:
        jan_df = filter_symbol_range(
            self.enriched_df, "ALPH", date(2025, 2, 1), date(2025, 3, 1)
        )
        summary = compute_period_summary(
            jan_df, "ALPH", date(2025, 2, 1), date(2025, 3, 1)
        )
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            with patch("src.ai_narrator.get_groq_api_key", return_value=None):
                res = generate_trend_narrative(summary)
        self.assertFalse(res.ok)
        self.assertIn("GROQ_API_KEY", res.error)

    def test_v2_prompt_includes_verbatim_and_null_ma_guidance(self) -> None:
        prompt_text = load_prompt("trend_narrative.txt")
        self.assertIn("verbatim", prompt_text.lower())
        self.assertIn("latest_ma_20 is null", prompt_text.lower())

    def test_streamlit_ui_weekend_range_shows_warning(self) -> None:
        at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
        at.run()
        at.sidebar.date_input[0].set_value(date(2025, 7, 12))
        at.sidebar.date_input[1].set_value(date(2025, 7, 13))
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertTrue(
            any("No trading days found" in w.value for w in at.warning),
            "Expected empty trading-day warning for weekend range",
        )

    def test_streamlit_ui_nova_split_shows_split_warning(self) -> None:
        at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
        at.run()
        at.sidebar.selectbox[0].set_value("NOVA")
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertTrue(
            any("2025-07-15" in w.value for w in at.warning),
            "Expected stock-split warning banner for NOVA on 2025-07-15",
        )


if __name__ == "__main__":
    unittest.main()
