import logging
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from ..config import settings
from ..db import fetch_all
from .evaluate import evaluate

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("evaluate")


def main() -> None:
    rows = fetch_all(
        "best_params",
        "id,run_id,params,strategies(name),stocks(symbol)",
        order="id",
    )
    log.info("%d best-parameter sets to validate", len(rows))

    start, passed, failed = time.time(), 0, 0
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=settings.max_workers, mp_context=ctx) as pool:
        futures = {pool.submit(evaluate, r): r for r in rows}
        for n, fut in enumerate(as_completed(futures), 1):
            row = futures[fut]
            tag = f"[{n}/{len(rows)}] {row['strategies']['name']} x {row['stocks']['symbol']}"
            try:
                r = fut.result()
                passed += r["passed"]
                log.info(
                    "%s: week %+.2f%% (buy&hold %+.2f%%) sharpe=%s",
                    tag,
                    100 * r["week_return"],
                    100 * r["benchmark_return"],
                    None if r["sharpe"] is None else round(r["sharpe"], 2),
                )
            except Exception as e:
                failed += 1
                log.error("%s FAILED: %s", tag, e)

    log.info(
        "Done in %.1f min: %d passed, %d failed, %d total",
        (time.time() - start) / 60,
        passed,
        failed,
        len(rows),
    )


if __name__ == "__main__":
    main()
