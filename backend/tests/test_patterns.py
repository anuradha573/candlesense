import pandas as pd
from backend.app.services.pattern_detector import ALL_PATTERNS, detect_patterns, summarize_patterns


def _make_df(rows: list[tuple[float, float, float, float]]) -> pd.DataFrame:
    dates = pd.date_range("2026-01-01", periods=len(rows), freq="D").strftime("%Y-%m-%d")
    return pd.DataFrame([
        {"Date": d, "Open": o, "High": h, "Low": l, "Close": c, "Volume": 1_000_000}
        for d, (o, h, l, c) in zip(dates, rows)
    ])


def test_detects_doji():
    df = _make_df([(100, 105, 95, 100.2)])
    out = detect_patterns(df)
    assert out["Pattern"].iloc[0] == "Doji"
    assert out["Pattern_Bias"].iloc[0] == "Neutral"


def test_detects_hammer():
    # Small body near top, long lower wick >= 2*body, tiny upper wick
    df = _make_df([(100, 102.2, 92, 102)])
    out = detect_patterns(df)
    assert out["Pattern"].iloc[0] == "Hammer"
    assert out["Pattern_Bias"].iloc[0] == "Bullish"


def test_detects_inverted_hammer_vs_shooting_star():
    # Downtrend preceding long upper wick candle -> Inverted Hammer
    down_df = _make_df([
        (110, 111, 106, 107),
        (107, 108, 103, 104),
        (104, 105, 100, 101),
        (100, 108, 99.8, 102),
    ])
    assert detect_patterns(down_df)["Pattern"].iloc[-1] == "Inverted Hammer"

    # Uptrend preceding long upper wick candle -> Shooting Star
    up_df = _make_df([
        (100, 104, 99, 103),
        (103, 107, 102, 106),
        (106, 110, 105, 109),
        (109, 118, 108.8, 111),
    ])
    assert detect_patterns(up_df)["Pattern"].iloc[-1] == "Shooting Star"


def test_detects_engulfing_patterns():
    bull_df = _make_df([
        (105, 106, 99, 100),  # bearish
        (99, 107, 98, 106),   # bullish engulfing
    ])
    assert detect_patterns(bull_df)["Pattern"].iloc[-1] == "Bullish Engulfing"

    bear_df = _make_df([
        (100, 106, 99, 105),  # bullish
        (106, 107, 98, 99),   # bearish engulfing
    ])
    assert detect_patterns(bear_df)["Pattern"].iloc[-1] == "Bearish Engulfing"


def test_detects_morning_and_evening_star():
    morning_df = _make_df([
        (110, 111, 99, 100),   # strong bearish (mid=105)
        (99.5, 101.5, 98.5, 100.0),  # small star body
        (101, 109, 100.5, 108),      # strong bullish closing above 105
    ])
    assert detect_patterns(morning_df)["Pattern"].iloc[-1] == "Morning Star"

    evening_df = _make_df([
        (100, 111, 99, 110),   # strong bullish (mid=105)
        (110.5, 112, 109, 110.0),    # small star body
        (109, 109.5, 101, 102),      # strong bearish closing below 105
    ])
    assert detect_patterns(evening_df)["Pattern"].iloc[-1] == "Evening Star"


def test_detects_three_white_soldiers_and_black_crows():
    soldiers_df = _make_df([
        (100, 106, 99.5, 105),
        (103, 110, 102.5, 109),
        (107, 114, 106.5, 113),
    ])
    assert detect_patterns(soldiers_df)["Pattern"].iloc[-1] == "Three White Soldiers"

    crows_df = _make_df([
        (114, 114.5, 108, 109),
        (111, 111.5, 104, 105),
        (107, 107.5, 100, 101),
    ])
    assert detect_patterns(crows_df)["Pattern"].iloc[-1] == "Three Black Crows"


def test_summary_excludes_none_and_supports_all_10_patterns():
    assert len(ALL_PATTERNS) == 10
    df = _make_df([
        (100, 105, 95, 100.2),   # Doji
        (105, 106, 101, 102),    # None (does not engulf prev bar)
        (100, 108, 99, 107),     # Bullish Engulfing
    ])
    out = detect_patterns(df)
    summary, total = summarize_patterns(out)
    names = {item["pattern"] for item in summary}
    assert "None" not in names
    assert "Doji" in names
    assert "Bullish Engulfing" in names
    assert total == 2
