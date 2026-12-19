from collections import Counter
from pathlib import Path
import pandas as pd

from backend.app.core.config import DATA_DIR, DEFAULT_TICKER

ALL_PATTERNS = [
    "Doji",
    "Hammer",
    "Inverted Hammer",
    "Shooting Star",
    "Bullish Engulfing",
    "Bearish Engulfing",
    "Morning Star",
    "Evening Star",
    "Three White Soldiers",
    "Three Black Crows",
]

PATTERN_BIAS = {
    "Doji": "Neutral",
    "Hammer": "Bullish",
    "Inverted Hammer": "Bullish",
    "Shooting Star": "Bearish",
    "Bullish Engulfing": "Bullish",
    "Bearish Engulfing": "Bearish",
    "Morning Star": "Bullish",
    "Evening Star": "Bearish",
    "Three White Soldiers": "Bullish",
    "Three Black Crows": "Bearish",
    "None": "None",
}


def add_candle_features(df: pd.DataFrame) -> pd.DataFrame:
    """Calculates basic candle measurements (body, wicks, range, direction)."""
    df = df.copy()
    df["Body"] = (df["Close"] - df["Open"]).abs()
    df["Range"] = df["High"] - df["Low"]
    df["Upper_Wick"] = df["High"] - df[["Open", "Close"]].max(axis=1)
    df["Lower_Wick"] = df[["Open", "Close"]].min(axis=1) - df["Low"]
    df["Is_Bullish"] = df["Close"] > df["Open"]
    df["Is_Bearish"] = df["Close"] < df["Open"]
    return df


def _is_downtrend_before(df: pd.DataFrame, i: int) -> bool:
    """Strictly causal check of short-term downward context preceding candle i."""
    if i >= 3:
        return bool(df.iloc[i - 1]["Close"] < df.iloc[i - 3]["Close"])
    if i >= 1:
        return bool(df.iloc[i - 1]["Is_Bearish"])
    return False


