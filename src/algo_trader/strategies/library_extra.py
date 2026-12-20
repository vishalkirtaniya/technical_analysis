import backtrader as bt

from .base import BaseStrategy


def _sign(x: float) -> int:
    return (x > 0) - (x < 0)


# ---------- Trend following ----------


class EmaCross(BaseStrategy):
    params = dict(fast=9, slow=26)

    def __init__(self):
        super().__init__()
        self.cross = bt.ind.CrossOver(
            bt.ind.EMA(period=self.p.fast), bt.ind.EMA(period=self.p.slow)
        )

    def decide(self):
        return _sign(self.cross[0])


class PriceSmaTrend(BaseStrategy):
    """Long while price is above its SMA (with an optional dead-band)."""

    params = dict(period=50, band=0.0)

    def __init__(self):
        super().__init__()
        self.sma = bt.ind.SMA(period=self.p.period)

    def decide(self):
        close, sma = self.data.close[0], self.sma[0]
        if close > sma * (1 + self.p.band):
            return 1
        if close < sma * (1 - self.p.band):
            return -1
        return 0


class MaRibbon(BaseStrategy):
    """Long when fast > medium > slow SMA; exit when fast drops below medium."""

    params = dict(fast=10, medium=50, slow=150)

    def __init__(self):
        super().__init__()
        self.f = bt.ind.SMA(period=self.p.fast)
        self.m = bt.ind.SMA(period=self.p.medium)
        self.s = bt.ind.SMA(period=self.p.slow)

    def decide(self):
        if self.f[0] > self.m[0] > self.s[0]:
            return 1
        if self.f[0] < self.m[0]:
            return -1
        return 0


class Supertrend(BaseStrategy):
    """ATR-band trend flipper. State is updated in next() so it works in any run mode."""

    params = dict(period=10, mult=3.0)

    def __init__(self):
        super().__init__()
        self.atr = bt.ind.ATR(self.data, period=self.p.period)
        self.st_upper = None
        self.st_lower = None
        self.st_dir = 1

    def _step(self):
        hl2 = (self.data.high[0] + self.data.low[0]) / 2
        bu = hl2 + self.p.mult * self.atr[0]
        bl = hl2 - self.p.mult * self.atr[0]
        close = self.data.close[0]

        if self.st_upper is None:  # first bar after warmup
            self.st_upper, self.st_lower = bu, bl
            self.st_dir = 1 if close >= hl2 else -1
            return

        prev_close = self.data.close[-1]
        if bu < self.st_upper or prev_close > self.st_upper:
            self.st_upper = bu
        if bl > self.st_lower or prev_close < self.st_lower:
            self.st_lower = bl

        if self.st_dir == 1 and close < self.st_lower:
            self.st_dir = -1
        elif self.st_dir == -1 and close > self.st_upper:
            self.st_dir = 1

    def next(self):
        self._step()
        super().next()

    def decide(self):
        return 1 if self.st_dir > 0 else -1


class AdxTrend(BaseStrategy):
    params = dict(period=14, adx_min=20)

    def __init__(self):
        super().__init__()
        self.dm = bt.ind.DirectionalMovement(period=self.p.period)

    def decide(self):
        dm = self.dm
        if dm.adx[0] > self.p.adx_min and dm.plusDI[0] > dm.minusDI[0]:
            return 1
        if dm.minusDI[0] > dm.plusDI[0]:
            return -1
        return 0


class AroonTrend(BaseStrategy):
    params = dict(period=25, threshold=50)

    def __init__(self):
        super().__init__()
        self.osc = bt.ind.AroonOscillator(period=self.p.period)

    def decide(self):
        if self.osc[0] > self.p.threshold:
            return 1
        if self.osc[0] < 0:
            return -1
        return 0


class ParabolicSar(BaseStrategy):
    params = dict(af=0.02, afmax=0.2)

    def __init__(self):
        super().__init__()
        self.sar = bt.ind.ParabolicSAR(af=self.p.af, afmax=self.p.afmax)

    def decide(self):
        return 1 if self.data.close[0] > self.sar[0] else -1


class AwesomeOsc(BaseStrategy):
    """Long while the Awesome Oscillator is above zero."""

    params = dict(fast=5, slow=34)

    def __init__(self):
        super().__init__()
        self.ao = bt.ind.AwesomeOscillator(fast=self.p.fast, slow=self.p.slow)

    def decide(self):
        return 1 if self.ao[0] > 0 else -1


