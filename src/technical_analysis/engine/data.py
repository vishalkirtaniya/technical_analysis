import pandas as pd

from ..db import get_client

PAGE = 1000


def get_stock_id(symbol: str) -> int:
    res = get_client().table("stocks").select("id").eq("symbol", symbol).execute()
    if not res.data:
        raise ValueError(f"Unknown symbol: {symbol}")
    return res.data[0]["id"]


def load_prices(symbol: str) -> pd.DataFrame:
    stock_id = get_stock_id(symbol)
    db = get_client()
    rows, start = [], 0
    while True:
        res = (
            db.table("price_history")
            .select("ts,open,high,low,close,volume")
            .eq("stock_id", stock_id)
            .order("ts")
            .range(start, start + PAGE - 1)
            .execute()
        )
        rows.extend(res.data)
        if len(res.data) < PAGE:
            break
        start += PAGE

    df = pd.DataFrame(rows)
    # Stored as UTC; convert back to IST dates so each candle is one trading day
    ts = pd.to_datetime(df["ts"], utc=True).dt.tz_convert("Asia/Kolkata")
    df.index = ts.dt.tz_localize(None).dt.normalize()
    df.index.name = "datetime"
    return df[["open", "high", "low", "close", "volume"]].astype(float)
