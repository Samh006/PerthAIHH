export const n = (v: number | null | undefined, d = 0) =>
  v === null || v === undefined || Number.isNaN(v)
    ? "—"
    : v.toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d });

export const pct = (v: number | null | undefined, d = 1) =>
  v === null || v === undefined || Number.isNaN(v) ? "—" : `${v.toFixed(d)}%`;

/** A p-value a non-statistician can read. */
export const pval = (p: number | null | undefined) => {
  if (p === null || p === undefined || Number.isNaN(p)) return "—";
  if (p < 0.0001) return "< 0.0001";
  if (p < 0.001) return p.toExponential(1);
  return p.toFixed(p < 0.01 ? 4 : 3);
};

export const ym = (s: string) => {
  const [y, m] = s.split("-");
  const names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                 "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  return `${names[Number(m) - 1]} ${y}`;
};
