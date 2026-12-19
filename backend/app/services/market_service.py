import json
import logging
import math
import os
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from backend.app.core.config import (
    CACHE_MAX_AGE_HOURS,
    DATA_DIR,
    DEFAULT_TICKER,
    FETCH_PERIOD,
    MODELS_DIR,
)
from backend.app.db.database import record_prediction_in_db, sync_ticker_to_db
from backend.app.services.data_fetcher import fetch_stock_data
from backend.app.services.feature_engineer import (
    DISPLAY_INDICATOR_COLS,
    FEATURE_COLS as MODEL_FEATURE_COLS,
    LEGACY_BASE_FEATURE_COLS,
    build_features,
)
from backend.app.services.pattern_detector import (
    PATTERN_BIAS,
    detect_patterns,
    summarize_patterns,
)

try:
    from xgboost import XGBClassifier
except ImportError as exc:  # pragma: no cover
    XGBClassifier = None
    _XGB_IMPORT_ERROR = exc
else:
    _XGB_IMPORT_ERROR = None

logger = logging.getLogger(__name__)

LEGACY_MODEL_PATH = MODELS_DIR / "rf_direction_model.joblib"
BEST_MODEL_PATH = MODELS_DIR / "best_direction_model.joblib"
BEST_MODEL_META_PATH = MODELS_DIR / "best_model_metadata.json"

TICKER_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-^=]{0,19}$")

MARKET_DATA_COLS = [
    "Date",
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
    *DISPLAY_INDICATOR_COLS,
    "Pattern",
    "Pattern_Bias",
]

REQUIRED_CACHE_COLS = {
    "Date",
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
    "Pattern",
    "Pattern_Bias",
    "Target",
    *DISPLAY_INDICATOR_COLS,
    *MODEL_FEATURE_COLS,
}

DISCLAIMER = "Model probability estimate based on historical data, not financial advice or a guarantee."

_locks_guard = threading.Lock()
_ticker_locks: dict[str, threading.Lock] = {}


class InvalidTickerError(ValueError):
    """Raised when a ticker symbol fails validation."""


class TickerDataNotFoundError(LookupError):
    """Raised when no usable historical market data is available for a ticker."""


def _get_ticker_lock(slug: str) -> threading.Lock:
    with _locks_guard:
        lock = _ticker_locks.get(slug)
        if lock is None:
            lock = threading.Lock()
            _ticker_locks[slug] = lock
        return lock


def normalize_ticker(raw_ticker: str | None) -> str:
    """Validates and normalizes a stock ticker symbol."""
    ticker = (raw_ticker or DEFAULT_TICKER).strip().upper()
    if not TICKER_RE.fullmatch(ticker):
        raise InvalidTickerError(
            f"Invalid ticker symbol '{raw_ticker}'. Use letters, digits, '.', '-', '^', or '='."
        )
    return ticker


def _ticker_slug(ticker: str) -> str:
    return ticker.lower()


