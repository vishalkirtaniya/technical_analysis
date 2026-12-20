import { Card, Empty, Kpi } from "@/components/cards";
import { SharpeBar } from "@/components/charts";
import { Leaderboard } from "@/components/leaderboard";
import { avg, getStrategyRows, summarize } from "@/lib/data";
import { num, pct } from "@/lib/format";

export const dynamic = "force-dynamic";

export default async function Strategies() {
  const rows = await getStrategyRows();
  if (!rows.length) {
    return (
      <Empty>
        No metrics yet. Run <code className="text-slate-200">engine.run</code> and{" "}
        <code className="text-slate-200">engine.evaluate_run</code> first.
      </Empty>
    );
  }

  const summary = summarize(rows);
  const beat = rows.filter(
    (r) => r.total_return != null && r.buy_hold_return != null && r.total_return > r.buy_hold_return,
  ).length;
  const passed = rows.filter((r) => r.passed).length;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Strategy analytics</h1>
        <p className="text-sm text-slate-500">Best parameter set for every strategy and stock</p>
      </div>

      <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 px-4 py-3 text-sm text-amber-200/90">
        These metrics are in-sample: the parameters were chosen because they scored best on this same
        data, so live results will usually be lower. Compare return against buy &amp; hold, and treat the
        paper-trading results as the real test.
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Kpi label="Strategies" value={String(summary.length)} sub={`${rows.length} strategy × stock pairs`} />
        <Kpi label="Average Sharpe" value={num(avg(rows.map((r) => r.sharpe)))} />
        <Kpi label="Beat buy & hold" value={pct(beat / rows.length, 0)} sub="share of pairs, in-sample" />
        <Kpi label="Passed holdout" value={pct(passed / rows.length, 0)} sub="5-candle check, weak evidence" />
      </div>

      <Card title="Average Sharpe by strategy" subtitle="Mean across all stocks where the strategy produced a winner">
        <SharpeBar data={summary.map((s) => ({ name: s.strategy.replace(/_/g, " "), value: Number(s.avgSharpe.toFixed(2)) }))} />
      </Card>

      <Card title="Leaderboard" subtitle="Filter and sort every strategy × stock pair">
        <Leaderboard rows={rows} />
      </Card>
    </div>
  );
}
