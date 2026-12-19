import logging
import os
import threading
from pathlib import Path
import pandas as pd
import yfinance as yf

from backend.app.core.config import DATA_DIR, DEFAULT_TICKER, FETCH_PERIOD

logger = logging.getLogger(__name__)


def _write_csv_atomic(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
    df.to_csv(tmp_path, index=False)
    os.replace(tmp_path, path)


def fetch_stock_data(ticker: str = DEFAULT_TICKER, period: str = FETCH_PERIOD, interval: str = "1d") -> pd.DataFrame:
    """Downloads historical OHLCV data for a stock via yfinance and cleans it."""
    symbol = ticker.strip().upper()
    logger.info("Downloading %s of %s data for %s...", period, interval, symbol)

    df = yf.download(symbol, period=period, interval=interval, progress=False)
    if df is None or df.empty:
        logger.warning("No market data returned by yfinance for %s.", symbol)
        return pd.DataFrame()

    # Flatten column headers if yfinance returns multi-level columns
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.reset_index()
    if "Date" not in df.columns:
        logger.warning("Downloaded DataFrame for %s is missing 'Date' column.", symbol)
        return pd.DataFrame()

    required_cols = ["Date", "Open", "High", "Low", "Close", "Volume"]
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        logger.warning("Downloaded DataFrame for %s is missing columns: %s", symbol, missing)
        return pd.DataFrame()

    df = df[required_cols].copy()
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")
    df = df.dropna(subset=["Date", "Open", "High", "Low", "Close", "Volume"])
    # Remove invalid/negative prices, broken OHLC bounds, and zero-volume holiday artifacts
    df = df[
        (df["Open"] > 0)
        & (df["High"] > 0)
        & (df["Low"] > 0)
        & (df["Close"] > 0)
        & (df["High"] >= df["Low"])
        & (df["Volume"] > 0)
    ]
    df = df.drop_duplicates(subset=["Date"], keep="last")
    df = df.sort_values("Date").reset_index(drop=True)

    logger.info("Downloaded %d clean OHLCV rows for %s.", len(df), symbol)
    return df


def save_raw_data(df: pd.DataFrame, ticker: str, data_dir: Path = DATA_DIR) -> str:
    """Saves raw OHLCV DataFrame atomically to ml_pipeline/data/{ticker}_raw.csv."""
    slug = ticker.strip().lower()
    file_path = data_dir / f"{slug}_raw.csv"
    _write_csv_atomic(df, file_path)
    logger.info("Saved raw data to: %s", file_path)
    return str(file_path)


if __name__ == "__main__":
    import argparse
    from backend.app.core.config import setup_logging

    setup_logging()
    parser = argparse.ArgumentParser(description="Fetch and cache raw OHLCV data for a ticker.")
    parser.add_argument("--ticker", default=DEFAULT_TICKER)
    parser.add_argument("--period", default=FETCH_PERIOD)
    parser.add_argument("--interval", default="1d")
    args = parser.parse_args()

    stock_df = fetch_stock_data(ticker=args.ticker, period=args.period, interval=args.interval)
    if not stock_df.empty:
        print(stock_df.tail())
        save_raw_data(stock_df, args.ticker)
