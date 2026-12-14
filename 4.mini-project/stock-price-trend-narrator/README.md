# Stock Price Trend Narrator (AI-48)

An educational Streamlit application that visualizes historical stock price data with `pandas` and `plotly`, and narrates historical trends, technical terms, and two-symbol comparisons in plain language using the **Groq API**—strictly without giving investment advice or price predictions.

> **Disclaimer:** **For learning only, not investment advice.**

---

## 1. Problem & Dataset Source

- **Problem:** Beginner learners looking at OHLCV stock tables often struggle to connect raw price numbers with concepts like daily returns, 20-day moving averages, volatility, and abnormal single-day moves (such as unadjusted stock splits).
- **Dataset Source (`data/stock_prices.csv`):** Deterministically generated synthetic dataset (`scripts/generate_sample_data.py`, `seed=42`) containing **783 rows** across 2025 weekday trading sessions (261 rows each for `ALPH`, `VOLT`, and `NOVA`), including a simulated 2-for-1 stock split (`~50%` drop) on `NOVA` at `2025-07-15`.
- **Required Columns:** `date`, `symbol`, `open`, `high`, `low`, `close`, `volume` (minimum 250 rows; users can also upload any public CSV matching these columns).

---

## 2. Architecture & AI Workflow

```mermaid
flowchart LR
    CSV["CSV Upload or data/stock_prices.csv"] --> VAL["Schema & Type Validator (src/data_handler.py)"]
    VAL -->|Valid| PD["Pandas Analytics (Returns, 20d MA, Volatility, Top Moves, Split Flag)"]
    PD -->|Chart & Table| VIZ["Plotly Candlestick + MA20 & Stats Table (app.py)"]
    PD -->|Compact Stats JSON Only| PR["Prompt Builder (prompts/*.txt)"]
    PR --> GROQ["Groq API (llama-3.3-70b-versatile)"]
    GROQ --> GUARD["No-Advice Regex Guardrail (scan_for_advice)"]
    GUARD -->|Passed| NAR["Narrative Panel + Learning-Only Notice"]
```

All quantitative work stays in deterministic `pandas` code (`src/data_handler.py`); the LLM never receives raw CSV rows and never computes totals, averages, returns, or volatility.

1. **Validate & Compute (`src/data_handler.py`):** Validates schema/types, computes `daily_return_pct`, `ma_20`, volatility (daily & annualized), top 3 gains/drops, and flags single-day drops `<= -40%` as potential unadjusted stock splits.
2. **Chart & Stats Table (`app.py`):** Renders an interactive Plotly candlestick (or line) chart with the 20-day moving average and a `pandas` statistics table.
3. **Prompt Construction (`prompts/`):**
   - `prompts/system_guardrail.txt` — enforces past-only narration, exact stat fidelity, split caveats, and banned advice words.
   - `prompts/trend_narrative.txt` — plain-language historical trend summary from computed summary JSON.
   - `prompts/explain_terms.txt` — beginner explanation of 20-day moving average and volatility anchored to the symbol's computed values.
   - `prompts/compare_symbols.txt` — objective side-by-side comparison of two symbols over the same date range.
4. **Guardrail Output Filter (`src/ai_narrator.py`):** Scans every Groq response for advice/prediction words (`buy`, `sell`, `hold`, `target`, `will rise`, `will fall`, `predict`, `recommend`) and rejects the output if matched.

---

## 3. Model Name Used

- **Provider:** Groq API (`groq` Python SDK)
- **Model:** `llama-3.3-70b-versatile` (`temperature=0.2`, `max_tokens=700`)

---

## 4. Test Results (Pass / Fail)

Full details are recorded in [`test-log.md`](test-log.md).

- **Automated Suite (`unittest` + Streamlit `AppTest`):** **19 / 19 passed** (`5.053s`) covering:
  - Schema validation (empty CSV, missing columns, bad dates, negative prices/volume, inverted date ranges)
  - Edge case: weekend-only date range with 0 trading days (`2025-07-12` to `2025-07-13`)
  - Edge case: sudden ~50% stock-split drop (`NOVA` on `2025-07-15`)
  - Short early-January window (`latest_ma_20` is `None` when `< 20` trading days exist)
  - Two-symbol comparison table formatting (`ALPH` vs `VOLT`)
  - Advice-word rejection (`buy`, `sell`, `hold`, `target`, `will rise`), empty AI response handling, missing `GROQ_API_KEY` message, and simulated Groq API error handling (mocked Groq client).
- **Live Groq API Run:** Pending user `GROQ_API_KEY` configuration in `.env` or Streamlit Cloud Secrets.

---

## 5. Improvement & Re-Test

- **Prompt Change (`prompts/trend_narrative.txt`, V1 -> V2):** Added explicit instructions for handling `latest_ma_20: null` on `< 20`-day windows, framing `split_events` as unadjusted split/extreme events rather than normal volatility, copying numbers verbatim for stats-table verification, and repeating banned advice words in the user prompt.
- **Re-Test:** Re-ran the 19-test suite after editing `prompts/trend_narrative.txt` (**19/19 passed**). Prompt construction for `null` MA and verbatim/safety rules is verified; live LLM output quality with V2 should be spot-checked once `GROQ_API_KEY` is added.

---

## 6. Responsible AI Checks

- **Learning-Only Notice:** Persistent `"For learning only, not investment advice."` notice displayed in the app header and beneath generated narratives.
- **No-Advice Enforcement:** Dual protection via `prompts/system_guardrail.txt` + deterministic regex rejection (`scan_for_advice`) in `src/ai_narrator.py`.
- **Stat Verification:** Only `pandas`-computed stats are passed to the LLM and shown right above the AI panel so learners can verify every figure against the Statistics Table.
- **Data & Key Hygiene:** `.env` and `.streamlit/secrets.toml` are git-ignored; `.env.example` contains no secrets; sample dataset is 100% synthetic with no personal or confidential data.

---

## 7. Run Locally & Live App Link

### Local Setup
```bash
cd stock-price-trend-narrator
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Add your GROQ_API_KEY inside .env
streamlit run app.py
```

### Live App Link
- **Streamlit Community Cloud:** *(Add your deployed `https://<your-app>.streamlit.app` URL here after pushing to GitHub and setting `GROQ_API_KEY` in App Secrets.)*
