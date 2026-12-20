from dataclasses import dataclass

from ..db import get_client

PAGE = 1000


@dataclass(frozen=True)
class Job:
    strategy: str
    strategy_id: int
    symbol: str
    stock_id: int


def _done_pairs() -> set[tuple[int, int]]:
    db = get_client()
    done, start = set(), 0
    while True:
        res = (
            db.table("best_params")
            .select("strategy_id,stock_id")
            .range(start, start + PAGE - 1)
            .execute()
        )
        done.update((r["strategy_id"], r["stock_id"]) for r in res.data)
        if len(res.data) < PAGE:
            return done
        start += PAGE


def build_jobs(
    strategy_ids: dict[str, int],
    symbols: list[str] | None = None,
    strategies: list[str] | None = None,
) -> tuple[list[Job], int]:
    """Returns (pending jobs, number skipped because already done)."""
    db = get_client()
    stocks = {
        r["symbol"]: r["id"]
        for r in db.table("stocks").select("id,symbol").execute().data
    }
    if symbols:
        stocks = {s: i for s, i in stocks.items() if s in symbols}
    names = strategies or list(strategy_ids)

    done = _done_pairs()
    jobs, skipped = [], 0
    for name in names:
        for symbol, stock_id in stocks.items():
            if (strategy_ids[name], stock_id) in done:
                skipped += 1
            else:
                jobs.append(Job(name, strategy_ids[name], symbol, stock_id))
    return jobs, skipped
