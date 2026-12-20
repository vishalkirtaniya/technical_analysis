const inrFmt = new Intl.NumberFormat("en-IN", {
  style: "currency", currency: "INR", maximumFractionDigits: 0,
});
const priceFmt = new Intl.NumberFormat("en-IN", {
  style: "currency", currency: "INR", minimumFractionDigits: 2, maximumFractionDigits: 2,
});
const compactFmt = new Intl.NumberFormat("en-IN", { notation: "compact", maximumFractionDigits: 1 });

export const inr = (n: number) => inrFmt.format(n);
export const price = (n: number) => priceFmt.format(n);
export const compactInr = (n: number) => `₹${compactFmt.format(n)}`;
export const signedInr = (n: number) => `${n >= 0 ? "+" : "−"}${inrFmt.format(Math.abs(n))}`;

// Ratios are stored as fractions (0.12 = 12%)
export function pct(x: number | null | undefined, digits = 1): string {
  return x == null ? "–" : `${(x * 100).toFixed(digits)}%`;
}

export function signedPct(x: number | null | undefined, digits = 2): string {
  if (x == null) return "–";
  const v = x * 100;
  return `${v >= 0 ? "+" : ""}${v.toFixed(digits)}%`;
}

export function num(x: number | null | undefined, digits = 2): string {
  return x == null ? "–" : x.toFixed(digits);
}

export function tone(x: number | null | undefined): string {
  if (x == null || x === 0) return "text-slate-300";
  return x > 0 ? "text-emerald-400" : "text-rose-400";
}

export function shortDate(d: string): string {
  return new Date(`${d}T00:00:00Z`).toLocaleDateString("en-IN", {
    day: "numeric", month: "short", timeZone: "UTC",
  });
}

export function longDate(d: string): string {
  return new Date(`${d}T00:00:00Z`).toLocaleDateString("en-IN", {
    weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC",
  });
}
