from dataclasses import dataclass

import backtrader as bt
import pandas as pd


@dataclass
class RunResult:
    final_value: float
    trades: list[dict]
    values: list[tuple]


def run_single(
    df: pd.DataFrame,
    strategy_cls: type,
    params: dict,
    cash: float,
    commission: float,
) -> RunResult:
    cerebro = bt.Cerebro(stdstats=False)  # stdstats off = faster
    cerebro.broker.setcash(cash)
    cerebro.broker.setcommission(commission=commission)
    cerebro.adddata(bt.feeds.PandasData(dataname=df))
    # Invest ~95% of cash per entry, whole shares only
    cerebro.addsizer(bt.sizers.PercentSizer, percents=95, retint=True)
    cerebro.addstrategy(strategy_cls, **params)

    strat = cerebro.run()[0]
    return RunResult(
        final_value=float(cerebro.broker.getvalue()),
        trades=strat.trade_log,
        values=strat.value_log,
    )
