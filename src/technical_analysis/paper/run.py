import logging
import multiprocessing as mp
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed

from ..config import settings
from ..db import fetch_all
from .replay import replay_account

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("paper")


def main() -> None:
    accounts = fetch_all(
        "paper_accounts",
        "id,params,capital,started_on,strategies(name),stocks(symbol)",
        {"active": True},
        order="id",
    )
    log.info("%d active paper accounts", len(accounts))
    if not accounts:
        return

    start = time.time()
    results, failed = [], 0
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=settings.max_workers, mp_context=ctx) as pool:
        futures = {pool.submit(replay_account, a): a for a in accounts}
        for fut in as_completed(futures):
            a = futures[fut]
            tag = f"{a['strategies']['name']} x {a['stocks']['symbol']}"
            try:
                r = fut.result()
                results.append(r)
                if r["fills_today"] or r["pending"]:
                    log.info(
                        "%s: fills today=%d, pending=%s",
                        tag,
                        r["fills_today"],
                        r["pending"],
                    )
            except Exception as e:
                failed += 1
                log.error("%s FAILED: %s", tag, e)

    equity = sum(r["equity"] for r in results)
    capital = sum(r["capital"] for r in results)
    pend = Counter(r["pending"] for r in results if r["pending"])
    log.info(
        "Done in %.0fs: %d ok, %d failed", time.time() - start, len(results), failed
    )
    log.info(
        "Last candle: %s | equity %.0f vs capital %.0f (%+.2f%%)",
        max(r["last_day"] for r in results),
        equity,
        capital,
        100 * (equity / capital - 1),
    )
    log.info(
        "Fills today: %d | pending for next open: %d buys, %d sells",
        sum(r["fills_today"] for r in results),
        pend["buy"],
        pend["sell"],
    )


if __name__ == "__main__":
    main()
