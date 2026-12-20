import { CACHE_MS, ttlCache } from "./cache";
import { supabase } from "./supabase";
import type { Fill, Holding, Signal, StrategyRow, Totals } from "./types";

type Page = PromiseLike<{
  data: unknown[] | null;
  error: { message: string } | null;
}>;

async function paged<T>(
  page: (from: number, to: number) => Page,
): Promise<T[]> {
  const size = 1000;
  const out: T[] = [];
  for (let from = 0; ; from += size) {
    const { data, error } = await page(from, from + size - 1);
    if (error) throw new Error(error.message);
    out.push(...((data ?? []) as T[]));
    if (!data || data.length < size) return out;
  }
}

// PostgREST returns an object or a one-item array for to-one embeds
type One<T> = T | T[] | null;
const one = <T>(x: One<T> | undefined): T | null =>
  Array.isArray(x) ? (x[0] ?? null) : (x ?? null);

type AccountRef = {
  strategies: One<{ name: string }>;
  stocks: One<{ symbol: string }>;
};
const who = (ref: One<AccountRef>) => {
  const a = one(ref);
  return {
    strategy: one(a?.strategies)?.name ?? "?",
    symbol: one(a?.stocks)?.symbol ?? "?",
  };
};

const ACCOUNT_EMBED = "paper_accounts(strategies(name),stocks(symbol))";

type TradeRaw = {
  side: "buy" | "sell";
  price: number;
  qty: number;
  paper_accounts: One<AccountRef>;
};
type SignalRaw = {
  side: "buy" | "sell";
  ref_price: number;
  paper_accounts: One<AccountRef>;
};

async function fetchOverview() {
  const latest = await supabase
    .from("paper_equity")
    .select("d")
    .order("d", { ascending: false })
    .limit(1);
  if (latest.error) throw new Error(latest.error.message);
  const asOf = latest.data?.[0]?.d as string | undefined;
  if (!asOf) return null;

  const [holdings, totals, tradesRes, signalsRes] = await Promise.all([
    paged<Holding>((a, b) =>
      supabase.from("paper_latest").select("*").order("account_id").range(a, b),
    ),
    paged<Totals>((a, b) =>
      supabase
        .from("paper_daily_total")
        .select("d,equity,capital,accounts")
        .order("d")
        .range(a, b),
    ),
    supabase
      .from("paper_trades")
      .select(`side,price,qty,${ACCOUNT_EMBED}`)
      .eq("trade_date", asOf),
    supabase
      .from("signals")
      .select(`side,ref_price,${ACCOUNT_EMBED}`)
      .eq("signal_date", asOf),
  ]);
  if (tradesRes.error) throw new Error(tradesRes.error.message);
  if (signalsRes.error) throw new Error(signalsRes.error.message);

  const bySymbol = (a: { symbol: string }, b: { symbol: string }) =>
    a.symbol.localeCompare(b.symbol);

  const fills: Fill[] = ((tradesRes.data ?? []) as unknown as TradeRaw[])
    .map((t) => ({
      ...who(t.paper_accounts),
      side: t.side,
      price: t.price,
      qty: t.qty,
    }))
    .sort(bySymbol);

  const signals: Signal[] = ((signalsRes.data ?? []) as unknown as SignalRaw[])
    .map((s) => ({
      ...who(s.paper_accounts),
      side: s.side,
      ref_price: s.ref_price,
    }))
    .sort(bySymbol);

  return { asOf, holdings, totals, fills, signals };
}

export const getOverview = ttlCache(fetchOverview, CACHE_MS);

export function rollup(holdings: Holding[], key: (h: Holding) => string) {
  const m = new Map<
    string,
    { equity: number; invested: number; cash: number }
  >();
  for (const h of holdings) {
    const cur = m.get(key(h)) ?? { equity: 0, invested: 0, cash: 0 };
    cur.equity += h.equity;
    cur.invested += h.holding_value;
    cur.cash += h.cash;
    m.set(key(h), cur);
  }
  return [...m.entries()]
    .map(([name, v]) => ({ name, ...v }))
    .sort((a, b) => b.equity - a.equity);
}

type Metrics = {
  sharpe: number | null;
  cagr: number | null;
  max_drawdown: number | null;
  win_rate: number | null;
  profit_factor: number | null;
  total_return: number | null;
  buy_hold_return: number | null;
  num_trades: number | null;
};
type BestRaw = {
  id: number;
  params: Record<string, number> | null;
  strategies: One<{ name: string }>;
  stocks: One<{ symbol: string }>;
  strategy_metrics: One<Metrics>;
  validation_results: One<{ passed: boolean; week_return: number | null }>;
};

async function fetchStrategyRows(): Promise<StrategyRow[]> {
  const raw = await paged<BestRaw>((a, b) =>
    supabase
      .from("best_params")
      .select(
        "id,params,strategies(name),stocks(symbol)," +
          "strategy_metrics(sharpe,cagr,max_drawdown,win_rate,profit_factor,total_return,buy_hold_return,num_trades)," +
          "validation_results(passed,week_return)",
      )
      .order("id")
      .range(a, b),
  );

  return raw.flatMap((r) => {
    const m = one(r.strategy_metrics);
    if (!m) return []; // metrics not computed yet (run engine.evaluate_run)
    const v = one(r.validation_results);
    return [
      {
        id: r.id,
        strategy: one(r.strategies)?.name ?? "?",
        symbol: one(r.stocks)?.symbol ?? "?",
        params: r.params ?? {},
        ...m,
        passed: v?.passed ?? null,
        week_return: v?.week_return ?? null,
      },
    ];
  });
}

export const getStrategyRows = ttlCache(fetchStrategyRows, CACHE_MS);

export function avg(values: (number | null)[]): number {
  const xs = values.filter((x): x is number => x != null);
  return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0;
}

export function summarize(rows: StrategyRow[]) {
  const by = new Map<string, StrategyRow[]>();
  for (const r of rows) {
    const list = by.get(r.strategy);
    if (list) list.push(r);
    else by.set(r.strategy, [r]);
  }
  return [...by.entries()]
    .map(([strategy, list]) => ({
      strategy,
      pairs: list.length,
      avgSharpe: avg(list.map((r) => r.sharpe)),
    }))
    .sort((a, b) => b.avgSharpe - a.avgSharpe);
}
