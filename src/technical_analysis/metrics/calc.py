import math

import pandas as pd

TRADING_DAYS = 252


def _num(x) -> float | None:
    """JSON-safe float: NaN/inf become None."""
    if x is None:
        return None
    x = float(x)
    return None if math.isnan(x) or math.isinf(x) else x


def equity_metrics(values: pd.Series, risk_free: float) -> dict:
    """values: portfolio value indexed by date. All ratios are fractions (0.12 = 12%)."""
    rets = values.pct_change().dropna()
    years = (values.index[-1] - values.index[0]).days / 365.25
    growth = values.iloc[-1] / values.iloc[0]
    std = rets.std()

    sharpe = None
    if len(rets) > 1 and std > 0:
        sharpe = (
            (rets.mean() - risk_free / TRADING_DAYS) / std * math.sqrt(TRADING_DAYS)
        )

    return {
        "total_return": _num(growth - 1),
        "cagr": _num(growth ** (1 / years) - 1) if years > 0 else None,
        "sharpe": _num(sharpe),
        "max_drawdown": _num((values / values.cummax() - 1).min()),  # negative number
    }


def trade_metrics(trades: list[dict], commission: float) -> dict:
    """Pairs each buy with the next sell (strategies are long-only, one position)."""
    pnls, entry = [], None
    for t in sorted(trades, key=lambda t: t["ts"]):
        if t["side"] == "buy":
            entry = t
        elif entry is not None:
            qty = min(entry["qty"], t["qty"])
            gross = (t["price"] - entry["price"]) * qty
            fees = commission * (entry["price"] + t["price"]) * qty
            pnls.append(gross - fees)
            entry = None

    wins = sum(p for p in pnls if p > 0)
    losses = -sum(p for p in pnls if p < 0)
    return {
        "num_trades": len(pnls),
        "win_rate": _num(sum(p > 0 for p in pnls) / len(pnls)) if pnls else None,
        "profit_factor": _num(wins / losses) if losses > 0 else None,
    }
