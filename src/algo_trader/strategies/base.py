import backtrader as bt


class BaseStrategy(bt.Strategy):
    """Long-only base. Subclasses implement decide() returning
    +1 (be long), -1 (be flat) or 0 (do nothing).

    Orders execute at the next bar's open, so there is no lookahead bias.
    `trade_from` (a date) disables ordering before that date: used by paper
    trading so indicators warm up on history but the account starts flat.
    """

    params = dict(trade_from=None)  # Backtrader merges this with subclass params

    def __init__(self):
        self.order = None
        self.trade_log: list[dict] = []
        self.value_log: list[tuple] = []

    def decide(self) -> int:
        raise NotImplementedError

    def next(self):
        self.value_log.append((self.data.datetime.datetime(0), self.broker.getvalue()))
        if self.order:
            return
        if self.p.trade_from and self.data.datetime.date(0) < self.p.trade_from:
            return
        sig = self.decide()
        if sig > 0 and not self.position:
            self.order = self.buy()
        elif sig < 0 and self.position:
            self.order = self.close()

    def notify_order(self, order):
        if order.status in (order.Submitted, order.Accepted):
            return
        if order.status == order.Completed:
            self.trade_log.append(
                {
                    "ts": bt.num2date(order.executed.dt),
                    "side": "buy" if order.isbuy() else "sell",
                    "price": float(order.executed.price),
                    "qty": int(abs(order.executed.size)),
                }
            )
        self.order = None
