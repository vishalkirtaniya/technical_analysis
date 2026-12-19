# Technical Analysis Platform: High-Level Design

A technical analysis platform with two sides: **backtesting** (find the best strategy parameters on historical data) and **paper trading** (apply those parameters to generate daily signals). A Next.js dashboard displays results, reading only from Supabase.

## Table of Contents

1. [Overview](#1-overview)
2. [System Workflow](#2-system-workflow)
3. [Database Schema](#3-database-schema)
4. [Concurrency Flow](#4-concurrency-flow)
5. [Dashboard](#5-dashboard)
6. [Assumptions and Notes](#6-assumptions-and-notes)

---

## 1. Overview

| Area               | Details                          |
| ------------------ | -------------------------------- |
| Data source        | yfinance (Nifty 50 stocks first) |
| Storage            | Supabase (Postgres)              |
| Backtesting engine | Backtrader                       |
| Scale              | 20+ strategies x 50+ stocks      |
| Concurrency        | Max 3 jobs running at once       |
| Frontend           | Next.js dashboard, two pages     |

### Backtesting steps

1. Fetch historical data with yfinance and store it in Supabase.
2. Read data back from Supabase and run each strategy over a grid of parameter variables using Backtrader.
3. Log portfolio values and buy/sell trades for every run, and push them to separate tables.
4. For each strategy, pick the parameter set with the highest portfolio value.
5. Re-run the best parameters on one week of candles to check whether they hold up.
6. Calculate metrics for the strategies that perform best.
7. Show only database-stored data in the frontend.

---

## 2. System Workflow

```mermaid
flowchart TD
    subgraph ING["1. Data Ingestion"]
        YF["yfinance: Nifty 50 historical data"] --> DB1[("Supabase: price_history")]
    end

    subgraph BT["2. Backtesting Engine (max 3 concurrent)"]
        DB1 --> FETCH["Fetch data from Supabase"]
        FETCH --> POOL["Job pool: 20+ strategies x 50+ stocks"]
        POOL --> GRID["Parameter grid per strategy"]
        GRID --> RUN["Run Backtrader"]
        RUN --> LOG["Log portfolio values and buy/sell trades"]
        LOG --> T1[("trade_logs")]
        LOG --> T2[("portfolio_values")]
        T2 --> BEST["Pick best parameters by highest portfolio value"]
        BEST --> T3[("best_params")]
    end

    subgraph VAL["3. Validation"]
        BEST --> WEEK["Re-run best params on 1 week of candles"]
        WEEK --> CHK{"Does it hold up?"}
        CHK -- Yes --> MET["Calculate metrics: Sharpe, drawdown, win rate, CAGR, profit factor"]
        CHK -- No --> DROP["Flag or discard strategy"]
        MET --> T4[("strategy_metrics")]
    end

    subgraph PT["4. Paper Trading"]
        T3 --> SIG["Generate daily buy/sell signals"]
        SIG --> T5[("signals_today")]
        SIG --> T6[("paper_portfolio")]
    end

    subgraph FE["5. Next.js Dashboard (reads only from Supabase)"]
        P1["Page 1: Portfolio Overview<br/>today's buys/sells, total value,<br/>allocation by strategy and by stock"]
        P2["Page 2: Strategy Analytics<br/>best strategies and their metrics"]
    end

    T5 --> P1
    T6 --> P1
    T2 --> P1
    T4 --> P2
    T1 --> P2
```

---

## 3. Database Schema

```mermaid
erDiagram
    STOCKS ||--o{ PRICE_HISTORY : has
    STOCKS ||--o{ BACKTEST_RUNS : tested_in
    STRATEGIES ||--o{ BACKTEST_RUNS : used_in
    BACKTEST_RUNS ||--o{ TRADE_LOGS : logs
    BACKTEST_RUNS ||--o{ PORTFOLIO_VALUES : tracks
    STRATEGIES ||--o{ BEST_PARAMS : selects
    STOCKS ||--o{ BEST_PARAMS : for
    BEST_PARAMS ||--o{ VALIDATION_RESULTS : validated_by
    BEST_PARAMS ||--o{ STRATEGY_METRICS : measured_by
    BEST_PARAMS ||--o{ SIGNALS : generates
    BEST_PARAMS ||--o{ PAPER_POSITIONS : drives

    STOCKS {
        int id PK
        string symbol
        string name
    }
    STRATEGIES {
        int id PK
        string name
        json param_space
    }
    PRICE_HISTORY {
        int id PK
        int stock_id FK
        timestamp ts
        float open
        float high
        float low
        float close
        bigint volume
    }
    BACKTEST_RUNS {
        uuid id PK
        int strategy_id FK
        int stock_id FK
        json params
        float final_value
        timestamp created_at
    }
    TRADE_LOGS {
        int id PK
        uuid run_id FK
        timestamp ts
        string side
        float price
        int qty
    }
    PORTFOLIO_VALUES {
        int id PK
        uuid run_id FK
        timestamp ts
        float value
    }
    BEST_PARAMS {
        int id PK
        int strategy_id FK
        int stock_id FK
        json params
        float best_value
    }
    VALIDATION_RESULTS {
        int id PK
        int best_params_id FK
        boolean passed
        float week_return
    }
    STRATEGY_METRICS {
        int id PK
        int best_params_id FK
        float sharpe
        float max_drawdown
        float win_rate
        float cagr
        float profit_factor
    }
    SIGNALS {
        int id PK
        int best_params_id FK
        date signal_date
        string side
    }
    PAPER_POSITIONS {
        int id PK
        int best_params_id FK
        int stock_id FK
        int qty
        float avg_price
        float current_value
    }
```

### Table purposes

| Table                | Purpose                                            |
| -------------------- | -------------------------------------------------- |
| `stocks`             | Nifty 50 symbols and names                         |
| `strategies`         | Strategy definitions and their parameter space     |
| `price_history`      | Historical OHLCV candles from yfinance             |
| `backtest_runs`      | One row per strategy + stock + parameter set       |
| `trade_logs`         | Every buy and sell from a run                      |
| `portfolio_values`   | Portfolio value over time for a run                |
| `best_params`        | Highest-value parameter set per strategy and stock |
| `validation_results` | Outcome of the one-week validation run             |
| `strategy_metrics`   | Sharpe, drawdown, win rate, CAGR, profit factor    |
| `signals`            | Daily buy/sell signals for paper trading           |
| `paper_positions`    | Current paper portfolio holdings                   |

---

## 4. Concurrency Flow

```mermaid
flowchart TD
    START["Build job list: strategy x stock"] --> Q["Job queue (1000+ jobs)"]
    Q --> SEM{"Semaphore / worker pool<br/>max 3 running"}

    SEM --> W1["Worker 1"]
    SEM --> W2["Worker 2"]
    SEM --> W3["Worker 3"]

    subgraph JOB["Single job: one strategy on one stock"]
        direction TB
        J1["Load stock data from Supabase"] --> J2["Generate parameter grid"]
        J2 --> J3["Run Backtrader per parameter set"]
        J3 --> J4["Collect trades and portfolio values"]
        J4 --> J5["Batch insert into trade_logs and portfolio_values"]
        J5 --> J6["Pick best params"]
        J6 --> J7["Validate on 1 week of candles"]
        J7 --> J8["Save best_params, validation, metrics"]
    end

    W1 --> JOB
    W2 --> JOB
    W3 --> JOB

    JOB --> ERR{"Job failed?"}
    ERR -- Yes --> RETRY["Retry up to N times, then log failure"]
    RETRY --> SEM
    ERR -- No --> DONE["Release slot, pull next job"]
    DONE --> SEM
    SEM -- "queue empty" --> END["All jobs complete"]
```

### Implementation notes

- Backtrader is CPU-bound, so use a process pool (not threads) with 3 workers.
- Batch DB writes to avoid overloading Supabase.
- Make inserts idempotent with a unique key on (strategy, stock, params) so retries do not create duplicate rows.

---

## 5. Dashboard

The Next.js frontend shows only data already saved in Supabase.

### Page 1: Portfolio Overview

- Buys and sells generated today
- Overall portfolio value
- Asset distribution by strategy
- Asset distribution by stock

### Page 2: Strategy Analytics

- Best-performing backtested strategies
- Metrics per strategy: Sharpe ratio, max drawdown, win rate, CAGR, profit factor
- Validation results from the one-week check
# technical_analysis
# technical_analysis
