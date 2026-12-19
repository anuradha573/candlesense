from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_health_endpoint():
    with TestClient(app) as c:
        res = c.get("/")
    assert res.status_code == 200
    body = res.json()
    assert body["app"] == "AI CandleSense API"
    assert body["status"] == "running"
    assert body["database"] in {"sqlite", "postgresql"}


def test_market_data_endpoint_aapl():
    res = client.get("/api/market-data?ticker=AAPL&limit=50")
    assert res.status_code == 200
    body = res.json()
    assert body["ticker"] == "AAPL"
    assert len(body["data"]) == 50
    latest = body["data"][-1]
    for field in [
        "Date",
        "Open",
        "High",
        "Low",
        "Close",
        "Volume",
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
        "Open_Close_Pct",
        "Pattern",
        "Pattern_Bias",
    ]:
        assert field in latest


def test_patterns_endpoint_returns_summary_and_rows():
    res = client.get("/api/patterns?ticker=AAPL&limit=20")
    assert res.status_code == 200
    body = res.json()
    assert body["ticker"] == "AAPL"
    assert len(body["data"]) == 20
    assert isinstance(body["summary"], list)
    assert body["total_bars"] >= 20
    assert body["total_detected"] == sum(item["count"] for item in body["summary"])


def test_predict_endpoint():
    res = client.get("/api/predict?ticker=AAPL")
    assert res.status_code == 200
    body = res.json()
    assert body["ticker"] == "AAPL"
    assert body["predicted_direction"] in {"Bullish (UP)", "Bearish (DOWN/FLAT)"}
    assert 0 <= body["bullish_probability_pct"] <= 100
    assert 0 <= body["bearish_probability_pct"] <= 100
    assert "timestamp" in body and len(body["timestamp"]) > 10
    assert "not financial advice" in body["note"].lower()


def test_model_performance_endpoint():
    res = client.get("/api/model-performance?ticker=AAPL")
    assert res.status_code == 200
    body = res.json()
    assert body["ticker"] == "AAPL"
    assert body["split"] == "80/20 chronological"
    names = {m["model"] for m in body["models"]}
    assert names == {
        "Naive Baseline (Majority)",
        "Logistic Regression",
        "Random Forest",
        "XGBoost",
    }
    assert body["baseline_accuracy"] is not None
    assert body["best_model"] != "Naive Baseline (Majority)"
    for m in body["models"]:
        assert m["train_accuracy"] is not None
        assert m["overfit_gap"] is not None
        cm = m["confusion_matrix"]
        assert cm["tn"] + cm["fp"] + cm["fn"] + cm["tp"] == body["test_rows"]


def test_predict_uses_latest_market_data_bar_without_lag():
    market = client.get("/api/market-data?ticker=AAPL&limit=5").json()
    pred = client.get("/api/predict?ticker=AAPL").json()
    latest_bar = market["data"][-1]
    assert pred["as_of_date"] == latest_bar["Date"]
    assert pred["latest_close"] == round(float(latest_bar["Close"]), 2)


def test_invalid_ticker_returns_400():
    res = client.get("/api/predict?ticker=../secret")
    assert res.status_code == 400
    assert "Invalid ticker symbol" in res.json()["detail"]
