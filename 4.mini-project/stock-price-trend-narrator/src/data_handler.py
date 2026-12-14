"""CSV validation and pandas-based stock analytics for AI-48.

All numeric computations (returns, 20-day moving average, volatility, biggest
moves, totals, and averages) are performed deterministically with pandas.
"""

from __future__ import annotations

from datetime import date
import math
from typing import Any, IO

import pandas as pd


REQUIRED_COLUMNS = ("date", "symbol", "open", "high", "low", "close", "volume")
NUMERIC_COLUMNS = ("open", "high", "low", "close", "volume")
SPLIT_DROP_THRESHOLD_PCT = -40.0
TRADING_DAYS_PER_YEAR = 252


class DataValidationError(ValueError):
    """Raised when an uploaded or loaded CSV fails schema or data validation."""


def load_and_validate_csv(source: str | bytes | IO[Any]) -> pd.DataFrame:
    """Load a stock price CSV and validate required columns and data types.

    Args:
        source: File path or file-like object (e.g., Streamlit UploadedFile).

    Returns:
        Cleaned, chronologically sorted DataFrame with normalized columns.

    Raises:
        DataValidationError: If the file is empty, unreadable, missing columns,
            or contains invalid dates/numeric values.
    """
    try:
        df = pd.read_csv(source)
    except pd.errors.EmptyDataError as exc:
        raise DataValidationError("The uploaded CSV file is empty.") from exc
    except Exception as exc:
        raise DataValidationError(f"Could not read CSV file: {exc}") from exc

    if df.empty:
        raise DataValidationError("The CSV file contains headers but no data rows.")

    df.columns = [str(col).strip().lower() for col in df.columns]
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise DataValidationError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Expected columns: {', '.join(REQUIRED_COLUMNS)}."
        )

    cleaned = df[list(REQUIRED_COLUMNS)].copy()

    # Validate symbols
    cleaned["symbol"] = cleaned["symbol"].astype(str).str.strip().str.upper()
    if cleaned["symbol"].eq("").any() or cleaned["symbol"].eq("NAN").any():
        raise DataValidationError("Column 'symbol' contains empty or missing values.")

    # Validate trading dates
    parsed_dates = pd.to_datetime(cleaned["date"], errors="coerce")
    bad_date_count = int(parsed_dates.isna().sum())
    if bad_date_count > 0:
        raise DataValidationError(
            f"Column 'date' has {bad_date_count} invalid or unparseable date value(s)."
        )
    cleaned["date"] = parsed_dates.dt.date

    # Validate numeric OHLCV columns
    for col in NUMERIC_COLUMNS:
        numeric_series = pd.to_numeric(cleaned[col], errors="coerce")
        bad_num_count = int(numeric_series.isna().sum())
        if bad_num_count > 0:
            raise DataValidationError(
                f"Column '{col}' has {bad_num_count} non-numeric or missing value(s)."
            )
        cleaned[col] = numeric_series

    if (cleaned[["open", "high", "low", "close"]] <= 0).any().any():
        raise DataValidationError("Price columns (open, high, low, close) must be greater than 0.")

    if (cleaned["volume"] < 0).any():
        raise DataValidationError("Column 'volume' cannot contain negative numbers.")

    cleaned = cleaned.sort_values(["symbol", "date"], kind="mergesort").reset_index(drop=True)
    return cleaned


