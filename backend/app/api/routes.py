import logging
from fastapi import APIRouter, HTTPException, Query

from backend.app.core.config import API_VERSION, DEFAULT_TICKER
from backend.app.db.database import get_db_status
from backend.app.schemas.market import (
    HealthResponse,
    MarketDataResponse,
    ModelPerformanceResponse,
    PatternsResponse,
    PredictionResponse,
)
from backend.app.services.market_service import (
    InvalidTickerError,
    TickerDataNotFoundError,
    evaluate_models_for_ticker,
    get_market_data_for_ticker,
    get_patterns_for_ticker,
    predict_for_ticker,
)

logger = logging.getLogger(__name__)
router = APIRouter()


def _handle_service_error(exc: Exception) -> None:
    if isinstance(exc, InvalidTickerError):
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if isinstance(exc, TickerDataNotFoundError):
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    logger.exception("Unhandled API error")
    raise HTTPException(status_code=500, detail=f"Backend error: {exc}") from exc


@router.get("/", response_model=HealthResponse, tags=["Health"])
def root() -> HealthResponse:
    return HealthResponse(
        app="AI CandleSense API",
        status="running",
        version=API_VERSION,
        database=get_db_status(),
    )


@router.get("/api/market-data", response_model=MarketDataResponse, tags=["Market Data"])
def get_market_data(
    ticker: str = Query(default=DEFAULT_TICKER, min_length=1, max_length=20),
    limit: int = Query(default=100, ge=1, le=1000),
    refresh: bool = Query(default=False),
):
    """Returns historical OHLCV, technical indicators, and detected candlestick patterns."""
    try:
        return get_market_data_for_ticker(raw_ticker=ticker, limit=limit, refresh=refresh)
    except Exception as exc:
        _handle_service_error(exc)


@router.get("/api/patterns", response_model=PatternsResponse, tags=["Patterns"])
def get_recent_patterns(
    ticker: str = Query(default=DEFAULT_TICKER, min_length=1, max_length=20),
    limit: int = Query(default=20, ge=1, le=1000),
    refresh: bool = Query(default=False),
):
    """Returns recent detected candlestick patterns and overall pattern summary counts."""
    try:
        return get_patterns_for_ticker(raw_ticker=ticker, limit=limit, refresh=refresh)
    except Exception as exc:
        _handle_service_error(exc)


@router.get("/api/predict", response_model=PredictionResponse, tags=["Prediction"])
def predict_next_day(
    ticker: str = Query(default=DEFAULT_TICKER, min_length=1, max_length=20),
    refresh: bool = Query(default=False),
):
    """Predicts next-day price direction using the actual latest trading session."""
    try:
        return predict_for_ticker(raw_ticker=ticker, refresh=refresh, persist=True)
    except Exception as exc:
        _handle_service_error(exc)


@router.get("/api/model-performance", response_model=ModelPerformanceResponse, tags=["Model Evaluation"])
def get_model_performance(
    ticker: str = Query(default=DEFAULT_TICKER, min_length=1, max_length=20),
    refresh: bool = Query(default=False),
):
    """Evaluates Naive Baseline, Logistic Regression, Random Forest, and XGBoost on a chronological 80/20 split."""
    try:
        return evaluate_models_for_ticker(raw_ticker=ticker, refresh=refresh)
    except Exception as exc:
        _handle_service_error(exc)
