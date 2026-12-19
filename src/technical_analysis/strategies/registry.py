import hashlib
import itertools
import json
from dataclasses import dataclass
from typing import Callable, Iterator

from .library import (
    BollingerReversion,
    DonchianBreakout,
    MacdCross,
    RsiReversion,
    SmaCross,
)
from .library_extra import (
    AdxTrend,
    AroonTrend,
    AwesomeOsc,
    CciReversion,
    EmaCross,
    KeltnerBreakout,
    MaRibbon,
    ParabolicSar,
    PriceSmaTrend,
    RocMomentum,
    RsiTrendFilter,
    StochasticCross,
    Supertrend,
    VolumeBreakout,
    WilliamsRReversion,
    ZscoreReversion,
)


def _always(_: dict) -> bool:
    return True


@dataclass(frozen=True)
class StrategySpec:
    name: str
    cls: type
    param_space: dict[str, list]
    constraint: Callable[[dict], bool] = _always

    def grid(self) -> Iterator[dict]:
        keys = list(self.param_space)
        for combo in itertools.product(*self.param_space.values()):
            params = dict(zip(keys, combo))
            if self.constraint(params):
                yield params


def params_hash(params: dict) -> str:
    return hashlib.sha1(json.dumps(params, sort_keys=True).encode()).hexdigest()


SPECS: dict[str, StrategySpec] = {
    s.name: s
    for s in [
        # --- original 5 (unchanged) ---
        StrategySpec(
            "sma_cross",
            SmaCross,
            {"fast": [5, 10, 15, 20], "slow": [30, 50, 100, 150]},
            lambda p: p["fast"] < p["slow"],
        ),
        StrategySpec(
            "rsi_reversion",
            RsiReversion,
            {
                "period": [7, 14, 21],
                "oversold": [20, 25, 30, 35],
                "overbought": [65, 70, 75, 80],
            },
        ),
        StrategySpec(
            "macd_cross",
            MacdCross,
            {"fast": [8, 12, 16], "slow": [21, 26, 34], "signal_period": [7, 9, 12]},
            lambda p: p["fast"] < p["slow"],
        ),
        StrategySpec(
            "bollinger_reversion",
            BollingerReversion,
            {"period": [10, 20, 30], "devfactor": [1.5, 2.0, 2.5]},
        ),
        StrategySpec(
            "donchian_breakout",
            DonchianBreakout,
            {"entry_period": [10, 20, 55], "exit_period": [5, 10, 20]},
        ),
        # --- new 16 ---
        StrategySpec(
            "ema_cross",
            EmaCross,
            {"fast": [5, 9, 12, 20], "slow": [26, 50, 100, 200]},
            lambda p: p["fast"] < p["slow"],
        ),
        StrategySpec(
            "price_sma_trend",
            PriceSmaTrend,
            {"period": [20, 50, 100, 150, 200], "band": [0.0, 0.01, 0.02]},
        ),
        StrategySpec(
            "supertrend",
            Supertrend,
            {"period": [7, 10, 14, 20], "mult": [2.0, 2.5, 3.0, 4.0]},
        ),
        StrategySpec(
            "stochastic_cross",
            StochasticCross,
            {"period": [9, 14, 21], "lower": [20, 30, 40], "upper": [70, 80, 90]},
        ),
        StrategySpec(
            "adx_trend",
            AdxTrend,
            {"period": [10, 14, 20], "adx_min": [15, 20, 25, 30]},
        ),
        StrategySpec(
            "cci_reversion",
            CciReversion,
            {"period": [14, 20, 30], "entry": [80, 100, 150], "exit_level": [0, 100]},
        ),
        StrategySpec(
            "williams_r",
            WilliamsRReversion,
            {
                "period": [10, 14, 21],
                "oversold": [-90, -80, -70],
                "overbought": [-30, -20, -10],
            },
        ),
        StrategySpec(
            "roc_momentum",
            RocMomentum,
            {"period": [10, 20, 60, 120], "entry": [0.0, 0.03, 0.06]},
        ),
        StrategySpec(
            "aroon_trend",
            AroonTrend,
            {"period": [14, 25, 50], "threshold": [30, 50, 70]},
        ),
        StrategySpec(
            "keltner_breakout",
            KeltnerBreakout,
            {"period": [10, 20, 40], "mult": [1.0, 1.5, 2.0, 2.5]},
        ),
        StrategySpec(
            "ma_ribbon",
            MaRibbon,
            {"fast": [5, 10, 20], "medium": [30, 50], "slow": [100, 150, 200]},
        ),
        StrategySpec(
            "volume_breakout",
            VolumeBreakout,
            {
                "entry_period": [20, 55],
                "vol_mult": [1.2, 1.5, 2.0],
                "exit_period": [10, 20],
            },
        ),
        StrategySpec(
            "parabolic_sar",
            ParabolicSar,
            {"af": [0.01, 0.02, 0.03], "afmax": [0.1, 0.2, 0.3]},
        ),
        StrategySpec(
            "zscore_reversion",
            ZscoreReversion,
            {
                "period": [10, 20, 50],
                "entry": [1.0, 1.5, 2.0, 2.5],
                "exit_level": [0.0, 0.5],
            },
        ),
        StrategySpec(
            "awesome_osc",
            AwesomeOsc,
            {"fast": [3, 5, 8], "slow": [21, 34, 50]},
        ),
        StrategySpec(
            "rsi_trend_filter",
            RsiTrendFilter,
            {
                "rsi_period": [2, 5, 14],
                "oversold": [10, 20, 30],
                "trend": [100, 200],
                "exit_level": [50, 70],
            },
        ),
    ]
}


def sync_to_db() -> dict[str, int]:
    """Upsert strategies into Supabase and return {name: id}."""
    from ..db import get_client

    db = get_client()
    ids = {}
    for name, spec in SPECS.items():
        res = (
            db.table("strategies")
            .upsert({"name": name, "param_space": spec.param_space}, on_conflict="name")
            .execute()
        )
        ids[name] = res.data[0]["id"]
    return ids
