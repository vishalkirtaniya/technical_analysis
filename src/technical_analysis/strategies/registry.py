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
            {
                "fast": [8, 12, 16],
                "slow": [21, 26, 34],
                "signal_period": [7, 9, 12],
            },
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
