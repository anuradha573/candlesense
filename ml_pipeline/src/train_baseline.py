import os
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix


def load_data(file_path: str):
    """Loads ML-ready features and splits them chronologically (80% train, 20% test)."""
    df = pd.read_csv(file_path)

    feature_cols = [
        "Return",
        "SMA_10",
        "EMA_10",
        "RSI_14",
        "Body",
        "Upper_Wick",
        "Lower_Wick",
        "Range",
    ]

    X = df[feature_cols]
    y = df["Target"]

    # Chronological split: NEVER shuffle time-series data!
    split_index = int(len(df) * 0.8)
    X_train, X_test = X.iloc[:split_index], X.iloc[split_index:]
    y_train, y_test = y.iloc[:split_index], y.iloc[split_index:]

    print(f"Training rows (older dates): {len(X_train)}")
    print(f"Testing rows  (newer dates): {len(X_test)}\n")
    return X_train, X_test, y_train, y_test


def evaluate_model(name: str, model, X_train, X_test, y_train, y_test):
    """Trains a model and prints honest evaluation metrics."""
    model.fit(X_train, y_train)
    preds = model.predict(X_test)

    acc = accuracy_score(y_test, preds)
    prec = precision_score(y_test, preds, zero_division=0)
    rec = recall_score(y_test, preds, zero_division=0)
    f1 = f1_score(y_test, preds, zero_division=0)
    cm = confusion_matrix(y_test, preds)

    print(f"--- {name} ---")
    print(f"Accuracy : {acc:.2%}")
    print(f"Precision: {prec:.2%}")
    print(f"Recall   : {rec:.2%}")
    print(f"F1-Score : {f1:.2%}")
    print("Confusion Matrix (rows=Actual, cols=Predicted):")
    print(cm)
    print()


if __name__ == "__main__":
    data_path = os.path.join("ml_pipeline", "data", "aapl_features.csv")
    X_train, X_test, y_train, y_test = load_data(data_path)

    # 1. Baseline: Logistic Regression (needs scaling)
    lr_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("model", LogisticRegression(random_state=42)),
    ])
    evaluate_model("Logistic Regression", lr_pipeline, X_train, X_test, y_train, y_test)

    # 2. Tree-based: Random Forest
    rf_model = RandomForestClassifier(n_estimators=100, max_depth=4, random_state=42)
    evaluate_model("Random Forest", rf_model, X_train, X_test, y_train, y_test)