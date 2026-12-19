import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

FEATURE_COLS = [
    "Return",
    "SMA_10",
    "EMA_10",
    "RSI_14",
    "Body",
    "Upper_Wick",
    "Lower_Wick",
    "Range",
]


def train_and_save():
    data_path = os.path.join("ml_pipeline", "data", "aapl_features.csv")
    df = pd.read_csv(data_path)

    X = df[FEATURE_COLS]
    y = df["Target"]

    model = RandomForestClassifier(n_estimators=100, max_depth=4, random_state=42)
    model.fit(X, y)

    models_dir = os.path.join("ml_pipeline", "models")
    os.makedirs(models_dir, exist_ok=True)
    model_path = os.path.join(models_dir, "rf_direction_model.joblib")

    joblib.dump(model, model_path)
    print(f"Model saved successfully to: {model_path}")


if __name__ == "__main__":
    train_and_save()