def add_technical_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-symbol daily returns (%) and 20-day moving average with pandas.

    Computed across each symbol's full history before date-range slicing so the
    20-day moving average reflects true trailing 20-trading-day values.
    """
    enriched = df.sort_values(["symbol", "date"], kind="mergesort").copy()
    grouped_close = enriched.groupby("symbol", sort=False)["close"]
    enriched["daily_return_pct"] = grouped_close.pct_change() * 100.0
    enriched["ma_20"] = grouped_close.transform(
        lambda s: s.rolling(window=20, min_periods=20).mean()
    )
    enriched["prev_close"] = grouped_close.shift(1)
    return enriched


def filter_symbol_range(
    enriched_df: pd.DataFrame,
    symbol: str,
    start_date: date,
    end_date: date,
) -> pd.DataFrame:
    """Filter an enriched DataFrame to a single symbol and inclusive date range."""
    if start_date > end_date:
        raise DataValidationError("Start date cannot be after end date.")

    mask = (
        (enriched_df["symbol"] == symbol.upper())
        & (enriched_df["date"] >= start_date)
        & (enriched_df["date"] <= end_date)
    )
    return enriched_df.loc[mask].copy().reset_index(drop=True)


def compute_period_summary(
    filtered_df: pd.DataFrame,
    symbol: str,
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    """Compute summary statistics and key moves strictly with pandas.

    Returns a compact dictionary suitable for both the UI stats table and
    passing (without raw CSV rows) to the Groq prompt builder.
    """
    if filtered_df.empty:
        return {
            "symbol": symbol.upper(),
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "trading_days": 0,
        }

    trading_days = int(len(filtered_df))
    start_close = float(filtered_df["close"].iloc[0])
    end_close = float(filtered_df["close"].iloc[-1])
    period_return_pct = ((end_close - start_close) / start_close) * 100.0 if start_close else 0.0

    returns = filtered_df["daily_return_pct"].dropna()
    daily_vol = float(returns.std()) if len(returns) >= 2 else 0.0
    annual_vol = daily_vol * math.sqrt(TRADING_DAYS_PER_YEAR)

    valid_ma = filtered_df["ma_20"].dropna()
    latest_ma_20 = round(float(valid_ma.iloc[-1]), 2) if not valid_ma.empty else None

    top_gains_df = (
        filtered_df[filtered_df["daily_return_pct"] > 0]
        .sort_values("daily_return_pct", ascending=False)
        .head(3)
    )
    top_drops_df = (
        filtered_df[filtered_df["daily_return_pct"] < 0]
        .sort_values("daily_return_pct", ascending=True)
        .head(3)
    )
    split_df = filtered_df[filtered_df["daily_return_pct"] <= SPLIT_DROP_THRESHOLD_PCT]

    return {
        "symbol": symbol.upper(),
        "start_date": filtered_df["date"].iloc[0].isoformat(),
        "end_date": filtered_df["date"].iloc[-1].isoformat(),
        "trading_days": trading_days,
        "start_close": round(start_close, 2),
        "end_close": round(end_close, 2),
        "period_return_pct": round(period_return_pct, 2),
        "period_high": round(float(filtered_df["high"].max()), 2),
        "period_low": round(float(filtered_df["low"].min()), 2),
        "avg_close": round(float(filtered_df["close"].mean()), 2),
        "latest_ma_20": latest_ma_20,
        "daily_volatility_pct": round(daily_vol, 2),
        "annualized_volatility_pct": round(annual_vol, 2),
        "total_volume": int(filtered_df["volume"].sum()),
        "avg_volume": int(round(float(filtered_df["volume"].mean()))),
        "top_gains": [
            {
                "date": row["date"].isoformat(),
                "daily_return_pct": round(float(row["daily_return_pct"]), 2),
                "close": round(float(row["close"]), 2),
            }
            for _, row in top_gains_df.iterrows()
        ],
        "top_drops": [
            {
                "date": row["date"].isoformat(),
                "daily_return_pct": round(float(row["daily_return_pct"]), 2),
                "close": round(float(row["close"]), 2),
            }
            for _, row in top_drops_df.iterrows()
        ],
        "split_events": [
            {
                "date": row["date"].isoformat(),
                "daily_return_pct": round(float(row["daily_return_pct"]), 2),
                "prev_close": round(float(row["prev_close"]), 2)
                if pd.notna(row["prev_close"])
                else None,
                "close": round(float(row["close"]), 2),
            }
            for _, row in split_df.iterrows()
        ],
    }


def summary_to_dataframe(summaries: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert one or more computed period summaries into a display statistics table."""
    rows: list[dict[str, Any]] = []
    for s in summaries:
        if s.get("trading_days", 0) == 0:
            rows.append(
                {
                    "Symbol": s["symbol"],
                    "Trading Days": 0,
                    "Start Date": s["start_date"],
                    "End Date": s["end_date"],
                }
            )
            continue

        rows.append(
            {
                "Symbol": s["symbol"],
                "Trading Days": s["trading_days"],
                "Start Date": s["start_date"],
                "End Date": s["end_date"],
                "Start Close": s["start_close"],
                "End Close": s["end_close"],
                "Period Return (%)": s["period_return_pct"],
                "Period High": s["period_high"],
                "Period Low": s["period_low"],
                "Avg Close": s["avg_close"],
                "Latest 20d MA": s["latest_ma_20"],
                "Daily Volatility (%)": s["daily_volatility_pct"],
                "Annualized Volatility (%)": s["annualized_volatility_pct"],
                "Avg Daily Volume": s["avg_volume"],
                "Total Volume": s["total_volume"],
            }
        )
    return pd.DataFrame(rows)
