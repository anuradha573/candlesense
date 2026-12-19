import logging
from typing import Any
import pandas as pd
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import DATABASE_URL, DEFAULT_SQLITE_URL, PROJECT_ROOT
from backend.app.db.models import (
    Base,
    DetectedPatternRecord,
    MarketDataRecord,
    ModelPredictionRecord,
)
from backend.app.services.pattern_detector import PATTERN_BIAS

logger = logging.getLogger(__name__)

_engine: Engine | None = None
_SessionLocal: sessionmaker | None = None
_active_backend: str = "uninitialized"


def _build_engine(url: str) -> Engine:
    kwargs: dict[str, Any] = {"pool_pre_ping": True, "future": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["connect_args"] = {"connect_timeout": 2}
    return create_engine(url, **kwargs)


def init_db() -> str:
    """
    Initializes SQLAlchemy engine and creates tables.
    Uses PostgreSQL when DATABASE_URL is reachable, with clean SQLite fallback for local dev.
    """
    global _engine, _SessionLocal, _active_backend

    candidate_url = DATABASE_URL
    if not candidate_url.startswith("sqlite"):
        try:
            pg_engine = _build_engine(candidate_url)
            with pg_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            _engine = pg_engine
            _active_backend = "postgresql"
            logger.info("Connected to PostgreSQL database.")
        except Exception as exc:
            logger.warning(
                "PostgreSQL unavailable (%s). Falling back to local SQLite at %s.",
                exc,
                DEFAULT_SQLITE_URL,
            )
            candidate_url = DEFAULT_SQLITE_URL

    if _engine is None:
        (PROJECT_ROOT / "ml_pipeline").mkdir(parents=True, exist_ok=True)
        _engine = _build_engine(candidate_url)
        _active_backend = "sqlite" if candidate_url.startswith("sqlite") else "postgresql"
        logger.info("Database initialized using %s.", _active_backend)

    Base.metadata.create_all(bind=_engine)
    _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine, future=True)
    return _active_backend


def get_db_status() -> str:
    if _engine is None:
        return "uninitialized"
    return _active_backend


def get_session():
    if _SessionLocal is None:
        init_db()
    assert _SessionLocal is not None
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


def sync_ticker_to_db(ticker: str, df: pd.DataFrame) -> None:
    """Upserts market data and detected pattern rows into the active database."""
    if _SessionLocal is None or df.empty:
        return

    try:
        with _SessionLocal() as session:
            existing_market = {
                rec.date: rec
                for rec in session.execute(
                    select(MarketDataRecord).where(MarketDataRecord.ticker == ticker)
                ).scalars()
            }
            existing_patterns = {
                rec.date: rec
                for rec in session.execute(
                    select(DetectedPatternRecord).where(DetectedPatternRecord.ticker == ticker)
                ).scalars()
            }

            for row in df.to_dict(orient="records"):
                date_str = str(row["Date"])
                m_rec = existing_market.get(date_str)
                if m_rec is None:
                    m_rec = MarketDataRecord(ticker=ticker, date=date_str)
                    session.add(m_rec)

                m_rec.open = float(row["Open"])
                m_rec.high = float(row["High"])
                m_rec.low = float(row["Low"])
                m_rec.close = float(row["Close"])
                m_rec.volume = float(row["Volume"])
                m_rec.return_pct = float(row["Return"]) if pd.notna(row.get("Return")) else None
                m_rec.open_close_pct = float(row["Open_Close_Pct"]) if pd.notna(row.get("Open_Close_Pct")) else None
                m_rec.sma_10 = float(row["SMA_10"]) if pd.notna(row.get("SMA_10")) else None
                m_rec.ema_10 = float(row["EMA_10"]) if pd.notna(row.get("EMA_10")) else None
                m_rec.rsi_14 = float(row["RSI_14"]) if pd.notna(row.get("RSI_14")) else None
                m_rec.macd = float(row["MACD"]) if pd.notna(row.get("MACD")) else None
                m_rec.macd_signal = float(row["MACD_Signal"]) if pd.notna(row.get("MACD_Signal")) else None
                m_rec.bb_upper = float(row["BB_Upper"]) if pd.notna(row.get("BB_Upper")) else None
                m_rec.bb_middle = float(row["BB_Middle"]) if pd.notna(row.get("BB_Middle")) else None
                m_rec.bb_lower = float(row["BB_Lower"]) if pd.notna(row.get("BB_Lower")) else None
                m_rec.atr_14 = float(row["ATR_14"]) if pd.notna(row.get("ATR_14")) else None
                m_rec.volatility_20 = float(row["Volatility_20"]) if pd.notna(row.get("Volatility_20")) else None
                m_rec.volume_change = float(row["Volume_Change"]) if pd.notna(row.get("Volume_Change")) else None

                pattern_name = str(row.get("Pattern", "None") or "None")
                p_rec = existing_patterns.get(date_str)
                if p_rec is None:
                    p_rec = DetectedPatternRecord(ticker=ticker, date=date_str)
                    session.add(p_rec)
                p_rec.pattern = pattern_name
                p_rec.bias = PATTERN_BIAS.get(pattern_name, "Neutral")
                p_rec.close = float(row["Close"])
                p_rec.rsi_14 = float(row["RSI_14"]) if pd.notna(row.get("RSI_14")) else None

            session.commit()
    except Exception as exc:
        logger.warning("Failed to sync %s data to DB: %s", ticker, exc)


def record_prediction_in_db(prediction: dict[str, Any]) -> None:
    """Appends a prediction record to the model_predictions table."""
    if _SessionLocal is None:
        return
    try:
        with _SessionLocal() as session:
            session.add(
                ModelPredictionRecord(
                    ticker=str(prediction["ticker"]),
                    as_of_date=str(prediction["as_of_date"]),
                    latest_close=float(prediction["latest_close"]),
                    latest_pattern=str(prediction["latest_pattern"]),
                    predicted_direction=str(prediction["predicted_direction"]),
                    bullish_probability_pct=float(prediction["bullish_probability_pct"]),
                    bearish_probability_pct=float(prediction["bearish_probability_pct"]),
                    model_name=str(prediction["model"]),
                )
            )
            session.commit()
    except Exception as exc:
        logger.warning("Failed to persist prediction for %s: %s", prediction.get("ticker"), exc)
