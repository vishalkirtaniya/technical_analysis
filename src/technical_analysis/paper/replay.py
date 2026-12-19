from datetime import date, datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

import pandas as pd

from ..config import settings
from ..db import get_client
from ..engine.data import load_prices
from ..engine.single import run_single
from ..strategies.registry import SPECS

IST = ZoneInfo("Asia/Kolkata")
CHUNK = 500


@lru_cache(maxsize=4)
def _prices(symbol: str) -> pd.DataFrame:
    return load_prices(symbol)


def _completed_candles(df: pd.DataFrame) -> pd.DataFrame:
    """Drop today's candle before 16:00 IST: it may still be a partial bar."""
    now = datetime.now(IST)
    if now.hour < 16 and df.index[-1].date() >= now.date():
        return df.iloc[:-1]
    return df


def _upsert(table: str, rows: list[dict], conflict: str) -> None:
    db = get_client()
    for i in range(0, len(rows), CHUNK):
        db.table(table).upsert(rows[i : i + CHUNK], on_conflict=conflict).execute()


def replay_account(acct: dict) -> dict:
    spec = SPECS[acct["strategies"]["name"]]
    symbol = acct["stocks"]["symbol"]
    started = date.fromisoformat(acct["started_on"])
    aid = acct["id"]

    df = _completed_candles(_prices(symbol))
    closes = df["close"].to_dict()  # keyed by normalized Timestamp
    last_day = df.index[-1].date()

    params = {**acct["params"], "trade_from": started}
    res = run_single(df, spec.cls, params, acct["capital"], settings.commission)

    # Fills since the account started
    signed: dict[date, int] = {}
    trade_rows = []
    for t in res.trades:
        d = pd.Timestamp(t["ts"]).date()
        if d < started:
            continue
        signed[d] = signed.get(d, 0) + (t["qty"] if t["side"] == "buy" else -t["qty"])
        trade_rows.append(
            {
                "account_id": aid,
                "trade_date": d.isoformat(),
                "side": t["side"],
                "price": t["price"],
                "qty": t["qty"],
            }
        )

    # Daily equity; cash is derived as equity - shares * close
    shares, equity_rows = 0, []
    for ts, value in res.values:
        d = pd.Timestamp(ts).date()
        if d < started:
            continue
        shares += signed.get(d, 0)
        close = float(closes[pd.Timestamp(d)])
        equity_rows.append(
            {
                "account_id": aid,
                "d": d.isoformat(),
                "equity": float(value),
                "cash": float(value - shares * close),
                "shares": shares,
                "close": close,
            }
        )

    _upsert("paper_trades", trade_rows, "account_id,trade_date,side")
    _upsert("paper_equity", equity_rows, "account_id,d")

    # Pending order = tomorrow's signal (only if the account is already live)
    pending = res.pending if last_day >= started else None
    if pending:
        _upsert(
            "signals",
            [
                {
                    "account_id": aid,
                    "signal_date": last_day.isoformat(),
                    "side": pending,
                    "ref_price": float(closes[pd.Timestamp(last_day)]),
                }
            ],
            "account_id,signal_date",
        )

    return {
        "equity": equity_rows[-1]["equity"] if equity_rows else acct["capital"],
        "capital": acct["capital"],
        "fills_today": sum(
            1 for r in trade_rows if r["trade_date"] == last_day.isoformat()
        ),
        "pending": pending,
        "last_day": last_day,
    }
