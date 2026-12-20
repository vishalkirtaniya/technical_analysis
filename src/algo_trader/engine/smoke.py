import sys

from ..config import settings
from ..strategies.registry import SPECS
from .data import load_prices
from .single import run_single


def main(symbol: str = "RELIANCE", strategy: str = "sma_cross") -> None:
    df = load_prices(symbol)
    spec = SPECS[strategy]
    print(f"{symbol}: {len(df)} candles, {df.index[0].date()} to {df.index[-1].date()}")
    print(f"{strategy}: {sum(1 for _ in spec.grid())} parameter sets")

    params = next(iter(spec.grid()))
    res = run_single(df, spec.cls, params, settings.start_cash, settings.commission)

    buy_hold = settings.start_cash * df["close"].iloc[-1] / df["close"].iloc[0]
    print(f"params:      {params}")
    print(f"final value: {res.final_value:,.0f}  (buy & hold: {buy_hold:,.0f})")
    print(f"trades:      {len(res.trades)} fills, {len(res.values)} daily values")
    print(f"first fills: {res.trades[:2]}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
