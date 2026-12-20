import { Card, Empty, Kpi, SideBadge, Table } from "@/components/cards";
import { EquityChart, StockDonut, StrategyBar } from "@/components/charts";
import { getOverview, rollup } from "@/lib/data";
import { inr, longDate, pct, price, signedInr, signedPct, tone } from "@/lib/format";

export const dynamic = "force-dynamic";

const pretty = (s: string) => s.replace(/_/g, " ");
const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
const td = "px-3 py-2 tabular-nums";

export default async function Portfolio() {
  const data = await getOverview();
  if (!data) {
    return (
      <Empty>
        No paper trading data yet. Run <code className="text-slate-200">paper.enroll</code> and{" "}
        <code className="text-slate-200">paper.run</code> first.
      </Empty>
    );
  }
  const { asOf, holdings, totals, fills, signals } = data;

  const equity = sum(holdings.map((h) => h.equity));
  const capital = sum(holdings.map((h) => h.capital));
  const invested = sum(holdings.map((h) => h.holding_value));
  const open = holdings.filter((h) => h.shares > 0).length;
  const pnl = equity - capital;

  const last = totals[totals.length - 1];
  const prev = totals[totals.length - 2];
  const dayChange = last && prev && last.accounts === prev.accounts ? last.equity - prev.equity : null;

  const byStrategy = rollup(holdings, (h) => h.strategy).map((r) => ({
    name: pretty(r.name), invested: Math.round(r.invested), cash: Math.round(r.cash),
  }));

  const byStock = rollup(holdings, (h) => h.symbol)
    .filter((r) => r.invested > 0)
    .sort((a, b) => b.invested - a.invested);
  const donut = byStock.slice(0, 10).map((r) => ({ name: r.name, value: Math.round(r.invested) }));
  const rest = sum(byStock.slice(10).map((r) => r.invested));
  if (rest > 0) donut.push({ name: "Other", value: Math.round(rest) });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Paper portfolio</h1>
        <p className="text-sm text-slate-500">As of the {longDate(asOf)} close</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Kpi label="Portfolio value" value={inr(equity)} sub={`${holdings.length} accounts · capital ${inr(capital)}`} />
        <Kpi label="Total P&L" value={signedInr(pnl)} valueClass={tone(pnl)} sub={signedPct(capital ? pnl / capital : null)} />
        <Kpi
          label="Day change"
          value={dayChange == null ? "–" : signedInr(dayChange)}
          valueClass={tone(dayChange)}
          sub="vs previous close"
        />
        <Kpi label="Invested" value={pct(equity ? invested / equity : null, 0)} sub={`${inr(invested)} · ${open} open positions`} />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card title="Portfolio value" subtitle="Total across all paper accounts" className="lg:col-span-2">
          <EquityChart data={totals} />
        </Card>
        <Card title="Invested capital by stock" subtitle="Top 10 positions by current value">
          <StockDonut data={donut} />
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title={`Fills on ${longDate(asOf)} (${fills.length})`} subtitle="Orders executed at that day's open">
          {fills.length === 0 ? (
            <p className="text-sm text-slate-500">No orders were filled on this candle.</p>
          ) : (
            <Table head={["Strategy", "Stock", "Side", "Price", "Qty"]}>
              {fills.map((f, i) => (
                <tr key={`${f.symbol}-${f.strategy}-${i}`}>
                  <td className={`${td} text-slate-300`}>{pretty(f.strategy)}</td>
                  <td className={`${td} font-medium`}>{f.symbol}</td>
                  <td className={td}><SideBadge side={f.side} /></td>
                  <td className={td}>{price(f.price)}</td>
                  <td className={td}>{f.qty}</td>
                </tr>
              ))}
            </Table>
          )}
        </Card>

        <Card title={`Signals for next open (${signals.length})`} subtitle={`Generated from the ${longDate(asOf)} close`}>
          {signals.length === 0 ? (
            <p className="text-sm text-slate-500">No pending orders.</p>
          ) : (
            <Table head={["Strategy", "Stock", "Side", "Last close"]}>
              {signals.map((s, i) => (
                <tr key={`${s.symbol}-${s.strategy}-${i}`}>
                  <td className={`${td} text-slate-300`}>{pretty(s.strategy)}</td>
                  <td className={`${td} font-medium`}>{s.symbol}</td>
                  <td className={td}><SideBadge side={s.side} /></td>
                  <td className={td}>{price(s.ref_price)}</td>
                </tr>
              ))}
            </Table>
          )}
        </Card>
      </div>

      <Card title="Value by strategy" subtitle="Invested vs idle cash, per strategy">
        <StrategyBar data={byStrategy} />
      </Card>
    </div>
  );
}
