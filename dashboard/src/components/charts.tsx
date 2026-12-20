"use client";

import type { ReactNode } from "react";
import {
  Area, Bar, BarChart, CartesianGrid, Cell, ComposedChart, Legend, Line,
  Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { compactInr, inr, shortDate } from "@/lib/format";

const GRID = "#1e293b";
const AXIS = { fill: "#64748b", fontSize: 11 };
const COLORS = [
  "#38bdf8", "#34d399", "#fbbf24", "#a78bfa", "#f472b6", "#fb923c",
  "#2dd4bf", "#818cf8", "#f87171", "#a3e635", "#94a3b8",
];
const TIP = {
  contentStyle: { background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8, fontSize: 12 },
  labelStyle: { color: "#94a3b8" },
  itemStyle: { color: "#e2e8f0" },
};

function NoData({ children }: { children: ReactNode }) {
  return <div className="flex h-60 items-center justify-center text-sm text-slate-500">{children}</div>;
}

export function EquityChart({
  data,
}: { data: { d: string; equity: number; capital: number }[] }) {
  if (data.length < 2) return <NoData>The curve appears after the second trading day.</NoData>;
  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="eq" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#38bdf8" stopOpacity={0.35} />
              <stop offset="100%" stopColor="#38bdf8" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis dataKey="d" tickFormatter={shortDate} tick={AXIS} axisLine={false} tickLine={false} minTickGap={40} />
          <YAxis
            tickFormatter={compactInr} tick={AXIS} axisLine={false} tickLine={false} width={64}
            domain={[(min: number) => min * 0.995, (max: number) => max * 1.005]}
          />
          <Tooltip
            {...TIP}
            labelFormatter={(l) => shortDate(String(l))}
            formatter={(v: unknown) => inr(Number(v))}
          />
          <Area type="monotone" dataKey="equity" name="Portfolio value" stroke="#38bdf8" strokeWidth={2} fill="url(#eq)" />
          <Line type="monotone" dataKey="capital" name="Capital deployed" stroke="#64748b" strokeDasharray="4 4" dot={false} />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}

export function StrategyBar({
  data,
}: { data: { name: string; invested: number; cash: number }[] }) {
  if (!data.length) return <NoData>No accounts yet.</NoData>;
  return (
    <div style={{ height: Math.max(240, data.length * 28 + 40) }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 0, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid stroke={GRID} horizontal={false} />
          <XAxis type="number" tickFormatter={compactInr} tick={AXIS} axisLine={false} tickLine={false} />
          <YAxis type="category" dataKey="name" tick={AXIS} axisLine={false} tickLine={false} width={120} interval={0} />
          <Tooltip {...TIP} cursor={{ fill: "#1e293b55" }} formatter={(v: unknown) => inr(Number(v))} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="invested" name="Invested" stackId="a" fill="#38bdf8" />
          <Bar dataKey="cash" name="Cash" stackId="a" fill="#334155" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function StockDonut({ data }: { data: { name: string; value: number }[] }) {
  if (!data.length) return <NoData>Nothing invested right now: every account is in cash.</NoData>;
  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie data={data} dataKey="value" nameKey="name" innerRadius={62} outerRadius={100} paddingAngle={2} stroke="none">
            {data.map((d, i) => (
              <Cell key={d.name} fill={COLORS[i % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip {...TIP} formatter={(v: unknown) => inr(Number(v))} />
          <Legend layout="vertical" align="right" verticalAlign="middle" wrapperStyle={{ fontSize: 12 }} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SharpeBar({ data }: { data: { name: string; value: number }[] }) {
  if (!data.length) return <NoData>No metrics yet.</NoData>;
  return (
    <div style={{ height: Math.max(240, data.length * 28 + 40) }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid stroke={GRID} horizontal={false} />
          <XAxis type="number" tick={AXIS} axisLine={false} tickLine={false} />
          <YAxis type="category" dataKey="name" tick={AXIS} axisLine={false} tickLine={false} width={120} interval={0} />
          <Tooltip {...TIP} cursor={{ fill: "#1e293b55" }} formatter={(v: unknown) => Number(v).toFixed(2)} />
          <Bar dataKey="value" name="Avg Sharpe" radius={[0, 4, 4, 0]}>
            {data.map((d) => (
              <Cell key={d.name} fill={d.value >= 0 ? "#34d399" : "#f87171"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
