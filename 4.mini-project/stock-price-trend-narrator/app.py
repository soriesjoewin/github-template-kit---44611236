"""Streamlit UI for AI-48: Stock Price Trend Narrator."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.ai_narrator import (
    MODEL_NAME,
    NarrativeResult,
    compare_two_symbols,
    explain_technical_terms,
    generate_trend_narrative,
)
from src.data_handler import (
    DataValidationError,
    add_technical_metrics,
    compute_period_summary,
    filter_symbol_range,
    load_and_validate_csv,
    summary_to_dataframe,
)


SAMPLE_CSV_PATH = Path(__file__).resolve().parent / "data" / "stock_prices.csv"


def build_price_chart(
    filtered_df: pd.DataFrame,
    symbol: str,
    chart_type: str = "Candlestick",
) -> go.Figure:
    """Create a Plotly candlestick or line chart overlaid with the 20-day moving average."""
    fig = go.Figure()

    if chart_type == "Candlestick":
        fig.add_trace(
            go.Candlestick(
                x=filtered_df["date"],
                open=filtered_df["open"],
                high=filtered_df["high"],
                low=filtered_df["low"],
                close=filtered_df["close"],
                name=f"{symbol} OHLC",
            )
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=filtered_df["date"],
                y=filtered_df["close"],
                mode="lines",
                name=f"{symbol} Close",
                line={"width": 2},
            )
        )

    ma_df = filtered_df.dropna(subset=["ma_20"])
    if not ma_df.empty:
        fig.add_trace(
            go.Scatter(
                x=ma_df["date"],
                y=ma_df["ma_20"],
                mode="lines",
                name="20-Day Moving Average",
                line={"color": "#ff9f1c", "width": 2, "dash": "dash"},
            )
        )

    fig.update_layout(
        title=f"{symbol} Historical Price & 20-Day Moving Average",
        xaxis_title="Trading Date",
        yaxis_title="Price",
        xaxis_rangeslider_visible=False,
        height=460,
        margin={"l": 20, "r": 20, "t": 50, "b": 20},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
    )
    return fig


def build_comparison_chart(
    df_one: pd.DataFrame,
    symbol_one: str,
    df_two: pd.DataFrame,
    symbol_two: str,
) -> go.Figure:
    """Plot cumulative percentage change from period start for two symbols."""
    fig = go.Figure()
    for df_sym, sym in ((df_one, symbol_one), (df_two, symbol_two)):
        if df_sym.empty:
            continue
        base_close = float(df_sym["close"].iloc[0])
        pct_from_start = ((df_sym["close"] - base_close) / base_close) * 100.0
        fig.add_trace(
            go.Scatter(
                x=df_sym["date"],
                y=pct_from_start,
                mode="lines",
                name=f"{sym} (% from start)",
                line={"width": 2},
            )
        )

    fig.update_layout(
        title=f"Normalized Performance Comparison: {symbol_one} vs {symbol_two}",
        xaxis_title="Trading Date",
        yaxis_title="Change Since Period Start (%)",
        height=380,
        margin={"l": 20, "r": 20, "t": 50, "b": 20},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
    )
    return fig


def render_ai_result(result: NarrativeResult) -> None:
    """Display an AI narrative result, guardrail rejection, or API error clearly."""
    if result.blocked:
        st.warning(result.error or "AI output was blocked by the no-advice guardrail.")
        return
    if result.error:
        st.error(result.error)
        return
    st.markdown(result.text)
    st.caption(
        f"For learning only, not investment advice. Verify all figures against the Statistics Table above. "
        f"(Model: `{MODEL_NAME}`)"
    )


def render_biggest_moves(summary: dict[str, Any]) -> None:
    """Display top single-day gains and drops computed by pandas."""
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Top Single-Day Gains**")
        gains = summary.get("top_gains", [])
        if gains:
            st.dataframe(pd.DataFrame(gains), width="stretch", hide_index=True)
        else:
            st.info("No positive daily moves in this range.")
    with col2:
        st.markdown("**Top Single-Day Drops**")
        drops = summary.get("top_drops", [])
        if drops:
            st.dataframe(pd.DataFrame(drops), width="stretch", hide_index=True)
        else:
            st.info("No negative daily moves in this range.")


def main() -> None:
    st.set_page_config(page_title="Stock Price Trend Narrator", layout="wide")
    st.title("Stock Price Trend Narrator")
    st.info(
        "**For learning only, not investment advice.** This app explains historical stock price "
        "trends and technical concepts in plain language without giving buy, sell, hold, or "
        "price-target predictions. Upload only public or synthetic market data—never personal or confidential files."
    )

    # Sidebar: Dataset & Controls
    st.sidebar.header("1. Dataset")
    uploaded_file = st.sidebar.file_uploader(
        "Upload daily stock CSV",
        type=["csv"],
        help="Required columns: date, symbol, open, high, low, close, volume",
    )
    use_sample = st.sidebar.checkbox(
        "Use bundled sample dataset (when no file uploaded)",
        value=True,
    )

    if uploaded_file is not None:
        data_source: Any = uploaded_file
        source_label = f"Uploaded file: `{uploaded_file.name}`"
    elif use_sample:
        if not SAMPLE_CSV_PATH.exists():
            st.error("Sample dataset not found at `data/stock_prices.csv`.")
            st.stop()
        data_source = SAMPLE_CSV_PATH
        source_label = "Bundled sample dataset: `data/stock_prices.csv`"
    else:
        st.warning("Upload a CSV file or enable the bundled sample dataset in the sidebar to begin.")
        st.stop()

    try:
        raw_df = load_and_validate_csv(data_source)
        enriched_df = add_technical_metrics(raw_df)
    except DataValidationError as exc:
        st.error(f"Dataset validation error: {exc}")
        st.stop()

    st.caption(f"{source_label} | {len(raw_df):,} validated rows")
    with st.expander("Preview Validated CSV Data", expanded=False):
        st.dataframe(raw_df.head(100), width="stretch", hide_index=True)

    # Sidebar: Symbol & Date Filters
    symbols = sorted(enriched_df["symbol"].unique().tolist())
    min_date: date = enriched_df["date"].min()
    max_date: date = enriched_df["date"].max()

    st.sidebar.header("2. Analysis Filters")
    selected_symbol = st.sidebar.selectbox("Primary symbol", symbols, index=0)
    start_date = st.sidebar.date_input(
        "Start date", value=min_date, min_value=min_date, max_value=max_date
    )
    end_date = st.sidebar.date_input(
        "End date", value=max_date, min_value=min_date, max_value=max_date
    )
    chart_type = st.sidebar.radio("Chart style", ["Candlestick", "Line"], index=0)

    if start_date > end_date:
        st.error("Start date cannot be after end date. Please adjust the sidebar date range.")
        st.stop()

    filtered_df = filter_symbol_range(enriched_df, selected_symbol, start_date, end_date)
    summary = compute_period_summary(filtered_df, selected_symbol, start_date, end_date)

    if summary["trading_days"] == 0:
        st.warning(
            f"No trading days found for **{selected_symbol}** between **{start_date}** and **{end_date}** "
            "(for example, a weekend or market holiday range). Select a wider date range."
        )
        st.stop()

    if summary["split_events"]:
        split_details = ", ".join(
            f"{ev['date']} ({ev['daily_return_pct']}%)" for ev in summary["split_events"]
        )
        st.warning(
            f"**Possible Stock Split / Extreme Single-Day Drop Detected:** {split_details}. "
            "Unadjusted price data shows a sudden drop of 40% or more, which inflates volatility "
            "and period return calculations."
        )

    # Chart & Statistics Table
    st.plotly_chart(
        build_price_chart(filtered_df, selected_symbol, chart_type=chart_type),
        width="stretch",
    )

    st.subheader("Statistics Table (Computed with Pandas)")
    stats_df = summary_to_dataframe([summary])
    st.dataframe(stats_df, width="stretch", hide_index=True)
    with st.expander("Biggest Single-Day Moves (Top Gains & Drops)", expanded=False):
        render_biggest_moves(summary)

    # AI Narrative Panel
    st.subheader("AI Narrative Panel (Groq API)")
    cache_prefix = f"{source_label}|{selected_symbol}|{start_date}|{end_date}"
    tab_trend, tab_terms, tab_compare = st.tabs(
        ["Trend Narrative", "Explain Technical Terms", "Compare Two Symbols"]
    )

    with tab_trend:
        st.write(
            f"Generate a plain-language historical summary for **{selected_symbol}** "
            f"({summary['start_date']} to {summary['end_date']})."
        )
        trend_key = f"trend|{cache_prefix}"
        if st.button("Generate Trend Narrative", key="btn_trend"):
            with st.spinner("Generating guarded trend narrative..."):
                st.session_state[trend_key] = generate_trend_narrative(summary)

        if trend_key in st.session_state:
            render_ai_result(st.session_state[trend_key])

    with tab_terms:
        st.write(
            f"Get a beginner-friendly explanation of **20-day moving average** and **volatility** "
            f"anchored to **{selected_symbol}**'s statistics."
        )
        terms_key = f"terms|{cache_prefix}"
        if st.button("Explain Technical Terms", key="btn_terms"):
            with st.spinner("Generating simple explanation..."):
                st.session_state[terms_key] = explain_technical_terms(summary)

        if terms_key in st.session_state:
            render_ai_result(st.session_state[terms_key])

    with tab_compare:
        if len(symbols) < 2:
            st.info("Upload a CSV with at least two distinct stock symbols to compare them.")
        else:
            other_symbols = [s for s in symbols if s != selected_symbol]
            second_symbol = st.selectbox(
                "Compare against symbol", other_symbols, index=0, key="compare_symbol"
            )
            filtered_two = filter_symbol_range(enriched_df, second_symbol, start_date, end_date)
            summary_two = compute_period_summary(filtered_two, second_symbol, start_date, end_date)

            if summary_two["trading_days"] == 0:
                st.warning(
                    f"No trading days found for **{second_symbol}** between **{start_date}** and **{end_date}**."
                )
            else:
                st.plotly_chart(
                    build_comparison_chart(filtered_df, selected_symbol, filtered_two, second_symbol),
                    width="stretch",
                )
                st.dataframe(
                    summary_to_dataframe([summary, summary_two]),
                    width="stretch",
                    hide_index=True,
                )
                compare_key = f"compare|{cache_prefix}|{second_symbol}"
                if st.button("Compare Symbols with AI", key="btn_compare"):
                    with st.spinner("Generating comparison narrative..."):
                        st.session_state[compare_key] = compare_two_symbols(summary, summary_two)

                if compare_key in st.session_state:
                    render_ai_result(st.session_state[compare_key])


if __name__ == "__main__":
    main()
