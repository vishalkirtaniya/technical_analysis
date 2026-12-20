import logging

import pandas as pd
import yfinance as yf
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import settings
from .nifty50 import to_yf

log = logging.getLogger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=20))
def fetch_history(symbol: str) -> pd.DataFrame:
    """Daily OHLCV, split/dividend adjusted. Raises if nothing comes back."""
    df = yf.Ticker(to_yf(symbol)).history(
        period=f"{settings.history_years}y",
        interval="1d",
        auto_adjust=True,
    )
    if df.empty:
        raise ValueError(f"No data returned for {symbol}")

    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
    df.columns = ["open", "high", "low", "close", "volume"]
    df.index = pd.to_datetime(df.index).tz_convert("UTC")
    df.index.name = "ts"
    return df
