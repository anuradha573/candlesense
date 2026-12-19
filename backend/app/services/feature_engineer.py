from pathlib import Path
import numpy as np
import pandas as pd

from backend.app.core.config import DATA_DIR, DEFAULT_TICKER
from backend.app.services.pattern_detector import add_candle_features

# Scale-invariant, stationary, strictly causal features used by ML models
FEATURE_COLS = [
    "Return",
    "Open_Close_Pct",
    "Range_Pct",
    "Body_Range_Ratio",
    "Upper_Wick_Ratio",
    "Lower_Wick_Ratio",
    "Close_SMA10_Ratio",
    "Close_EMA10_Ratio",
    "RSI_14",
    "MACD_Norm",
    "MACD_Hist_Norm",
    "BB_PctB",
    "BB_Width",
    "ATR_Pct",
    "Volatility_20",
    "Volume_Change",
]

# Raw price/volume indicator columns kept in DataFrame for charts & indicator panels
DISPLAY_INDICATOR_COLS = [
    "Return",
    "Open_Close_Pct",
    "Range",
    "Body",
    "Upper_Wick",
    "Lower_Wick",
    "SMA_10",
    "EMA_10",
    "RSI_14",
    "MACD",
    "MACD_Signal",
    "BB_Upper",
    "BB_Middle",
    "BB_Lower",
    "ATR_14",
    "Volatility_20",
    "Volume_Change",
]

LEGACY_BASE_FEATURE_COLS = [
    "Return",
    "SMA_10",
    "EMA_10",
    "RSI_14",
    "Body",
    "Upper_Wick",
    "Lower_Wick",
    "Range",
]


def calculate_rsi(series: pd.Series, window: int = 14) -> pd.Series:
    """Calculates strictly causal Relative Strength Index (RSI)."""
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(window=window, min_periods=window).mean()
    avg_loss = loss.rolling(window=window, min_periods=window).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    rsi = rsi.where(avg_loss != 0, np.where(avg_gain > 0, 100.0, 50.0))
    rsi = rsi.where(avg_gain.notna() & avg_loss.notna(), np.nan)
    return rsi


