"""
Honest chronological out-of-sample backtest comparing predicted next-day direction
against actual returns on the unseen 20% test split (excludes transaction costs and slippage).

DISCLAIMER: Predictions are historical probability estimates for educational analytics only,
not financial advice or guaranteed trading returns.
"""
import argparse
import json
from sklearn.metrics import accuracy_score

from backend.app.core.config import DEFAULT_TICKER, setup_logging
from backend.app.services.feature_engineer import FEATURE_COLS
from backend.app.services.market_service import (
    DISCLAIMER,
    build_candidate_models,
    ensure_ticker_data,
)


def run_backtest(ticker: str = DEFAULT_TICKER) -> dict:
    symbol, df = ensure_ticker_data(ticker, sync_db=False)
    split_index = int(len(df) * 0.8)

    X = df[FEATURE_COLS]
    y = df["Target"].astype(int)

    X_train, X_test = X.iloc[:split_index], X.iloc[split_index:]
    y_train, y_test = y.iloc[:split_index], y.iloc[split_index:]

    # Next-day close-to-close return aligned to row t for strategy evaluation ONLY
    next_returns = (df["Close"].shift(-1) / df["Close"] - 1.0).iloc[split_index:].fillna(0.0)
    buy_hold_return = float((1.0 + next_returns).prod() - 1.0)

    summaries = []
    for name, model in build_candidate_models():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        hit_rate = float(accuracy_score(y_test, preds))

        # Long-only simulation: stay invested on days predicted UP (1), cash (0%) otherwise
        strat_returns = next_returns.values * preds
        cumulative_return = float((1.0 + strat_returns).prod() - 1.0)
        signals_up = int(preds.sum())
        wins = int(((preds == 1) & (y_test.values == 1)).sum())

        summaries.append({
            "model": name,
            "directional_hit_rate": round(hit_rate, 4),
            "long_signals": signals_up,
            "winning_long_signals": wins,
            "strategy_cumulative_return_pct": round(cumulative_return * 100, 2),
            "buy_and_hold_return_pct": round(buy_hold_return * 100, 2),
            "excess_return_pct": round((cumulative_return - buy_hold_return) * 100, 2),
        })

    return {
        "ticker": symbol,
        "test_rows": int(len(X_test)),
        "test_start": str(df["Date"].iloc[split_index]),
        "test_end": str(df["Date"].iloc[-1]),
        "assumptions": "Long-only next-day close-to-close simulation; excludes fees, taxes, and slippage.",
        "disclaimer": DISCLAIMER,
        "results": summaries,
    }


if __name__ == "__main__":
    setup_logging()
    parser = argparse.ArgumentParser(description="Run chronological directional backtest.")
    parser.add_argument("--ticker", default=DEFAULT_TICKER)
    args = parser.parse_args()
    print(json.dumps(run_backtest(args.ticker), indent=2))
