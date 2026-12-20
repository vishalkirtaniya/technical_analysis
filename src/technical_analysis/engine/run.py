import argparse
import logging
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from ..config import settings
from ..strategies.registry import sync_to_db
from .jobs import build_jobs
from .worker import execute

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("engine")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols", nargs="*", help="e.g. RELIANCE TCS")
    ap.add_argument("--strategies", nargs="*", help="e.g. sma_cross")
    args = ap.parse_args()

    strategy_ids = sync_to_db()
    jobs, skipped = build_jobs(strategy_ids, args.symbols, args.strategies)
    log.info("%d jobs to run, %d already done", len(jobs), skipped)
    if not jobs:
        return

    start, failed = time.time(), []
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=settings.max_workers, mp_context=ctx) as pool:
        futures = {pool.submit(execute, j): j for j in jobs}
        for n, fut in enumerate(as_completed(futures), 1):
            job = futures[fut]
            tag = f"[{n}/{len(jobs)}] {job.strategy} x {job.symbol}"
            try:
                r = fut.result()
                if r["best"] is None:
                    log.warning("%s: no parameter set traded", tag)
                else:
                    log.info(
                        "%s: best %.0f %s (%d runs)",
                        tag,
                        r["best"],
                        r["params"],
                        r["runs"],
                    )
            except Exception as e:
                log.error("%s FAILED: %s", tag, e)
                failed.append((job.strategy, job.symbol))

    log.info("Done in %.1f min, %d failed", (time.time() - start) / 60, len(failed))
    if failed:
        log.warning("Failed (re-run the command to retry): %s", failed)


if __name__ == "__main__":
    main()
