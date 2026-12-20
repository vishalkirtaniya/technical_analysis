# Technical Analysis

Technical analysis platform with two sides:

- **Backtesting:** yfinance (Nifty 50) -> Supabase -> Backtrader grid search over 21 strategies, best parameters per strategy and stock, holdout validation, metrics.
- **Paper trading:** best parameters are frozen into paper accounts that replay daily and generate next-open signals.

A Next.js dashboard (`dashboard/`) reads only from Supabase.

```
src/technical_analysis/
  config.py, db.py     settings and Supabase client
  ingestion/           yfinance -> Supabase price_history
  strategies/          21 Backtrader strategies + parameter grids (registry.py)
  engine/              grid search (3-process pool), validation, metrics runner
  metrics/             Sharpe, drawdown, win rate, CAGR, profit factor
  paper/               enroll accounts, daily replay, signals
sql/                   run in order in the Supabase SQL editor
dashboard/             Next.js app (Portfolio + Strategies pages)
tests/                 offline tests (no Supabase needed)
```

## Setup

```bash
uv sync
cp .env.example .env          # add SUPABASE_URL and SUPABASE_SERVICE_KEY
uv run pytest                 # offline check that all 21 strategies run
```

In the Supabase SQL editor, run in order:

1. `sql/01_schema.sql`
2. `sql/02_paper_trading.sql`
3. `sql/03_dashboard_security.sql` (turns on RLS, gives the dashboard read-only access)

## Pipeline

```bash
# 1. Load Nifty 50 history (safe to re-run; upserts)
uv run python -m technical_analysis.ingestion.run

# 2. Check all strategies on one stock and get a time estimate
uv run python -m technical_analysis.engine.check_strategies RELIANCE

# 3. Grid search (resumable; skips finished strategy x stock pairs)
uv run python -m technical_analysis.engine.run --symbols RELIANCE --strategies sma_cross   # time one job first
uv run python -m technical_analysis.engine.run

# 4. Holdout validation + metrics for every best parameter set
uv run python -m technical_analysis.engine.evaluate_run

# 5. Enroll paper accounts (start date = today, IST)
uv run python -m technical_analysis.paper.enroll

# 6. Daily routine, after the market closes (15:30 IST)
uv run python -m technical_analysis.ingestion.run
uv run python -m technical_analysis.paper.run
```

Cron example (16:30 IST = 11:00 UTC):

```
0 11 * * 1-5 cd /path/technical-analysis && uv run python -m technical_analysis.ingestion.run && uv run python -m technical_analysis.paper.run
```

Backdated dry run of paper trading, then reset before going live:

```bash
uv run python -m technical_analysis.paper.enroll --start 2026-12-01
uv run python -m technical_analysis.paper.run
```

```sql
truncate paper_accounts restart identity cascade;
```

## Dashboard

```bash
cd dashboard
cp .env.local.example .env.local   # SUPABASE_URL and the anon (public) key, not the service key
npm install
npm run dev                        # http://localhost:3000
```

## Docker deployment (server)

```bash
cp .env.example .env     # fill in the three Supabase values and DASHBOARD_DOMAIN
docker compose up -d --build
docker compose logs scheduler   # shows the next scheduled run (weekdays 16:30 IST)
```

- `dashboard`: Next.js, reachable only on 127.0.0.1:3000.
- `caddy`: public HTTPS for `DASHBOARD_DOMAIN` (automatic Let's Encrypt certificate, no login). Point an A record for the domain at the server and open ports 80 and 443 (also 443/udp).
- `scheduler`: weekdays 16:30 IST it ingests new candles, then runs paper trading.
- `tools`: one-off commands, e.g. `docker compose run --rm tools python -m technical_analysis.engine.run`.

The dashboard caches page data for 5 minutes (`CACHE_SECONDS`) so public traffic does not hit Supabase on every view.

## Notes

- Backtest metrics are in-sample (parameters were chosen on the same data). Compare returns with buy and hold, and treat paper trading as the real test.
- The 5-candle holdout is weak evidence; consider walk-forward validation later.
- Commission is a flat 0.1% per side; Indian delivery costs are higher, so adjust `commission` in `config.py` for realism.
- Nifty 50 constituents change; check `ingestion/nifty50.py` against NSE's current list.
