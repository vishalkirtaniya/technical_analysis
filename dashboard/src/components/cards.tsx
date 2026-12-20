import type { ReactNode } from "react";
import type { Side } from "@/lib/types";

export function Card({
  title, subtitle, children, className = "",
}: { title?: string; subtitle?: string; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-xl border border-slate-800 bg-slate-900/60 p-5 ${className}`}>
      {title && (
        <div className="mb-4">
          <h2 className="text-sm font-semibold text-slate-200">{title}</h2>
          {subtitle && <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>}
        </div>
      )}
      {children}
    </section>
  );
}

export function Kpi({
  label, value, sub, valueClass = "",
}: { label: string; value: string; sub?: ReactNode; valueClass?: string }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <p className="text-xs uppercase tracking-wide text-slate-500">{label}</p>
      <p className={`mt-2 text-2xl font-semibold tabular-nums ${valueClass}`}>{value}</p>
      {sub && <p className="mt-1 text-xs text-slate-500">{sub}</p>}
    </div>
  );
}

export function SideBadge({ side }: { side: Side }) {
  const cls =
    side === "buy"
      ? "bg-emerald-500/10 text-emerald-400 ring-emerald-500/30"
      : "bg-rose-500/10 text-rose-400 ring-rose-500/30";
  return (
    <span className={`inline-flex rounded-md px-2 py-0.5 text-xs font-medium uppercase ring-1 ring-inset ${cls}`}>
      {side}
    </span>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-slate-700 p-10 text-center text-sm text-slate-400">
      {children}
    </div>
  );
}

export function Table({ head, children }: { head: string[]; children: ReactNode }) {
  return (
    <div className="max-h-96 overflow-auto">
      <table className="w-full text-sm">
        <thead className="sticky top-0 bg-slate-900">
          <tr className="text-left text-xs uppercase tracking-wide text-slate-500">
            {head.map((h) => (
              <th key={h} className="px-3 py-2 font-medium">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800">{children}</tbody>
      </table>
    </div>
  );
}
