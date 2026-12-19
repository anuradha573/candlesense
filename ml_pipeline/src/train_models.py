"""
Trains and evaluates Logistic Regression, Random Forest, and XGBoost on a strict
chronological 80/20 split, logs runs to local MLflow (when installed), and saves
the best model artifact + metadata with joblib to ml_pipeline/models/.
"""
import argparse
import json
import logging
from datetime import datetime, timezone

import joblib
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from backend.app.core.config import (
    DEFAULT_TICKER,
    MLFLOW_TRACKING_URI,
    MLRUNS_DIR,
    MODELS_DIR,
    setup_logging,
)
from backend.app.services.feature_engineer import FEATURE_COLS
from backend.app.services.market_service import (
    BEST_MODEL_META_PATH,
    BEST_MODEL_PATH,
    DISCLAIMER,
    build_candidate_models,
    ensure_ticker_data,
)

try:
    import mlflow
except ImportError:
    mlflow = None

logger = logging.getLogger(__name__)


def train_and_version(ticker: str = DEFAULT_TICKER, use_mlflow: bool = True) -> dict:
    symbol, df = ensure_ticker_data(ticker, sync_db=False)
    split_index = int(len(df) * 0.8)

    X = df[FEATURE_COLS]
    y = df["Target"].astype(int)
    X_train, X_test = X.iloc[:split_index], X.iloc[split_index:]
    y_train, y_test = y.iloc[:split_index], y.iloc[split_index:]

    has_both_test_classes = y_test.nunique() >= 2
    tracking_enabled = use_mlflow and mlflow is not None

    if tracking_enabled:
        MLRUNS_DIR.mkdir(parents=True, exist_ok=True)
        mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
        mlflow.set_experiment("ai-candlesense")

    best_entry = None
    best_model_obj = None
    all_metrics = []

    for name, model in build_candidate_models():
        model.fit(X_train, y_train)
        tr_preds = model.predict(X_train)
        preds = model.predict(X_test)
        proba = model.predict_proba(X_test)
        classes = list(getattr(model, "classes_", [0, 1]))
        up_probs = proba[:, classes.index(1)] if 1 in classes else [0.0] * len(y_test)

        tr_acc = float(accuracy_score(y_train, tr_preds))
        acc = float(accuracy_score(y_test, preds))
        prec = float(precision_score(y_test, preds, zero_division=0))
        rec = float(recall_score(y_test, preds, zero_division=0))
        f1 = float(f1_score(y_test, preds, zero_division=0))
        auc = float(roc_auc_score(y_test, up_probs)) if has_both_test_classes else None
        cm = confusion_matrix(y_test, preds, labels=[0, 1]).tolist()

        entry = {
            "model": name,
            "train_accuracy": round(tr_acc, 4),
            "accuracy": round(acc, 4),
            "overfit_gap": round(tr_acc - acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(auc, 4) if auc is not None else None,
            "confusion_matrix": cm,
        }
        all_metrics.append(entry)

        if tracking_enabled:
            with mlflow.start_run(run_name=f"{symbol}_{name.replace(' ', '_')}"):
                mlflow.log_params({
                    "ticker": symbol,
                    "model_name": name,
                    "split": "80/20_chronological",
                    "train_rows": len(X_train),
                    "test_rows": len(X_test),
                    "feature_count": len(FEATURE_COLS),
                    "feature_version": "v3_stationary",
                })
                metrics_to_log = {
                    "train_accuracy": tr_acc,
                    "accuracy": acc,
                    "overfit_gap": tr_acc - acc,
                    "precision": prec,
                    "recall": rec,
                    "f1_score": f1,
                }
                if auc is not None:
                    metrics_to_log["roc_auc"] = auc
                mlflow.log_metrics(metrics_to_log)

        rank_key = (
            entry["accuracy"],
            entry["roc_auc"] if entry["roc_auc"] is not None else -1.0,
            entry["f1_score"],
        )
        if best_entry is None or rank_key > best_entry["_rank"]:
            best_entry = {**entry, "_rank": rank_key}
            best_model_obj = model

        logger.info(
            "[%s] %s -> TrainAcc=%.2f%% TestAcc=%.2f%% Gap=%+.2f%% Prec=%.2f%% Rec=%.2f%% F1=%.2f%% AUC=%s CM=%s",
            symbol,
            name,
            tr_acc * 100,
            acc * 100,
            (tr_acc - acc) * 100,
            prec * 100,
            rec * 100,
            f1 * 100,
            f"{auc:.4f}" if auc is not None else "N/A",
            cm,
        )

    assert best_entry is not None and best_model_obj is not None
    best_entry.pop("_rank", None)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model_obj, BEST_MODEL_PATH)

    metadata = {
        "ticker": symbol,
        "version": "v3",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "split": "80/20 chronological",
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "features": FEATURE_COLS,
        "best_model": best_entry["model"],
        "best_metrics": best_entry,
        "all_models": all_metrics,
        "mlflow_tracked": tracking_enabled,
        "disclaimer": DISCLAIMER,
    }
    BEST_MODEL_META_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    logger.info("Saved best model (%s) to %s", best_entry["model"], BEST_MODEL_PATH)
    logger.info("Saved metadata to %s (mlflow=%s)", BEST_MODEL_META_PATH, tracking_enabled)
    return metadata


if __name__ == "__main__":
    setup_logging()
    parser = argparse.ArgumentParser(description="Train and version direction classifiers.")
    parser.add_argument("--ticker", default=DEFAULT_TICKER)
    parser.add_argument("--no-mlflow", action="store_true")
    args = parser.parse_args()
    result = train_and_version(ticker=args.ticker, use_mlflow=not args.no_mlflow)
    print(json.dumps(result, indent=2))
