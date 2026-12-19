import logging
import time

from .fetch import fetch_history
from .load import upsert_prices, upsert_stock
from .nifty50 import NIFTY_50

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("ingest")


def main() -> None:
    failed: list[str] = []
    for i, symbol in enumerate(NIFTY_50, 1):
        try:
            df = fetch_history(symbol)
            stock_id = upsert_stock(symbol)
            n = upsert_prices(stock_id, df)
            log.info("[%d/%d] %s: %d rows", i, len(NIFTY_50), symbol, n)
        except Exception as e:
            log.error("[%d/%d] %s FAILED: %s", i, len(NIFTY_50), symbol, e)
            failed.append(symbol)
        time.sleep(0.5)  # be polite to Yahoo

    if failed:
        log.warning("Failed symbols: %s", failed)


if __name__ == "__main__":
    main()