def detect_patterns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Rule-based candlestick pattern detector covering 10 classical patterns:
    Doji, Hammer, Inverted Hammer, Shooting Star, Bullish Engulfing, Bearish Engulfing,
    Morning Star, Evening Star, Three White Soldiers, and Three Black Crows.
    Strictly causal: only inspects bar i and prior bars (i-1, i-2, i-3).
    """
    if df.empty:
        out = df.copy()
        out["Pattern"] = pd.Series(dtype=str)
        out["Pattern_Bias"] = pd.Series(dtype=str)
        return out

    df = df.copy()
    if "Date" in df.columns:
        df = df.sort_values("Date").reset_index(drop=True)
    df = add_candle_features(df)

    patterns: list[str] = []
    for i in range(len(df)):
        row = df.iloc[i]
        body = float(row["Body"])
        candle_range = float(row["Range"])
        upper_wick = float(row["Upper_Wick"])
        lower_wick = float(row["Lower_Wick"])
        is_bull = bool(row["Is_Bullish"])
        is_bear = bool(row["Is_Bearish"])

        pattern = "None"

        # 1. Three-candle patterns (checked first for specificity)
        if i >= 2:
            c1 = df.iloc[i - 2]
            c2 = df.iloc[i - 1]
            c3 = row

            c1_body, c1_range = float(c1["Body"]), float(c1["Range"])
            c2_body, c2_range = float(c2["Body"]), float(c2["Range"])
            c3_body, c3_range = body, candle_range

            # Three White Soldiers
            if (
                bool(c1["Is_Bullish"])
                and bool(c2["Is_Bullish"])
                and bool(c3["Is_Bullish"])
                and c1_range > 0 and c1_body >= 0.45 * c1_range
                and c2_range > 0 and c2_body >= 0.45 * c2_range
                and c3_range > 0 and c3_body >= 0.45 * c3_range
                and c2["Close"] > c1["Close"]
                and c3["Close"] > c2["Close"]
                and c1["Open"] <= c2["Open"] <= c1["Close"]
                and c2["Open"] <= c3["Open"] <= c2["Close"]
            ):
                pattern = "Three White Soldiers"

            # Three Black Crows
            elif (
                bool(c1["Is_Bearish"])
                and bool(c2["Is_Bearish"])
                and bool(c3["Is_Bearish"])
                and c1_range > 0 and c1_body >= 0.45 * c1_range
                and c2_range > 0 and c2_body >= 0.45 * c2_range
                and c3_range > 0 and c3_body >= 0.45 * c3_range
                and c2["Close"] < c1["Close"]
                and c3["Close"] < c2["Close"]
                and c1["Close"] <= c2["Open"] <= c1["Open"]
                and c2["Close"] <= c3["Open"] <= c2["Open"]
            ):
                pattern = "Three Black Crows"

            # Morning Star
            elif (
                bool(c1["Is_Bearish"])
                and c1_range > 0 and c1_body >= 0.45 * c1_range
                and c2_range > 0 and c2_body <= 0.35 * c2_range
                and bool(c3["Is_Bullish"])
                and c3["Close"] > (c1["Open"] + c1["Close"]) / 2.0
            ):
                pattern = "Morning Star"

            # Evening Star
            elif (
                bool(c1["Is_Bullish"])
                and c1_range > 0 and c1_body >= 0.45 * c1_range
                and c2_range > 0 and c2_body <= 0.35 * c2_range
                and bool(c3["Is_Bearish"])
                and c3["Close"] < (c1["Open"] + c1["Close"]) / 2.0
            ):
                pattern = "Evening Star"

        # 2. Two-candle Engulfing patterns
        if pattern == "None" and i >= 1:
            prev = df.iloc[i - 1]
            if (
                bool(prev["Is_Bearish"])
                and is_bull
                and row["Open"] <= prev["Close"]
                and row["Close"] >= prev["Open"]
            ):
                pattern = "Bullish Engulfing"
            elif (
                bool(prev["Is_Bullish"])
                and is_bear
                and row["Open"] >= prev["Close"]
                and row["Close"] <= prev["Open"]
            ):
                pattern = "Bearish Engulfing"

        # 3. One-candle patterns
        if pattern == "None" and candle_range > 0:
            if body <= 0.1 * candle_range:
                pattern = "Doji"
            elif lower_wick >= 2 * body and upper_wick <= 0.5 * body:
                pattern = "Hammer"
            elif upper_wick >= 2 * body and lower_wick <= 0.5 * body:
                pattern = "Inverted Hammer" if _is_downtrend_before(df, i) else "Shooting Star"

        patterns.append(pattern)

    df["Pattern"] = patterns
    df["Pattern_Bias"] = [PATTERN_BIAS.get(p, "None") for p in patterns]
    return df


def summarize_patterns(df: pd.DataFrame) -> tuple[list[dict], int]:
    """Counts detected occurrences for each non-'None' candlestick pattern."""
    if df.empty or "Pattern" not in df.columns:
        return [], 0
    counts = Counter(p for p in df["Pattern"].fillna("None").astype(str) if p != "None")
    summary = [
        {
            "pattern": name,
            "count": int(count),
            "bias": PATTERN_BIAS.get(name, "Neutral"),
        }
        for name, count in counts.most_common()
    ]
    return summary, sum(counts.values())


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Detect candlestick patterns for a cached ticker.")
    parser.add_argument("--ticker", default=DEFAULT_TICKER)
    args = parser.parse_args()

    slug = args.ticker.strip().lower()
    raw_path = DATA_DIR / f"{slug}_raw.csv"
    output_path = DATA_DIR / f"{slug}_patterns.csv"

    raw_df = pd.read_csv(raw_path)
    result_df = detect_patterns(raw_df)
    result_df.to_csv(output_path, index=False)

    print("Pattern Summary:")
    print(result_df["Pattern"].value_counts())
    print(f"\nSaved pattern results to: {output_path}")
