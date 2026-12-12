/** Palette roles. Values mirror app/globals.css so canvas/Leaflet layers,
 *  which cannot read CSS custom properties, stay in step with the CSS. */

export const SEQ = [
  "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e",
] as const;

export const SERIES = ["#257de0", "#f47230", "#00b894"] as const;
export const SERIES_DARK = ["#338ced", "#e76624", "#00a888"] as const;

export const STATUS = {
  good: "#0aac23",
  warning: "#fbb315",
  serious: "#f18a59",
  critical: "#dc3c3d",
} as const;

export type VerdictName =
  | "signal" | "noise" | "trivial" | "trap"
  | "structural" | "underpowered" | "confounded";

/** Icon + label always accompany the colour, so meaning never rests on hue. */
export const VERDICT: Record<VerdictName, { icon: string; label: string; help: string }> = {
  signal: { icon: "▲", label: "Signal", help: "Large, survives testing, fair comparison. Build on it." },
  noise: { icon: "○", label: "Noise", help: "Indistinguishable from chance. Discard it." },
  trivial: { icon: "●", label: "Trivial", help: "Real but too small to act on; significant because n is large." },
  trap: { icon: "▲", label: "Trap", help: "Will actively mislead: leakage, selection or an artefact." },
  structural: { icon: "■", label: "Structural", help: "A property of how the data is encoded, not a finding." },
  underpowered: { icon: "○", label: "Too few", help: "Too few observations to say either way." },
  confounded: { icon: "▲", label: "Confounded", help: "The raw figure is composition; the adjusted one is the answer." },
};

/** Map a 0..1 position onto the sequential ramp. */
export function seqColor(t: number): string {
  if (!Number.isFinite(t)) return "#c2c2c2";
  const i = Math.min(SEQ.length - 1, Math.max(0, Math.round(t * (SEQ.length - 1))));
  return SEQ[i];
}

/** Quantile breaks, so one outlier cannot flatten the whole ramp. */
export function quantileBreaks(values: number[], n = 6): number[] {
  const v = values.filter((x) => Number.isFinite(x)).sort((a, b) => a - b);
  if (!v.length) return [];
  return Array.from({ length: n - 1 }, (_, i) =>
    v[Math.floor(((i + 1) / n) * (v.length - 1))]
  );
}

export function breakIndex(value: number, breaks: number[]): number {
  let i = 0;
  while (i < breaks.length && value > breaks[i]) i++;
  return i;
}