def _write_csv_atomic(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
    df.to_csv(tmp_path, index=False)
    os.replace(tmp_path, path)


def _is_cache_stale(path: Path) -> bool:
    if not path.exists():
        return True
    age_hours = (time.time() - path.stat().st_mtime) / 3600.0
    return age_hours > CACHE_MAX_AGE_HOURS


def _clean_loaded_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if "Pattern" in df.columns:
        df["Pattern"] = df["Pattern"].fillna("None").astype(str)
    else:
        df["Pattern"] = "None"
    if "Pattern_Bias" in df.columns:
        df["Pattern_Bias"] = df["Pattern_Bias"].fillna("None").astype(str)
    else:
        df["Pattern_Bias"] = [PATTERN_BIAS.get(p, "Neutral") for p in df["Pattern"]]
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")
        df = df.sort_values("Date").drop_duplicates(subset=["Date"], keep="last").reset_index(drop=True)
    return df


def _safe_float(val: Any, digits: int = 4) -> float | None:
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None
    return round(num, digits)


def _clean_record_floats(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []
    for row in records:
        out: dict[str, Any] = {}
        for k, v in row.items():
            if isinstance(v, float) and not math.isfinite(v):
                out[k] = None
            elif pd.isna(v):
                out[k] = "None" if k in ("Pattern", "Pattern_Bias") else None
            else:
                out[k] = v
        cleaned.append(out)
    return cleaned


def _refresh_from_yfinance(ticker: str, raw_path: Path, patterns_path: Path, features_path: Path, sync_db: bool) -> tuple[pd.DataFrame, pd.DataFrame]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    raw_df = fetch_stock_data(ticker=ticker, period=FETCH_PERIOD, interval="1d")
    if raw_df is None or raw_df.empty:
        raise TickerDataNotFoundError(
            f"No historical market data found for ticker '{ticker}'."
        )

    patterns_df = detect_patterns(raw_df)
    train_df = _clean_loaded_features(build_features(patterns_df, include_target=True))
    live_df = _clean_loaded_features(build_features(patterns_df, include_target=False))
    if len(train_df) < 30:
        raise TickerDataNotFoundError(
            f"Insufficient historical data for ticker '{ticker}' ({len(train_df)} usable rows; need at least 30)."
        )

    _write_csv_atomic(raw_df, raw_path)
    _write_csv_atomic(patterns_df, patterns_path)
    _write_csv_atomic(train_df, features_path)
    if sync_db:
        sync_ticker_to_db(ticker, live_df)
    return train_df, live_df


def ensure_ticker_bundle(
    raw_ticker: str = DEFAULT_TICKER,
    refresh: bool = False,
    sync_db: bool = True,
) -> tuple[str, pd.DataFrame, pd.DataFrame]:
    """
    Returns (normalized_ticker, train_df, live_df):
    - train_df includes Target (shift(-1)) and drops the final row lacking a future close.
    - live_df excludes Target and preserves the actual latest trading session for charts & prediction.
    Honors CACHE_MAX_AGE_HOURS and explicit refresh=True.
    """
    ticker = normalize_ticker(raw_ticker)
    slug = _ticker_slug(ticker)
    lock = _get_ticker_lock(slug)

    raw_path = DATA_DIR / f"{slug}_raw.csv"
    patterns_path = DATA_DIR / f"{slug}_patterns.csv"
    features_path = DATA_DIR / f"{slug}_features.csv"

    with lock:
        cache_usable = (
            not refresh
            and raw_path.exists()
            and not _is_cache_stale(raw_path)
        )

        if cache_usable:
            raw_df = pd.read_csv(raw_path)
            has_valid_cols = {"Date", "Open", "High", "Low", "Close", "Volume"}.issubset(raw_df.columns)
            has_zero_vol = has_valid_cols and int((raw_df["Volume"] <= 0).sum()) > 0
            if has_valid_cols and not has_zero_vol and len(raw_df) >= 55:
                raw_df["Date"] = pd.to_datetime(raw_df["Date"]).dt.strftime("%Y-%m-%d")
                raw_df = raw_df.sort_values("Date").drop_duplicates(subset=["Date"], keep="last").reset_index(drop=True)

                # Fast path when features_df & patterns_df are already up to date with v3 schema
                if features_path.exists() and patterns_path.exists():
                    cached_train = _clean_loaded_features(pd.read_csv(features_path))
                    if REQUIRED_CACHE_COLS.issubset(cached_train.columns) and len(cached_train) >= 30:
                        cached_pat = pd.read_csv(patterns_path)
                        cached_pat["Pattern"] = cached_pat["Pattern"].fillna("None").astype(str)
                        live_df = _clean_loaded_features(build_features(cached_pat, include_target=False))
                        return ticker, cached_train, live_df

                # Upgrade path from clean cached raw CSV
                patterns_df = detect_patterns(raw_df)
                train_df = _clean_loaded_features(build_features(patterns_df, include_target=True))
                live_df = _clean_loaded_features(build_features(patterns_df, include_target=False))
                if len(train_df) >= 30:
                    _write_csv_atomic(patterns_df, patterns_path)
                    _write_csv_atomic(train_df, features_path)
                    if sync_db:
                        sync_ticker_to_db(ticker, live_df)
                    return ticker, train_df, live_df

        train_df, live_df = _refresh_from_yfinance(ticker, raw_path, patterns_path, features_path, sync_db)
        return ticker, train_df, live_df


def ensure_ticker_data(
    raw_ticker: str = DEFAULT_TICKER,
    refresh: bool = False,
    sync_db: bool = True,
) -> tuple[str, pd.DataFrame]:
    """Returns (normalized_ticker, train_features_df) for ML training & evaluation."""
    ticker, train_df, _ = ensure_ticker_bundle(raw_ticker, refresh=refresh, sync_db=sync_db)
    return ticker, train_df


def get_market_data_for_ticker(
    raw_ticker: str = DEFAULT_TICKER,
    limit: int = 100,
    refresh: bool = False,
) -> dict[str, Any]:
    ticker, _, live_df = ensure_ticker_bundle(raw_ticker, refresh=refresh)
    recent = (
        live_df[MARKET_DATA_COLS]
        .sort_values("Date")
        .drop_duplicates(subset=["Date"], keep="last")
        .tail(limit)
    )
    return {
        "ticker": ticker,
        "data": _clean_record_floats(recent.to_dict(orient="records")),
    }


def get_patterns_for_ticker(
    raw_ticker: str = DEFAULT_TICKER,
    limit: int = 20,
    refresh: bool = False,
) -> dict[str, Any]:
    ticker, _, live_df = ensure_ticker_bundle(raw_ticker, refresh=refresh)
    summary, total_detected = summarize_patterns(live_df)
    cols = ["Date", "Open", "High", "Low", "Close", "Volume", "Pattern", "Pattern_Bias", "RSI_14"]
    recent = live_df[cols].tail(limit)
    return {
        "ticker": ticker,
        "total_bars": int(len(live_df)),
        "total_detected": int(total_detected),
        "summary": summary,
        "data": _clean_record_floats(recent.to_dict(orient="records")),
    }


def build_candidate_models() -> list[tuple[str, Any]]:
    """Regularized ML classifiers tuned to limit overfitting on daily equity returns."""
    if XGBClassifier is None:
        raise RuntimeError(f"xgboost is not installed in the backend environment: {_XGB_IMPORT_ERROR}")

    return [
        (
            "Logistic Regression",
            Pipeline([
                ("scaler", StandardScaler()),
                ("model", LogisticRegression(C=0.2, max_iter=1000, random_state=42)),
            ]),
        ),
        (
            "Random Forest",
            RandomForestClassifier(
                n_estimators=200,
                max_depth=2,
                min_samples_leaf=15,
                random_state=42,
            ),
        ),
        (
            "XGBoost",
            XGBClassifier(
                n_estimators=80,
                max_depth=2,
                learning_rate=0.03,
                min_child_weight=10,
                reg_alpha=1.0,
                reg_lambda=5.0,
                subsample=0.7,
                colsample_bytree=0.7,
                eval_metric="logloss",
                random_state=42,
            ),
        ),
    ]


def _class_probabilities(model: Any, X_row: pd.DataFrame) -> tuple[float, float]:
    proba = model.predict_proba(X_row)[0]
    classes = list(getattr(model, "classes_", [0, 1]))
    prob_map = {int(cls): float(p) for cls, p in zip(classes, proba)}
    return prob_map.get(0, 0.0), prob_map.get(1, 0.0)


def predict_for_ticker(
    raw_ticker: str = DEFAULT_TICKER,
    refresh: bool = False,
    persist: bool = True,
) -> dict[str, Any]:
    """
    Predicts next-day direction using the ACTUAL latest trading session (live_df.iloc[-1:]).
    Re-uses a saved stationary v3 model when compatible; otherwise trains a regularized
    RandomForestClassifier on the ticker's chronological 80% split.
    """
    ticker, train_df, live_df = ensure_ticker_bundle(raw_ticker, refresh=refresh)
    latest = live_df.iloc[-1:]

    model = None
    feature_cols = MODEL_FEATURE_COLS
    model_label = "RandomForest (regularized, 80% split)"

    # 1. Try versioned stationary model trained for this ticker
    if BEST_MODEL_PATH.exists() and BEST_MODEL_META_PATH.exists():
        try:
            meta = json.loads(BEST_MODEL_META_PATH.read_text(encoding="utf-8"))
            if meta.get("ticker") == ticker and meta.get("features") == MODEL_FEATURE_COLS:
                model = joblib.load(BEST_MODEL_PATH)
                feature_cols = MODEL_FEATURE_COLS
                model_label = f"{meta.get('best_model', 'Best Model')} (saved {meta.get('version', 'v3')})"
        except Exception as exc:
            logger.warning("Could not load versioned model for %s: %s", ticker, exc)
            model = None

    # 2. Legacy AAPL v1 fallback only if no v3 model exists
    if model is None and ticker == "AAPL" and LEGACY_MODEL_PATH.exists():
        try:
            loaded = joblib.load(LEGACY_MODEL_PATH)
            if getattr(loaded, "n_features_in_", None) == len(LEGACY_BASE_FEATURE_COLS):
                model = loaded
                feature_cols = LEGACY_BASE_FEATURE_COLS
                model_label = "RandomForestClassifier (v1 saved)"
        except Exception as exc:
            logger.warning("Could not load legacy model: %s", exc)
            model = None

    # 3. Regularized Random Forest trained on ticker's chronological 80% split
    if model is None:
        split_index = int(len(train_df) * 0.8)
        X_train = train_df[MODEL_FEATURE_COLS].iloc[:split_index]
        y_train = train_df["Target"].astype(int).iloc[:split_index]
        model = RandomForestClassifier(
            n_estimators=200,
            max_depth=2,
            min_samples_leaf=15,
            random_state=42,
        )
        model.fit(X_train, y_train)

    p_down, p_up = _class_probabilities(model, latest[feature_cols])
    bearish_prob = round(p_down * 100, 2)
    bullish_prob = round(p_up * 100, 2)
    direction = "Bullish (UP)" if bullish_prob >= bearish_prob else "Bearish (DOWN/FLAT)"

    result = {
        "ticker": ticker,
        "as_of_date": str(latest["Date"].values[0]),
        "latest_close": round(float(latest["Close"].values[0]), 2),
        "latest_pattern": str(latest["Pattern"].values[0]),
        "predicted_direction": direction,
        "bullish_probability_pct": bullish_prob,
        "bearish_probability_pct": bearish_prob,
        "model": model_label,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "note": DISCLAIMER,
    }

    if persist:
        record_prediction_in_db(result)
    return result


def evaluate_models_for_ticker(
    raw_ticker: str = DEFAULT_TICKER,
    refresh: bool = False,
) -> dict[str, Any]:
    """
    Runs a strict chronological 80/20 split comparing a Naive Majority Baseline against
    regularized Logistic Regression, Random Forest, and XGBoost on unseen future dates.
    Reports both train and test accuracy to expose overfitting transparently.
    """
    ticker, df, _ = ensure_ticker_bundle(raw_ticker, refresh=refresh)
    split_index = int(len(df) * 0.8)

    X = df[MODEL_FEATURE_COLS]
    y = df["Target"].astype(int)

    X_train, X_test = X.iloc[:split_index], X.iloc[split_index:]
    y_train, y_test = y.iloc[:split_index], y.iloc[split_index:]

    if len(X_train) < 10 or len(X_test) < 2:
        raise TickerDataNotFoundError(
            f"Not enough rows to evaluate ticker '{ticker}' with an 80/20 split."
        )

    has_both_train_classes = y_train.nunique() >= 2
    has_both_test_classes = y_test.nunique() >= 2

    candidates = [("Naive Baseline (Majority)", DummyClassifier(strategy="most_frequent"))] + build_candidate_models()

    results: list[dict[str, Any]] = []
    baseline_acc: float | None = None

    for name, model in candidates:
        is_baseline = name.startswith("Naive Baseline")
        if not has_both_train_classes:
            constant_cls = int(y_train.iloc[0])
            tr_preds = [constant_cls] * len(y_train)
            preds = [constant_cls] * len(y_test)
            up_probs = [1.0 if constant_cls == 1 else 0.0] * len(y_test)
        else:
            model.fit(X_train, y_train)
            tr_preds = model.predict(X_train)
            preds = model.predict(X_test)
            proba = model.predict_proba(X_test)
            classes = list(getattr(model, "classes_", [0, 1]))
            up_probs = proba[:, classes.index(1)] if 1 in classes else [0.0] * len(y_test)

        tr_acc = float(accuracy_score(y_train, tr_preds))
        te_acc = float(accuracy_score(y_test, preds))
        cm = confusion_matrix(y_test, preds, labels=[0, 1])
        tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))

        roc_auc = None
        if has_both_test_classes and has_both_train_classes:
            roc_auc = _safe_float(roc_auc_score(y_test, up_probs), digits=4)

        if is_baseline:
            baseline_acc = te_acc

        beats = None if is_baseline or baseline_acc is None else (te_acc > baseline_acc)

        results.append({
            "model": name,
            "is_baseline": is_baseline,
            "train_accuracy": _safe_float(tr_acc, digits=4),
            "accuracy": _safe_float(te_acc, digits=4),
            "overfit_gap": _safe_float(tr_acc - te_acc, digits=4),
            "beats_baseline": beats,
            "precision": _safe_float(precision_score(y_test, preds, zero_division=0), digits=4),
            "recall": _safe_float(recall_score(y_test, preds, zero_division=0), digits=4),
            "f1_score": _safe_float(f1_score(y_test, preds, zero_division=0), digits=4),
            "roc_auc": roc_auc,
            "confusion_matrix": {
                "labels": [0, 1],
                "matrix": [[tn, fp], [fn, tp]],
                "tn": tn,
                "fp": fp,
                "fn": fn,
                "tp": tp,
            },
        })

    ml_only = [r for r in results if not r["is_baseline"]]
    best = max(
        ml_only,
        key=lambda r: (
            r["accuracy"] if r["accuracy"] is not None else -1.0,
            r["roc_auc"] if r["roc_auc"] is not None else -1.0,
            r["f1_score"] if r["f1_score"] is not None else -1.0,
        ),
    )

    return {
        "ticker": ticker,
        "split": "80/20 chronological",
        "total_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "train_date_range": {
            "start": str(df["Date"].iloc[0]),
            "end": str(df["Date"].iloc[split_index - 1]),
        },
        "test_date_range": {
            "start": str(df["Date"].iloc[split_index]),
            "end": str(df["Date"].iloc[-1]),
        },
        "features": MODEL_FEATURE_COLS,
        "baseline_accuracy": _safe_float(baseline_acc, digits=4) if baseline_acc is not None else None,
        "best_model": best["model"],
        "models": results,
    }
