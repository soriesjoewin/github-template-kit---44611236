"""Unit tests for prompt loading, advice-word scanning, and Groq error handling."""

from __future__ import annotations

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.ai_narrator import (  # noqa: E402
    compare_two_symbols,
    explain_technical_terms,
    generate_trend_narrative,
    load_prompt,
    scan_for_advice,
)


def _fake_client(content: str | None = None, exc: Exception | None = None):
    def _create(**_kwargs):
        if exc is not None:
            raise exc
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
        )

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=_create)))


SAMPLE_SUMMARY = {
    "symbol": "ALPH",
    "start_date": "2025-02-03",
    "end_date": "2025-05-30",
    "trading_days": 85,
    "start_close": 122.10,
    "end_close": 135.40,
    "period_return_pct": 10.89,
    "period_high": 138.00,
    "period_low": 119.50,
    "avg_close": 128.45,
    "latest_ma_20": 133.10,
    "daily_volatility_pct": 1.38,
    "annualized_volatility_pct": 21.91,
    "total_volume": 102_000_000,
    "avg_volume": 1_200_000,
    "top_gains": [{"date": "2025-03-14", "daily_return_pct": 3.45, "close": 129.10}],
    "top_drops": [{"date": "2025-04-08", "daily_return_pct": -2.80, "close": 124.20}],
    "split_events": [],
}


class TestAINarrator(unittest.TestCase):
    def test_prompt_files_exist_and_non_empty(self) -> None:
        for name in (
            "system_guardrail.txt",
            "trend_narrative.txt",
            "explain_terms.txt",
            "compare_symbols.txt",
        ):
            content = load_prompt(name)
            self.assertTrue(content.strip(), f"{name} should not be empty")

    def test_scan_for_advice_catches_forbidden_words(self) -> None:
        self.assertEqual(scan_for_advice("This stock rose 10.89% historically."), [])
        self.assertIn("buy", scan_for_advice("You should Buy now."))
        self.assertIn("sell", scan_for_advice("Consider selling shares."))
        self.assertIn("target", scan_for_advice("Price target is 150."))
        self.assertIn("will rise", scan_for_advice("The price will rise next month."))
        self.assertIn("hold", scan_for_advice("Analysts say hold steady."))

    def test_generate_trend_narrative_blocks_advice_output(self) -> None:
        client = _fake_client(content="ALPH rose 10.89%, so you should buy before it hits target.")
        result = generate_trend_narrative(SAMPLE_SUMMARY, client=client)
        self.assertFalse(result.ok)
        self.assertTrue(result.blocked)
        self.assertIn("buy", result.matched_terms)
        self.assertIn("target", result.matched_terms)

    def test_generate_trend_narrative_accepts_safe_output(self) -> None:
        safe_text = (
            "From 2025-02-03 to 2025-05-30, ALPH moved from 122.10 to 135.40 (+10.89%)."
        )
        result = generate_trend_narrative(SAMPLE_SUMMARY, client=_fake_client(content=safe_text))
        self.assertTrue(result.ok)
        self.assertFalse(result.blocked)
        self.assertEqual(result.text, safe_text)

    def test_empty_response_and_api_error_handled_cleanly(self) -> None:
        empty_res = explain_technical_terms(SAMPLE_SUMMARY, client=_fake_client(content="   "))
        self.assertFalse(empty_res.ok)
        self.assertIn("empty response", empty_res.error.lower())

        err_res = compare_two_symbols(
            SAMPLE_SUMMARY,
            {**SAMPLE_SUMMARY, "symbol": "VOLT"},
            client=_fake_client(exc=RuntimeError("429 rate limit")),
        )
        self.assertFalse(err_res.ok)
        self.assertIn("429 rate limit", err_res.error)


if __name__ == "__main__":
    unittest.main()
