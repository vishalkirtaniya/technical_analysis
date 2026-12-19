import logging

import pandas as pd

from ..db import get_client

log = logging.getLogger(__name__)
CHUNK = 1000


def upsert_stock(symbol: str) -> int:
    db = get_client()
    res = (
        db.table("stocks")
        .upsert({"symbol": symbol, "name": symbol}, on_conflict="symbol")
        .execute()
    )
    return res.data[0]["id"]


def upsert_prices(stock_id: int, df: pd.DataFrame) -> int:
    db = get_client()
    rows = [
        {
            "stock_id": stock_id,
            "ts": ts.isoformat(),
            "open": float(r.open),
            "high": float(r.high),
            "low": float(r.low),
            "close": float(r.close),
            "volume": int(r.volume),
        }
        for ts, r in df.iterrows()
    ]
    for i in range(0, len(rows), CHUNK):
        db.table("price_history").upsert(
            rows[i : i + CHUNK], on_conflict="stock_id,ts"
        ).execute()
    return len(rows)
