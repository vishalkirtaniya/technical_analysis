export type Side = "buy" | "sell";

export type Holding = {
  account_id: number;
  strategy: string;
  symbol: string;
  capital: number;
  d: string;
  equity: number;
  cash: number;
  shares: number;
  close: number;
  holding_value: number;
};

export type Totals = { d: string; equity: number; capital: number; accounts: number };
export type Fill = { strategy: string; symbol: string; side: Side; price: number; qty: number };
export type Signal = { strategy: string; symbol: string; side: Side; ref_price: number };

export type StrategyRow = {
  id: number;
  strategy: string;
  symbol: string;
  params: Record<string, number>;
  sharpe: number | null;
  cagr: number | null;
  max_drawdown: number | null;
  win_rate: number | null;
  profit_factor: number | null;
  total_return: number | null;
  buy_hold_return: number | null;
  num_trades: number | null;
  passed: boolean | null;
  week_return: number | null;
};
