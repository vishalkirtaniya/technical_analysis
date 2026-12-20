import logging
from functools import lru_cache

import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import settings
from ..db import get_client
from ..strategies.registry import SPECS, params_hash
from .data import load_prices
from .jobs import Job
from .single import run_single

log = logging.getLogger(__name__)
CHUNK = 500


def _iso(dt) -> str:
    """Naive IST trading date -> tz-aware ISO string (matches price_history)."""
    return pd.Timestamp(dt).tz_localize("Asia/Kolkata").isoformat()


@lru_cache(maxsize=4)  # per-process cache: same stock is reused across strategies
def _train_data(symbol: str) -> pd.DataFrame:
    df = load_prices(symbol)
    return df.iloc[: -settings.holdout_days]


def _chunks(rows: list, n: int = CHUNK):
    for i in range(0, len(rows), n):
        yield rows[i : i + n]


def run_job(job: Job) -> dict:
    spec = SPECS[job.strategy]
    df = _train_data(job.symbol)

    # 1. Run the whole parameter grid
    results = []
    for params in spec.grid():
        res = run_single(df, spec.cls, params, settings.start_cash, settings.commission)
        results.append((params, res))

    db = get_client()

    # 2. One summary row per parameter set
    run_rows = [
        {
            "strategy_id": job.strategy_id,
            "stock_id": job.stock_id,
            "params": params,
            "params_hash": params_hash(params),
            "final_value": res.final_value,
        }
        for params, res in results
    ]
    run_ids: dict[str, str] = {}
    for chunk in _chunks(run_rows):
        out = (
            db.table("backtest_runs")
            .upsert(chunk, on_conflict="strategy_id,stock_id,params_hash")
            .execute()
        )
        run_ids.update({r["params_hash"]: r["id"] for r in out.data})

    # 3. Best = highest final value among runs that actually traded
    traded = [(p, r) for p, r in results if r.trades]
    if not traded:
        return {"job": job, "runs": len(results), "best": None}
    best_params, best = max(traded, key=lambda x: x[1].final_value)
    run_id = run_ids[params_hash(best_params)]

    # 4. Full trade log + portfolio curve for the best run only
    db.table("trade_logs").delete().eq("run_id", run_id).execute()
    trade_rows = [
        {
            "run_id": run_id,
            "ts": _iso(t["ts"]),
            "side": t["side"],
            "price": t["price"],
            "qty": t["qty"],
        }
        for t in best.trades
    ]
    for chunk in _chunks(trade_rows):
        db.table("trade_logs").insert(chunk).execute()

    value_rows = [
        {"run_id": run_id, "ts": _iso(ts), "value": v} for ts, v in best.values
    ]
    for chunk in _chunks(value_rows):
        db.table("portfolio_values").upsert(chunk, on_conflict="run_id,ts").execute()

    # 5. Record the winner
    db.table("best_params").upsert(
        {
            "strategy_id": job.strategy_id,
            "stock_id": job.stock_id,
            "run_id": run_id,
            "params": best_params,
            "best_value": best.final_value,
        },
        on_conflict="strategy_id,stock_id",
    ).execute()

    return {
        "job": job,
        "runs": len(results),
        "best": best.final_value,
        "params": best_params,
        "trades": len(best.trades),
    }


# Writes are idempotent (upserts), so retrying a whole job is safe.
_run_with_retry = retry(
    stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=30), reraise=True
)(run_job)


def execute(job: Job) -> dict:
    return _run_with_retry(job)
