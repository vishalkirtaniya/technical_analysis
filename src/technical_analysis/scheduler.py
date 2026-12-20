"""Daily scheduler for the Docker deployment.

Runs the ingestion and then paper trading every weekday after the NSE close
(15:30 IST), at RUN_AT (default 16:30 IST). Both steps are idempotent, so a run
on a market holiday just re-writes the same rows.

Env vars:
  RUN_AT        HH:MM in IST (default 16:30)
  RUN_ON_START  "true" to run once immediately at container start
"""
import logging
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("scheduler")

IST = ZoneInfo("Asia/Kolkata")
STEPS = [
    ("ingestion", ["-m", "technical_analysis.ingestion.run"]),
    ("paper trading", ["-m", "technical_analysis.paper.run"]),
]


def next_run(now: datetime, hour: int, minute: int) -> datetime:
    """Next weekday (Mon-Fri) at hour:minute IST strictly after `now`."""
    t = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    while t <= now or t.weekday() >= 5:
        t = (t + timedelta(days=1)).replace(hour=hour, minute=minute)
    return t


def run_pipeline() -> None:
    for name, args in STEPS:
        log.info("Starting %s", name)
        rc = subprocess.run([sys.executable, *args]).returncode
        if rc != 0:
            log.error("%s exited with code %d; skipping the remaining steps", name, rc)
            return
    log.info("Pipeline finished")


def main() -> None:
    hour, minute = map(int, os.environ.get("RUN_AT", "16:30").split(":"))
    if os.environ.get("RUN_ON_START", "").lower() == "true":
        run_pipeline()
    while True:
        now = datetime.now(IST)
        target = next_run(now, hour, minute)
        log.info("Next run at %s", target.strftime("%a %Y-%m-%d %H:%M %Z"))
        time.sleep(max(1.0, (target - datetime.now(IST)).total_seconds()))
        run_pipeline()


if __name__ == "__main__":
    main()
