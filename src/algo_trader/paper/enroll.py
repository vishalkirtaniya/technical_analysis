import argparse
import logging
from collections import Counter, defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo

from ..config import settings
from ..db import fetch_all, get_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("enroll")
IST = ZoneInfo("Asia/Kolkata")
CHUNK = 200


def _one(x):
    """PostgREST returns an object or a one-item list for to-one embeds."""
    if isinstance(x, list):
        return x[0] if x else None
    return x


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", help="YYYY-MM-DD (default: today, IST)")
    args = ap.parse_args()
    started = date.fromisoformat(args.start) if args.start else datetime.now(IST).date()

    existing = {
        r["best_params_id"]
        for r in fetch_all("paper_accounts", "best_params_id", order="id")
    }
    rows = fetch_all(
        "best_params",
        "id,strategy_id,stock_id,params,validation_results(passed),strategy_metrics(sharpe)",
        order="id",
    )

    # Candidates: passed validation, Sharpe above the floor; best K per stock
    by_stock: dict[int, list] = defaultdict(list)
    for r in rows:
        v, m = _one(r["validation_results"]), _one(r["strategy_metrics"])
        if not v or not m or not v["passed"] or m["sharpe"] is None:
            continue
        if m["sharpe"] >= settings.paper_min_sharpe:
            by_stock[r["stock_id"]].append((m["sharpe"], r))

    chosen = []
    for items in by_stock.values():
        items.sort(key=lambda x: x[0], reverse=True)
        chosen += [r for _, r in items[: settings.paper_top_k_per_stock]]

    new = [r for r in chosen if r["id"] not in existing]
    payload = [
        {
            "best_params_id": r["id"],
            "strategy_id": r["strategy_id"],
            "stock_id": r["stock_id"],
            "params": r["params"],
            "capital": settings.paper_capital,
            "started_on": started.isoformat(),
        }
        for r in new
    ]
    db = get_client()
    for i in range(0, len(payload), CHUNK):
        db.table("paper_accounts").insert(payload[i : i + CHUNK]).execute()

    log.info(
        "Enrolled %d new accounts (%d already existed), start date %s",
        len(payload),
        len(existing),
        started,
    )
    names = {
        r["id"]: r["name"]
        for r in db.table("strategies").select("id,name").execute().data
    }
    for name, n in Counter(names[p["strategy_id"]] for p in payload).most_common():
        log.info("  %-20s %d", name, n)


if __name__ == "__main__":
    main()
