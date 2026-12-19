from functools import lru_cache

import pandas as pd

from ..config import settings
from ..db import fetch_all, get_client
from ..metrics.calc import _num, equity_metrics, trade_metrics
from ..strategies.registry import SPECS
from .data import load_prices
from .single import run_single


@lru_cache(maxsize=4)
def _full_data(symbol: str) -> pd.DataFrame:
    return load_prices(symbol)


def _ist_dates(ts_list: list[str]) -> pd.DatetimeIndex:
    # Backtrader stamps daily bars at 23:59:59 IST; normalize to the trading date
    idx = pd.to_datetime(ts_list, utc=True, format="ISO8601")
    return idx.tz_convert("Asia/Kolkata").tz_localize(None).normalize()


def _validate(df: pd.DataFrame, spec, params: dict) -> dict:
    n = settings.holdout_days
    res = run_single(df, spec.cls, params, settings.start_cash, settings.commission)

    holdout_start = df.index[-n]
    curve = pd.Series(
        [v for _, v in res.values],
        index=pd.DatetimeIndex([pd.Timestamp(ts) for ts, _ in res.values]).normalize(),
    )
    start_val = curve[curve.index < holdout_start].iloc[-1]  # last training close
    end_val = curve.iloc[-1]
    week_return = end_val / start_val - 1
    benchmark = df["close"].iloc[-1] / df["close"].iloc[-n - 1] - 1
    week_trades = sum(
        1 for t in res.trades if pd.Timestamp(t["ts"]).normalize() >= holdout_start
    )
    return {
        "passed": bool(week_return >= settings.min_week_return),
        "week_return": _num(week_return),
        "benchmark_return": _num(benchmark),
        "week_trades": week_trades,
    }


def _metrics(df: pd.DataFrame, run_id: str) -> dict:
    rows = fetch_all("portfolio_values", "ts,value", {"run_id": run_id}, order="ts")
    curve = pd.Series(
        [r["value"] for r in rows], index=_ist_dates([r["ts"] for r in rows])
    )
    trades = fetch_all(
        "trade_logs", "ts,side,price,qty", {"run_id": run_id}, order="ts"
    )

    close = df["close"].loc[curve.index[0] : curve.index[-1]]
    buy_hold = close.iloc[-1] / close.iloc[0] - 1

    return {
        **equity_metrics(curve, settings.risk_free_rate),
        **trade_metrics(trades, settings.commission),
        "buy_hold_return": _num(buy_hold),
    }


def evaluate(row: dict) -> dict:
    """row: a best_params record with embedded strategies(name) and stocks(symbol)."""
    spec = SPECS[row["strategies"]["name"]]
    df = _full_data(row["stocks"]["symbol"])

    validation = _validate(df, spec, row["params"])
    metrics = _metrics(df, row["run_id"])

    db = get_client()
    db.table("validation_results").upsert(
        {"best_params_id": row["id"], **validation}, on_conflict="best_params_id"
    ).execute()
    db.table("strategy_metrics").upsert(
        {"best_params_id": row["id"], **metrics}, on_conflict="best_params_id"
    ).execute()
    return {"row": row, **validation, **metrics}
