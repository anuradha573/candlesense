# AI CandleSense

End-to-end, full-stack financial market analytics platform combining **rule-based candlestick pattern recognition**, **leakage-free technical indicator engineering**, **chronological ML price-direction modeling**, and a dark-mode **React + Tailwind CSS + Lightweight Charts** dashboard.

> **Disclaimer:** AI CandleSense predictions are statistical probability estimates based on historical market data for educational and analytical purposes only. They are **not** financial advice or guarantees of future returns.

---

## Architecture Overview

```text
yfinance (OHLCV)
   │
   ▼
data_fetcher.py ──► ml_pipeline/data/{ticker}_raw.csv
   │
   ▼
pattern_detector.py (10 classical patterns) ──► {ticker}_patterns.csv
   │
   ▼
feature_engineer.py (17 causal features, Target=shift(-1)) ──► {ticker}_features.csv
   │                                                                   │
   ├──► SQLAlchemy ORM (PostgreSQL via DATABASE_URL, SQLite fallback)  │
   │                                                                   ▼
   └──► ML Pipeline (strict 80/20 chronological split) ◄───────────────┘
        • Logistic Regression (StandardScaler Pipeline)
        • Random Forest Classifier
        • XGBoost Classifier
        • Optional local MLflow tracking (./mlruns) + joblib artifact versioning
   │
   ▼
FastAPI Backend (Pydantic schemas, CORS, logging)
   │
   ▼
React 19 + Vite + Tailwind CSS + TradingView Lightweight Charts
```

---

## Key Features

- **10 Rule-Based Candlestick Patterns:** Doji, Hammer, Inverted Hammer, Shooting Star, Bullish Engulfing, Bearish Engulfing, Morning Star, Evening Star, Three White Soldiers, and Three Black Crows.
- **17 Leakage-Free Features:** `Return`, `Open_Close_Pct`, `Range`, `Body`, `Upper_Wick`, `Lower_Wick`, `SMA_10`, `EMA_10`, `RSI_14`, `MACD`, `MACD_Signal`, `BB_Upper`, `BB_Middle`, `BB_Lower`, `ATR_14`, `Volatility_20`, and `Volume_Change`.
- **Multi-Stock Support with Auto-Caching:** Supports any Yahoo Finance ticker (presets: `AAPL`, `MSFT`, `RELIANCE.NS`, `TCS.NS`, plus custom search). Currency formatting adapts automatically (`$` / `₹`).
- **Honest Time-Series Evaluation:** Strict chronological 80/20 split (no shuffling, `StandardScaler` fit strictly inside the training window), returning Accuracy, Precision, Recall, F1-Score, ROC-AUC, and 2×2 Confusion Matrices.
- **Dark-Mode Fintech UI:** Left sidebar navigation (`Overview`, `Chart Studio`, `Patterns`, `Indicators`, `Model Lab`), KPI summary cards, interactive candlestick + volume chart with `SMA 10`/`EMA 10` toggles and hover tooltips, pattern summary & filterable table, indicator gauges, and model comparison heatmaps.
- **Persistence & MLOps:** SQLAlchemy ORM models (`market_data`, `detected_patterns`, `model_predictions`) supporting PostgreSQL with automatic local SQLite fallback, plus optional MLflow experiment logging (`mlruns/`).

---

## Project Structure

```text
ai-candlesense/
├── backend/
│   ├── app/
│   │   ├── api/routes.py          # FastAPI endpoints with Pydantic response models
│   │   ├── core/config.py         # Root-relative paths, env config, logging
│   │   ├── db/
│   │   │   ├── database.py        # SQLAlchemy engine (Postgres + SQLite fallback) & sync helpers
│   │   │   └── models.py          # ORM tables (market_data, detected_patterns, model_predictions)
│   │   ├── schemas/market.py      # Pydantic v2 schemas
│   │   ├── services/
│   │   │   ├── data_fetcher.py    # yfinance OHLCV downloader & cleaner
│   │   │   ├── pattern_detector.py# 10 rule-based patterns & summary helper
│   │   │   ├── feature_engineer.py# 17 causal technical indicators & Target label
│   │   │   └── market_service.py  # Multi-stock caching, prediction & model evaluation
│   │   └── main.py                # FastAPI app, lifespan DB init, CORS middleware
│   ├── tests/                     # Pytest suite (patterns, leakage-free features, API)
│   ├── Dockerfile
│   └── requirements.txt
├── ml_pipeline/
│   ├── data/                      # Cached raw, pattern & feature CSVs (gitignored)
│   ├── models/                    # Serialized joblib models & metadata (gitignored)
│   ├── notebooks/
│   └── src/
│       ├── train_models.py        # Chronological 80/20 training, MLflow logging & joblib export
│       ├── backtest.py            # Out-of-sample directional hit-rate & long-only backtest
│       ├── train_baseline.py
│       └── save_model.py
├── frontend/
│   ├── src/
│   │   ├── components/            # Sidebar, TopBar, TickerSelector, KpiCards, CandlestickChart, etc.
│   │   ├── pages/OverviewPage.jsx
│   │   ├── services/api.js
│   │   ├── App.jsx
│   │   └── index.css              # Tailwind CSS v4 dark terminal theme
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

---

## Local Setup & Run (Windows PowerShell)

### 1. Environment Variables
```powershell
Copy-Item .env.example .env
```
If PostgreSQL is not running locally, the backend automatically logs a warning and falls back to `ml_pipeline/candlesense.db` (SQLite).

### 2. Backend (FastAPI)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload
```
API runs at `http://127.0.0.1:8000` (interactive docs at `http://127.0.0.1:8000/docs`).

### 3. Frontend (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
Dashboard runs at `http://localhost:5173`.

### 4. ML Training, MLflow Tracking & Backtesting
```powershell
# Train Logistic Regression, Random Forest & XGBoost, log to ./mlruns, save best model
python -m ml_pipeline.src.train_models --ticker AAPL

# Run chronological out-of-sample directional backtest
python -m ml_pipeline.src.backtest --ticker AAPL
```

### 5. Run Tests & Frontend Checks
```powershell
pytest backend/tests -v
cd frontend; npm run lint; npm run build
```

---

## Docker Compose (PostgreSQL + FastAPI + React)

```powershell
docker compose up --build
```
- **Frontend:** `http://localhost:5173`
- **Backend API:** `http://127.0.0.1:8000`
- **PostgreSQL:** `localhost:5432`

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Health check, API version, and active DB backend (`sqlite` / `postgresql`) |
| `GET` | `/api/market-data?ticker=AAPL&limit=100` | Historical OHLCV, 17 causal features/indicators, and pattern markers |
| `GET` | `/api/patterns?ticker=AAPL&limit=20` | Recent pattern rows plus full-window pattern summary counts |
| `GET` | `/api/predict?ticker=AAPL` | Next-day direction, bullish/bearish probabilities, model name, UTC timestamp, disclaimer |
| `GET` | `/api/model-performance?ticker=AAPL` | Chronological 80/20 metrics (`Accuracy`, `Precision`, `Recall`, `F1-Score`, `ROC-AUC`, `Confusion Matrix`) for Logistic Regression, Random Forest, and XGBoost |

---

## Screenshots

Add screenshots of your running dashboard here (e.g., `docs/overview.png`, `docs/chart-studio.png`, `docs/model-lab.png`).
