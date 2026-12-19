import numpy as np
import pandas as pd
from backend.app.services.feature_engineer import FEATURE_COLS, build_features


def _synthetic_ohlcv(n: int = 80, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2026-01-01", periods=n, freq="D").strftime("%Y-%m-%d")
    close = 100.0 + np.cumsum(rng.normal(0.1, 1.5, size=n))
    open_p = close - rng.normal(0, 0.7, size=n)
    high = np.maximum(open_p, close) + np.abs(rng.normal(0.5, 0.3, size=n))
    low = np.minimum(open_p, close) - np.abs(rng.normal(0.5, 0.3, size=n))
    volume = rng.integers(500_000, 2_000_000, size=n).astype(float)
    return pd.DataFrame({
        "Date": dates,
        "Open": open_p,
        "High": high,
        "Low": low,
        "Close": close,
        "Volume": volume,
        "Pattern": ["None"] * n,
    })


def test_build_features_outputs_all_required_columns_without_nans():
    df = _synthetic_ohlcv(80)
    out = build_features(df, include_target=True)

    assert not out.empty
    for col in FEATURE_COLS:
        assert col in out.columns
        assert out[col].isna().sum() == 0
    assert "Target" in out.columns
    assert "Next_Close" not in out.columns
    assert set(out["Target"].unique()).issubset({0, 1})


def test_features_have_zero_lookahead_bias():
    """Mutating future prices (index >= cut) must NOT alter any feature at index < cut."""
    df_a = _synthetic_ohlcv(80, seed=42)
    df_b = df_a.copy()

    cut = 50
    df_b.loc[cut:, ["Open", "High", "Low", "Close", "Volume"]] *= 3.5

    feat_a = build_features(df_a, include_target=False)
    feat_b = build_features(df_b, include_target=False)

    cutoff_date = df_a.loc[cut - 1, "Date"]
    sub_a = feat_a[feat_a["Date"] <= cutoff_date].reset_index(drop=True)
    sub_b = feat_b[feat_b["Date"] <= cutoff_date].reset_index(drop=True)

    assert len(sub_a) > 10
    pd.testing.assert_frame_equal(sub_a[FEATURE_COLS], sub_b[FEATURE_COLS], atol=1e-12, rtol=1e-12)


def test_target_is_strictly_next_day_direction():
    df = _synthetic_ohlcv(50, seed=11)
    feat = build_features(df, include_target=True)
    close_by_date = dict(zip(df["Date"], df["Close"]))
    dates = list(df["Date"])
    next_close = {dates[i]: df.loc[i + 1, "Close"] for i in range(len(dates) - 1)}

    for _, row in feat.iterrows():
        d = row["Date"]
        expected = 1 if next_close[d] > close_by_date[d] else 0
        assert int(row["Target"]) == expected


def test_feature_cols_excludes_target():
    assert "Target" not in FEATURE_COLS
    assert "Next_Close" not in FEATURE_COLS


def test_feature_cols_are_stationary_no_raw_price_levels():
    raw_level_cols = {"Open", "High", "Low", "Close", "SMA_10", "EMA_10", "BB_Upper", "BB_Middle", "BB_Lower", "ATR_14", "Body", "Range"}
    assert raw_level_cols.isdisjoint(FEATURE_COLS)