def calculate_atr(df: pd.DataFrame, window: int = 14) -> pd.Series:
    """Calculates strictly causal Average True Range (ATR)."""
    prev_close = df["Close"].shift(1)
    true_range = pd.concat(
        [
            df["High"] - df["Low"],
            (df["High"] - prev_close).abs(),
            (df["Low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return true_range.rolling(window=window, min_periods=window).mean()


def build_features(df: pd.DataFrame, include_target: bool = True) -> pd.DataFrame:
    """
    Engineers causal technical indicators (raw display columns + stationary ML ratios)
    with zero look-ahead bias.
    When include_target=True, creates Target = 1 if next-day Close > current Close, else 0,
    and drops the final row lacking a future Close. When include_target=False (live inference
    and charts), preserves the actual latest trading session.
    """
    df = df.copy()
    if "Date" in df.columns:
        df = df.sort_values("Date").reset_index(drop=True)

    if "Pattern" in df.columns:
        df["Pattern"] = df["Pattern"].fillna("None").astype(str)
    else:
        df["Pattern"] = "None"

    df = add_candle_features(df)

    # 1. Price returns & open-to-close move
    df["Return"] = df["Close"].pct_change()
    df["Open_Close_Pct"] = np.where(df["Open"] > 0, (df["Close"] - df["Open"]) / df["Open"], 0.0)

    # 2. Moving Averages (10-day)
    df["SMA_10"] = df["Close"].rolling(window=10, min_periods=10).mean()
    df["EMA_10"] = df["Close"].ewm(span=10, adjust=False).mean()

    # 3. RSI (14-day)
    df["RSI_14"] = calculate_rsi(df["Close"], window=14)

    # 4. MACD (12, 26, 9) - strictly causal EMAs
    ema_12 = df["Close"].ewm(span=12, adjust=False).mean()
    ema_26 = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD"] = ema_12 - ema_26
    df["MACD_Signal"] = df["MACD"].ewm(span=9, adjust=False).mean()

    # 5. Bollinger Bands (20-day SMA +/- 2 std)
    bb_mid = df["Close"].rolling(window=20, min_periods=20).mean()
    bb_std = df["Close"].rolling(window=20, min_periods=20).std()
    df["BB_Middle"] = bb_mid
    df["BB_Upper"] = bb_mid + (2.0 * bb_std)
    df["BB_Lower"] = bb_mid - (2.0 * bb_std)

    # 6. ATR (14-day)
    df["ATR_14"] = calculate_atr(df, window=14)

    # 7. Rolling Volatility (20-day std of daily returns)
    df["Volatility_20"] = df["Return"].rolling(window=20, min_periods=20).std()

    # 8. Volume Change (strictly causal day-over-day % change)
    prev_vol = df["Volume"].shift(1)
    df["Volume_Change"] = np.where(
        prev_vol.isna(),
        np.nan,
        np.where(prev_vol > 0, (df["Volume"] - prev_vol) / prev_vol, 0.0),
    )

    # 9. Scale-invariant stationary ML features (prevent memorizing price regimes)
    safe_close = df["Close"].replace(0, np.nan)
    safe_range = df["Range"].replace(0, np.nan)
    bb_span = (df["BB_Upper"] - df["BB_Lower"]).replace(0, np.nan)

    df["Range_Pct"] = df["Range"] / safe_close
    df["Body_Range_Ratio"] = (df["Body"] / safe_range).fillna(0.0)
    df["Upper_Wick_Ratio"] = (df["Upper_Wick"] / safe_range).fillna(0.0)
    df["Lower_Wick_Ratio"] = (df["Lower_Wick"] / safe_range).fillna(0.0)
    df["Close_SMA10_Ratio"] = (df["Close"] / df["SMA_10"].replace(0, np.nan)) - 1.0
    df["Close_EMA10_Ratio"] = (df["Close"] / df["EMA_10"].replace(0, np.nan)) - 1.0
    df["MACD_Norm"] = df["MACD"] / safe_close
    df["MACD_Hist_Norm"] = (df["MACD"] - df["MACD_Signal"]) / safe_close
    df["BB_PctB"] = ((df["Close"] - df["BB_Lower"]) / bb_span).where(bb_span.notna(), 0.5)
    df["BB_Width"] = (df["BB_Upper"] - df["BB_Lower"]) / df["BB_Middle"].replace(0, np.nan)
    df["ATR_Pct"] = df["ATR_14"] / safe_close

    # Preserve NaN warm-up checks for all required display & ML columns
    check_cols = list(dict.fromkeys([*DISPLAY_INDICATOR_COLS, *FEATURE_COLS]))
    df[check_cols] = df[check_cols].replace([np.inf, -np.inf], np.nan)

    required = list(check_cols)
    if include_target:
        next_close = df["Close"].shift(-1)
        df["Next_Close"] = next_close
        df["Target"] = (next_close > df["Close"]).astype(int)
        required.append("Next_Close")

    df = df.dropna(subset=required)
    if include_target:
        df = df.drop(columns=["Next_Close"])

    return df.reset_index(drop=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Build leakage-free stationary ML features for a cached ticker.")
    parser.add_argument("--ticker", default=DEFAULT_TICKER)
    args = parser.parse_args()

    slug = args.ticker.strip().lower()
    input_path = DATA_DIR / f"{slug}_patterns.csv"
    output_path = DATA_DIR / f"{slug}_features.csv"

    patterns_df = pd.read_csv(input_path)
    featured_df = build_features(patterns_df, include_target=True)
    featured_df.to_csv(output_path, index=False)

    print(f"Created {len(featured_df)} ML-ready rows ({len(FEATURE_COLS)} stationary features) for {args.ticker.upper()}.")
    print("Target balance (1 = UP, 0 = DOWN/FLAT):")
    print(featured_df["Target"].value_counts())
    print(f"Saved features to: {output_path}")
