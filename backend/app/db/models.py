from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class MarketDataRecord(Base):
    """Cached daily OHLCV and technical indicator record."""

    __tablename__ = "market_data"
    __table_args__ = (UniqueConstraint("ticker", "date", name="uq_market_data_ticker_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    date: Mapped[str] = mapped_column(String(10), index=True, nullable=False)

    open: Mapped[float] = mapped_column(Float, nullable=False)
    high: Mapped[float] = mapped_column(Float, nullable=False)
    low: Mapped[float] = mapped_column(Float, nullable=False)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[float] = mapped_column(Float, nullable=False)

    return_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    open_close_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    sma_10: Mapped[float | None] = mapped_column(Float, nullable=True)
    ema_10: Mapped[float | None] = mapped_column(Float, nullable=True)
    rsi_14: Mapped[float | None] = mapped_column(Float, nullable=True)
    macd: Mapped[float | None] = mapped_column(Float, nullable=True)
    macd_signal: Mapped[float | None] = mapped_column(Float, nullable=True)
    bb_upper: Mapped[float | None] = mapped_column(Float, nullable=True)
    bb_middle: Mapped[float | None] = mapped_column(Float, nullable=True)
    bb_lower: Mapped[float | None] = mapped_column(Float, nullable=True)
    atr_14: Mapped[float | None] = mapped_column(Float, nullable=True)
    volatility_20: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume_change: Mapped[float | None] = mapped_column(Float, nullable=True)

    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class DetectedPatternRecord(Base):
    """Persisted candlestick pattern detection result per ticker and date."""

    __tablename__ = "detected_patterns"
    __table_args__ = (UniqueConstraint("ticker", "date", name="uq_detected_patterns_ticker_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    date: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    pattern: Mapped[str] = mapped_column(String(64), nullable=False)
    bias: Mapped[str] = mapped_column(String(16), nullable=False, default="None")
    close: Mapped[float] = mapped_column(Float, nullable=False)
    rsi_14: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ModelPredictionRecord(Base):
    """Audit log of ML direction predictions served by the API."""

    __tablename__ = "model_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    as_of_date: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    latest_close: Mapped[float] = mapped_column(Float, nullable=False)
    latest_pattern: Mapped[str] = mapped_column(String(64), nullable=False)
    predicted_direction: Mapped[str] = mapped_column(String(32), nullable=False)
    bullish_probability_pct: Mapped[float] = mapped_column(Float, nullable=False)
    bearish_probability_pct: Mapped[float] = mapped_column(Float, nullable=False)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
