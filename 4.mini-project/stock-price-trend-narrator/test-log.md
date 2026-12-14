# Test Log — AI-48: Stock Price Trend Narrator

**Test Date:** 2026-12-14  
**Environment:** Python 3.14 (`.venv`), `streamlit 1.68.0`, `pandas 3.1.2`, `plotly 7.2.0`, `groq 1.7.0`  
**Automated Command:** `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`

> **Honest Scope Note:** All 19 automated unit, edge-case, and Streamlit `AppTest` UI checks below ran and passed after the final code/prompt edit. Groq LLM responses inside `test_ai_narrator.py` used mocked client responses because no `GROQ_API_KEY` was configured in `.env` in this workspace; live Groq API inference should be verified after adding your key.

---

## Test Cases (14+ Scenarios Covered Across 19 Automated Assertions)

| ID | Test Input / Scenario | Expected Behavior | Status | Source |
| :--- | :--- | :--- | :--- | :--- |
| **T01** | Load bundled `data/stock_prices.csv` | >= 250 rows (783 rows across `ALPH`, `VOLT`, `NOVA`), all 7 required columns valid | **PASS** | `test_sample_csv_loads_with_min_rows` |
| **T02** | Upload empty CSV (`""`) | Raises `DataValidationError` with clear empty-file message | **PASS** | `test_empty_csv_raises_validation_error` |
| **T03** | Upload CSV missing required columns (`date,symbol,close` only) | Raises `DataValidationError` naming missing columns | **PASS** | `test_missing_columns_raises_validation_error` |
| **T04** | Upload CSV with unparseable date (`not-a-date`) | Raises `DataValidationError` flagging invalid `date` value(s) | **PASS** | `test_bad_date_raises_validation_error` |
| **T05** | Upload CSV with negative price (`-10`) or negative volume (`-5`) | Raises `DataValidationError` rejecting invalid OHLCV numbers | **PASS** | `test_negative_price_and_volume_rejected` |
| **T06** | Inverted date range (`2025-06-01` to `2025-05-01`) | Raises `DataValidationError` ("Start date cannot be after end date") | **PASS** | `test_inverted_date_range_raises_validation_error` |
| **T07** | **Edge Case:** Weekend-only date range (`2025-07-12` to `2025-07-13`) | `trading_days == 0`; Streamlit UI displays empty-range warning without crashing | **PASS** | `test_weekend_range_returns_zero_trading_days`, `test_streamlit_ui_weekend_range_shows_warning` |
| **T08** | **Edge Case:** Stock split (~50% drop on `NOVA` at `2025-07-15`) | `split_events` records `2025-07-15` (`<= -40%`); Streamlit UI shows split warning banner | **PASS** | `test_stock_split_edge_case_detected`, `test_streamlit_ui_nova_split_shows_split_warning` |
| **T09** | Early January range (`2025-01-01` to `2025-01-15`) with `< 20` prior days | `latest_ma_20` is `None` (`null` in JSON) instead of computing a misleading short MA | **PASS** | `test_early_january_range_has_null_ma20` |
| **T10** | Two-symbol comparison table (`ALPH` vs `VOLT`, `2025-03-01` to `2025-06-30`) | Produces 2-row comparison DataFrame with `latest_ma_20` and `annualized_volatility_pct` | **PASS** | `test_summary_to_dataframe_formats_two_symbols` |
| **T11** | Advice-word guardrail scanner (`buy`, `sell`, `target`, `will rise`, `hold`) | Detects every prohibited word/phrase case-insensitively and blocks mocked LLM output | **PASS** | `test_scan_for_advice_catches_forbidden_words`, `test_generate_trend_narrative_blocks_advice_output` |
| **T12** | Safe descriptive narrative (mocked Groq client) | Passes guardrail (`result.ok == True`) and preserves exact pandas stats | **PASS** | `test_generate_trend_narrative_accepts_safe_output` |
| **T13** | Empty LLM response & Groq API `429 rate limit` exception | Returns structured `NarrativeResult` error message cleanly without UI crash | **PASS** | `test_empty_response_and_api_error_handled_cleanly` |
| **T14** | Missing `GROQ_API_KEY` | Returns clear setup error instructing user to set `.env` or App Secrets | **PASS** | `test_missing_api_key_returns_clear_error` |

---

## Prompt Improvement & Re-Test (1 Iteration)

### Change Made (`prompts/trend_narrative.txt`: V1 -> V2)
- **V1 Limitation:** V1 only wrote `(if available)` for `latest_ma_20` and did not explicitly instruct the model to explain why `latest_ma_20` is `null` on short early-period windows (e.g., `2025-01-01` to `2025-01-15`), nor did it reinforce verbatim stat matching and banned advice words directly inside the user prompt.
- **V2 Change:** Updated `prompts/trend_narrative.txt` to:
  1. Explicitly instruct: *"if latest_ma_20 is null, state that fewer than 20 trading days of prior history exist to form a 20-day moving average."*
  2. Explicitly instruct: *"explain [split_events] as an unadjusted split/extreme single-day event rather than typical trading volatility."*
  3. Add a verbatim number check and repeat the no-advice word ban (`"buy"`, `"sell"`, `"hold"`, `"target"`, `"will rise"`, `"predict"`).

### Re-Test & Honest Assessment
- **Re-test Run:** Re-ran `python -m unittest discover -s tests -v` after updating `prompts/trend_narrative.txt` -> **19/19 tests passed in 5.053s** (including `test_v2_prompt_includes_verbatim_and_null_ma_guidance`).
- **Did it help?**
  - **What is verified:** The V2 prompt now deterministically passes explicit `null` MA context, split-event framing, and verbatim-number instructions whenever constructed, preventing ambiguity for edge-case windows (`T08`, `T09`).
  - **What remains unverified without a live API key:** Because `GROQ_API_KEY` was not set in this offline/sandboxed check, live `llama-3.3-70b-versatile` prose quality before vs. after V2 could not be directly observed yet and should be checked once you add your API key.