# ---------- Momentum / breakout ----------


class RocMomentum(BaseStrategy):
    """Rate of change as a fraction (0.03 = +3% over `period` bars)."""

    params = dict(period=20, entry=0.0)

    def __init__(self):
        super().__init__()
        self.mom = self.data.close / self.data.close(-self.p.period) - 1.0

    def decide(self):
        if self.mom[0] > self.p.entry:
            return 1
        if self.mom[0] < 0:
            return -1
        return 0


class KeltnerBreakout(BaseStrategy):
    params = dict(period=20, mult=2.0)

    def __init__(self):
        super().__init__()
        self.mid = bt.ind.EMA(period=self.p.period)
        self.atr = bt.ind.ATR(period=self.p.period)

    def decide(self):
        close = self.data.close[0]
        if close > self.mid[0] + self.p.mult * self.atr[0]:
            return 1
        if close < self.mid[0]:
            return -1
        return 0


class VolumeBreakout(BaseStrategy):
    """Donchian-style breakout that also needs a volume surge."""

    params = dict(entry_period=20, vol_mult=1.5, exit_period=10)

    def __init__(self):
        super().__init__()
        self.hi = bt.ind.Highest(self.data.high(-1), period=self.p.entry_period)
        self.lo = bt.ind.Lowest(self.data.low(-1), period=self.p.exit_period)
        self.vol_ma = bt.ind.SMA(self.data.volume, period=20)

    def decide(self):
        close = self.data.close[0]
        if (
            close > self.hi[0]
            and self.data.volume[0] > self.p.vol_mult * self.vol_ma[0]
        ):
            return 1
        if close < self.lo[0]:
            return -1
        return 0


# ---------- Mean reversion ----------


class StochasticCross(BaseStrategy):
    params = dict(period=14, lower=20, upper=80)

    def __init__(self):
        super().__init__()
        st = bt.ind.Stochastic(period=self.p.period, period_dfast=3, period_dslow=3)
        self.k, self.d = st.percK, st.percD
        self.cross = bt.ind.CrossOver(self.k, self.d)

    def decide(self):
        if self.cross[0] > 0 and self.k[0] < self.p.lower:
            return 1
        if self.k[0] > self.p.upper:
            return -1
        return 0


class CciReversion(BaseStrategy):
    params = dict(period=20, entry=100, exit_level=0)

    def __init__(self):
        super().__init__()
        self.cci = bt.ind.CCI(period=self.p.period)

    def decide(self):
        if self.cci[0] < -self.p.entry:
            return 1
        if self.cci[0] > self.p.exit_level:
            return -1
        return 0


class WilliamsRReversion(BaseStrategy):
    """Williams %R lives in [-100, 0]; oversold is near -100."""

    params = dict(period=14, oversold=-80, overbought=-20)

    def __init__(self):
        super().__init__()
        self.r = bt.ind.WilliamsR(period=self.p.period)

    def decide(self):
        if self.r[0] < self.p.oversold:
            return 1
        if self.r[0] > self.p.overbought:
            return -1
        return 0


class ZscoreReversion(BaseStrategy):
    params = dict(period=20, entry=2.0, exit_level=0.0)

    def __init__(self):
        super().__init__()
        self.sma = bt.ind.SMA(period=self.p.period)
        self.std = bt.ind.StdDev(period=self.p.period)

    def decide(self):
        if self.std[0] <= 0:
            return 0
        z = (self.data.close[0] - self.sma[0]) / self.std[0]
        if z < -self.p.entry:
            return 1
        if z > self.p.exit_level:
            return -1
        return 0


class RsiTrendFilter(BaseStrategy):
    """Buy short-term RSI dips, but only while price is above its long SMA."""

    params = dict(rsi_period=5, oversold=20, trend=200, exit_level=60)

    def __init__(self):
        super().__init__()
        self.rsi = bt.ind.RSI(period=self.p.rsi_period)
        self.sma = bt.ind.SMA(period=self.p.trend)

    def decide(self):
        if self.data.close[0] < self.sma[0]:
            return -1  # trend broken
        if self.rsi[0] < self.p.oversold:
            return 1
        if self.rsi[0] > self.p.exit_level:
            return -1
        return 0
