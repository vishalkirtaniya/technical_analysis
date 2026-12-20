import backtrader as bt

from .base import BaseStrategy


class SmaCross(BaseStrategy):
    params = dict(fast=10, slow=30)

    def __init__(self):
        super().__init__()
        fast = bt.ind.SMA(period=self.p.fast)
        slow = bt.ind.SMA(period=self.p.slow)
        self.cross = bt.ind.CrossOver(fast, slow)

    def decide(self):
        if self.cross[0] > 0:
            return 1
        if self.cross[0] < 0:
            return -1
        return 0


class RsiReversion(BaseStrategy):
    params = dict(period=14, oversold=30, overbought=70)

    def __init__(self):
        super().__init__()
        self.rsi = bt.ind.RSI(period=self.p.period)

    def decide(self):
        if self.rsi[0] < self.p.oversold:
            return 1
        if self.rsi[0] > self.p.overbought:
            return -1
        return 0


class MacdCross(BaseStrategy):
    params = dict(fast=12, slow=26, signal_period=9)

    def __init__(self):
        super().__init__()
        macd = bt.ind.MACD(
            period_me1=self.p.fast,
            period_me2=self.p.slow,
            period_signal=self.p.signal_period,
        )
        self.cross = bt.ind.CrossOver(macd.macd, macd.signal)

    def decide(self):
        if self.cross[0] > 0:
            return 1
        if self.cross[0] < 0:
            return -1
        return 0


class BollingerReversion(BaseStrategy):
    params = dict(period=20, devfactor=2.0)

    def __init__(self):
        super().__init__()
        self.bb = bt.ind.BollingerBands(
            period=self.p.period, devfactor=self.p.devfactor
        )

    def decide(self):
        close = self.data.close[0]
        if close < self.bb.lines.bot[0]:
            return 1
        if close > self.bb.lines.mid[0]:
            return -1
        return 0


class DonchianBreakout(BaseStrategy):
    params = dict(entry_period=20, exit_period=10)

    def __init__(self):
        super().__init__()
        # Delay by one bar so today's close is compared to *prior* highs/lows
        self.hi = bt.ind.Highest(self.data.high(-1), period=self.p.entry_period)
        self.lo = bt.ind.Lowest(self.data.low(-1), period=self.p.exit_period)

    def decide(self):
        close = self.data.close[0]
        if close > self.hi[0]:
            return 1
        if close < self.lo[0]:
            return -1
        return 0
