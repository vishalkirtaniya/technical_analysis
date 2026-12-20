"use client";

import { useMemo, useState } from "react";
import type { StrategyRow } from "@/lib/types";
import { num, pct, signedPct, tone } from "@/lib/format";

const SORTS = {
  sharpe: "Sharpe",
  cagr: "CAGR",
  total_return: "Total return",
  max_drawdown: "Max drawdown (shallowest first)",
  win_rate: "Win rate",
  profit_factor: "Profit factor",
  week_return: "Holdout week return",
} as const;
type SortKey = keyof typeof SORTS;
const MAX_ROWS = 100;

const input = "rounded-md border border-slate-700 bg-slate-900 px-3 py-1.5 text-sm outline-none focus:border-sky-500";

export function Leaderboard({ rows }: { rows: StrategyRow[] }) {
  const [strategy, setStrategy] = useState("all");
  const [query, setQuery] = useState("");
  const [passedOnly, setPassedOnly] = useState(false);
  const [sort, setSort] = useState<SortKey>("sharpe");

  const strategies = useMemo(() => [...new Set(rows.map((r) => r.strategy))].sort(), [rows]);

  const view = useMemo(() => {
    const q = query.trim().toUpperCase();
    return rows
      .filter(
        (r) =>
          (strategy === "all" || r.strategy === strategy) &&
          (!q || r.symbol.includes(q)) &&
          (!passedOnly || r.passed),
      )
      .sort((a, b) => {
        const va = a[sort] ?? Number.NEGATIVE_INFINITY;
        const vb = b[sort] ?? Number.NEGATIVE_INFINITY;
        return va === vb ? 0 : vb > va ? 1 : -1;
      });
  }, [rows, strategy, query, passedOnly, sort]);

  const th = "px-3 py-2 font-medium whitespace-nowrap";
  const td = "px-3 py-2 tabular-nums whitespace-nowrap";

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <select className={input} value={strategy} onChange={(e) => setStrategy(e.target.value)}>
          <option value="all">All strategies</option>
          {strategies.map((s) => (
            <option key={s} value={s}>{s.replace(/_/g, " ")}</option>
          ))}
        </select>
        <input className={input} placeholder="Search stock, e.g. TCS" value={query} onChange={(e) => setQuery(e.target.value)} />
        <select className={input} value={sort} onChange={(e) => setSort(e.target.value as SortKey)}>
          {Object.entries(SORTS).map(([k, label]) => (
            <option key={k} value={k}>Sort: {label}</option>
          ))}
        </select>
        <label className="flex items-center gap-2 text-sm text-slate-300">
          <input type="checkbox" checked={passedOnly} onChange={(e) => setPassedOnly(e.target.checked)} />
          Passed holdout only
        </label>
      </div>

      <div className="max-h-[36rem] overflow-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-slate-900">
            <tr className="text-left text-xs uppercase tracking-wide text-slate-500">
              {["Strategy", "Stock", "Params", "Sharpe", "CAGR", "Max DD", "Win %", "PF", "Return", "vs B&H", "Holdout", "Pass"].map((h) => (
                <th key={h} className={th}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {view.slice(0, MAX_ROWS).map((r) => {
              const edge =
                r.total_return != null && r.buy_hold_return != null
                  ? r.total_return - r.buy_hold_return
                  : null;
              return (
                <tr key={r.id} className="hover:bg-slate-800/40">
                  <td className={`${td} text-slate-300`}>{r.strategy.replace(/_/g, " ")}</td>
                  <td className={`${td} font-medium`}>{r.symbol}</td>
                  <td className={`${td} max-w-56 truncate text-xs text-slate-500`} title={JSON.stringify(r.params)}>
                    {Object.entries(r.params).map(([k, v]) => `${k}=${v}`).join(" ")}
                  </td>
                  <td className={`${td} ${tone(r.sharpe)}`}>{num(r.sharpe)}</td>
                  <td className={td}>{pct(r.cagr)}</td>
                  <td className={`${td} text-rose-400`}>{pct(r.max_drawdown)}</td>
                  <td className={td}>{pct(r.win_rate, 0)}</td>
                  <td className={td}>{num(r.profit_factor)}</td>
                  <td className={td}>{pct(r.total_return, 0)}</td>
                  <td className={`${td} ${tone(edge)}`}>{signedPct(edge, 0)}</td>
                  <td className={`${td} ${tone(r.week_return)}`}>{signedPct(r.week_return)}</td>
                  <td className={td}>
                    {r.passed == null ? "–" : r.passed
                      ? <span className="text-emerald-400">✓</span>
                      : <span className="text-rose-400">✗</span>}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-xs text-slate-500">
        Showing {Math.min(view.length, MAX_ROWS)} of {view.length} matching pairs
      </p>
    </div>
  );
}
