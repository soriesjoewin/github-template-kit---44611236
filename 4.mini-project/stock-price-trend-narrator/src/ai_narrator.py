"""Groq API narrator, prompt loader, and strict no-advice guardrail for AI-48."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
from typing import Any


MODEL_NAME = "llama-3.3-70b-versatile"
PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

# Critical AI Rule: scan output for advice or price-prediction words and reject if found.
ADVICE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("buy", re.compile(r"\bbuy(?:ing)?\b", re.IGNORECASE)),
    ("sell", re.compile(r"\bsell(?:ing)?\b", re.IGNORECASE)),
    ("hold", re.compile(r"\bhold\b", re.IGNORECASE)),
    ("target", re.compile(r"\btarget(?:s|ing)?\b", re.IGNORECASE)),
    ("will rise", re.compile(r"\bwill\s+rise\b", re.IGNORECASE)),
    ("will fall", re.compile(r"\bwill\s+fall\b", re.IGNORECASE)),
    ("predict", re.compile(r"\bpredict(?:s|ed|ing|ion)?\b", re.IGNORECASE)),
    ("recommend", re.compile(r"\brecommend(?:s|ed|ing|ation)?\b", re.IGNORECASE)),
)


@dataclass
class NarrativeResult:
    """Outcome of a guarded Groq narrative request."""

    text: str = ""
    blocked: bool = False
    matched_terms: list[str] = field(default_factory=list)
    error: str | None = None

    @property
    def ok(self) -> bool:
        return not self.blocked and self.error is None and bool(self.text.strip())


def get_groq_api_key() -> str | None:
    """Read GROQ_API_KEY from Streamlit secrets or local .env / environment."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    env_key = os.getenv("GROQ_API_KEY", "").strip()
    if env_key:
        return env_key

    try:
        import streamlit as st

        secret_val = st.secrets.get("GROQ_API_KEY", "")
        if isinstance(secret_val, str) and secret_val.strip():
            return secret_val.strip()
    except Exception:
        # Outside Streamlit runtime or secrets.toml not configured
        pass

    return None


def load_prompt(filename: str) -> str:
    """Load a prompt template from the prompts/ directory."""
    path = PROMPTS_DIR / filename
    return path.read_text(encoding="utf-8")


def scan_for_advice(text: str) -> list[str]:
    """Return any prohibited advice or price-prediction words found in text."""
    if not text:
        return []
    matched: list[str] = []
    for label, pattern in ADVICE_PATTERNS:
        if pattern.search(text):
            matched.append(label)
    return matched


def _call_groq_guarded(
    user_prompt: str,
    client: Any | None = None,
    temperature: float = 0.2,
) -> NarrativeResult:
    """Call Groq chat completions and enforce empty/error/advice guardrails."""
    if client is None:
        api_key = get_groq_api_key()
        if not api_key:
            return NarrativeResult(
                error=(
                    "Missing GROQ_API_KEY. Add it to your local .env file or "
                    "Streamlit Community Cloud App Secrets."
                )
            )
        try:
            from groq import Groq

            client = Groq(api_key=api_key)
        except ImportError:
            return NarrativeResult(
                error="The 'groq' package is not installed. Run: pip install -r requirements.txt"
            )
        except Exception as exc:
            return NarrativeResult(error=f"Could not initialize Groq client: {exc}")

    system_prompt = load_prompt("system_guardrail.txt")
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            temperature=temperature,
            max_tokens=700,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
    except Exception as exc:
        return NarrativeResult(error=f"Groq API request failed: {exc}")

    choices = getattr(response, "choices", None) or []
    content = ""
    if choices:
        message = getattr(choices[0], "message", None)
        content = (getattr(message, "content", None) or "").strip()

    if not content:
        return NarrativeResult(error="The AI model returned an empty response. Please try again.")

    matched_terms = scan_for_advice(content)
    if matched_terms:
        return NarrativeResult(
            text="",
            blocked=True,
            matched_terms=matched_terms,
            error=(
                "AI output was rejected by the Responsible AI guardrail because it "
                f"contained prohibited advice/prediction term(s): {', '.join(matched_terms)}."
            ),
        )

    return NarrativeResult(text=content)


def generate_trend_narrative(
    summary: dict[str, Any],
    client: Any | None = None,
) -> NarrativeResult:
    """Generate a plain-language trend narrative for one symbol summary."""
    if summary.get("trading_days", 0) == 0:
        return NarrativeResult(
            error="No trading days found in the selected date range; cannot generate narrative."
        )
    template = load_prompt("trend_narrative.txt")
    prompt = template.format(summary_json=json.dumps(summary, indent=2))
    return _call_groq_guarded(prompt, client=client)


def explain_technical_terms(
    summary: dict[str, Any],
    client: Any | None = None,
) -> NarrativeResult:
    """Explain moving average and volatility simply using the symbol's stats."""
    if summary.get("trading_days", 0) == 0:
        return NarrativeResult(
            error="No trading days found in the selected date range; cannot explain terms."
        )
    template = load_prompt("explain_terms.txt")
    latest_ma = summary.get("latest_ma_20")
    prompt = template.format(
        symbol=summary["symbol"],
        latest_ma_20=latest_ma if latest_ma is not None else "null",
        end_close=summary["end_close"],
        daily_volatility_pct=summary["daily_volatility_pct"],
        annualized_volatility_pct=summary["annualized_volatility_pct"],
        summary_json=json.dumps(summary, indent=2),
    )
    return _call_groq_guarded(prompt, client=client)


def compare_two_symbols(
    summary_one: dict[str, Any],
    summary_two: dict[str, Any],
    client: Any | None = None,
) -> NarrativeResult:
    """Compare two symbols over the same period using only their computed summaries."""
    if summary_one.get("trading_days", 0) == 0 or summary_two.get("trading_days", 0) == 0:
        return NarrativeResult(
            error="Both symbols must have at least one trading day in the selected range."
        )
    template = load_prompt("compare_symbols.txt")
    prompt = template.format(
        summary_one_json=json.dumps(summary_one, indent=2),
        summary_two_json=json.dumps(summary_two, indent=2),
    )
    return _call_groq_guarded(prompt, client=client)
