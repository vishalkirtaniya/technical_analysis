import sys
import time

from ..config import settings
from ..strategies.registry import SPECS
from .data import load_prices
from .single import run_single


def main(symbol: str = "RELIANCE") -> None:
    df = load_prices(symbol)
    df = df.iloc[: -settings.holdout_days]
    print(f"{symbol}: {len(df)} training candles\n")

    total_runs, total_secs, failures = 0, 0.0, []
    for name, spec in SPECS.items():
        grid = list(spec.grid())
        params = grid[len(grid) // 2]
        t0 = time.perf_counter()
        try:
            res = run_single(
                df, spec.cls, params, settings.start_cash, settings.commission
            )
        except Exception as e:
            print(f"{name:20s} FAIL  {type(e).__name__}: {e}")
            failures.append(name)
            continue
        dt = time.perf_counter() - t0
        total_runs += len(grid)
        total_secs += dt * len(grid)
        print(
            f"{name:20s} ok    grid={len(grid):3d}  fills={len(res.trades):3d}  "
            f"final={res.final_value:>10,.0f}  {dt * 1000:5.0f} ms/run"
        )

    print(f"\n{total_runs} runs per stock, ~{total_secs:.0f}s serial per stock")
    est_min = total_secs * 50 / settings.max_workers / 60
    print(
        f"~{est_min:.0f} min for 50 stocks with {settings.max_workers} workers "
        f"(rough, excludes DB writes)"
    )
    if failures:
        print(f"\nFix these before the full run: {failures}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
