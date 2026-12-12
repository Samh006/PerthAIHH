"use client";

import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { useId, useMemo, useState } from "react";

/** A serialisable number format. Server components cannot hand a function to a
 *  client component, so the chart takes a description of the format instead. */
export type Fmt = {
  decimals?: number;
  suffix?: string;
  sign?: boolean;
  thousands?: boolean;
};

export function fmtVal(v: number, f: Fmt = {}): string {
  if (!Number.isFinite(v)) return "\u2014";
  const d = f.decimals ?? 0;
  const body = f.thousands
    ? v.toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d })
    : v.toFixed(d);
  const sign = f.sign && v > 0 ? "+" : "";
  return `${sign}${body}${f.suffix ?? ""}`;
}

/* Marks follow the dataviz specs: thin bars with 4px rounded data-ends anchored
   to the baseline, 2px lines, >=8px markers, a 2px surface gap between adjacent
   fills, a 2px surface ring on overlapping marks, selective direct labels, and
   recessive grid and axes. Every form carries a hover layer. */

export type BarDatum = {
  label: string;
  value: number;
  sub?: string;
  color?: string;
  note?: string;
};

/** Horizontal bars. Values are direct-labelled, so no legend and no axis. */
export function BarList({
  data, fmt, max, baseline, baselineLabel,
}: {
  data: BarDatum[];
  fmt?: Fmt;
  max?: number;
  baseline?: number;
  baselineLabel?: string;
}) {
  const format = (v: number) => fmtVal(v, fmt);
  const hi = max ?? Math.max(...data.map((d) => Math.abs(d.value)), 1);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      {baseline !== undefined && (
        <div className="small muted" style={{ display: "flex", gap: 6 }}>
          <span style={{
            width: 14, borderTop: "2px dashed var(--axis)", display: "inline-block",
            transform: "translateY(8px)",
          }} />
          {baselineLabel ?? `baseline ${format(baseline)}`}
        </div>
      )}
      {data.map((d) => {
        const w = Math.max(1.5, (Math.abs(d.value) / hi) * 100);
        return (
          <div key={d.label} title={d.note}>
            <div className="row spread" style={{ gap: 8, marginBottom: 3 }}>
              <span style={{ fontSize: 13.5, fontWeight: 520 }}>
                {d.label}
                {d.sub ? <span className="muted small"> · {d.sub}</span> : null}
              </span>
              <span className="small" style={{ fontVariantNumeric: "tabular-nums", fontWeight: 600 }}>
                {format(d.value)}
              </span>
            </div>
            <div style={{
              position: "relative", height: 10, background: "var(--plane)",
              borderRadius: 4, overflow: "hidden",
            }}>
              <div style={{
                width: `${w}%`, height: "100%",
                background: d.color ?? "var(--series-1)",
                borderRadius: 4,
              }} />
              {baseline !== undefined && (
                <div style={{
                  position: "absolute", top: -2, bottom: -2,
                  left: `${(baseline / hi) * 100}%`,
                  borderLeft: "2px dashed var(--axis)",
                }} />
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

/** Raw against adjusted, as a dumbbell. The gap between the dots *is* the
 *  confounding, which is the point the chart has to make. */
export function Dumbbell({
  data, fmt,
}: {
  data: { label: string; raw: number; adj: number; verdict: string }[];
  fmt?: Fmt;
}) {
  const format = (v: number) => fmtVal(v, fmt);
  const [hover, setHover] = useState<number | null>(null);
  const all = data.flatMap((d) => [d.raw, d.adj]);
  const lo = Math.min(...all, 0), hi = Math.max(...all, 0);
  const pad = (hi - lo) * 0.12 || 1;
  const x = (v: number) => ((v - lo + pad) / (hi - lo + pad * 2)) * 100;
  const rowH = 34;
  const zero = x(0);

  return (
    <div className="chart">
      <div className="row small" style={{ gap: 14, marginBottom: 10 }}>
        <span className="row" style={{ gap: 6 }}>
          <span style={{ width: 9, height: 9, borderRadius: 999, background: "var(--series-2)", display: "inline-block" }} />
          Raw difference
        </span>
        <span className="row" style={{ gap: 6 }}>
          <span style={{ width: 9, height: 9, borderRadius: 999, background: "var(--series-1)", display: "inline-block" }} />
          After allowing for syndrome
        </span>
      </div>
      {/* Laid out in HTML, not a stretched SVG: a viewBox scaled only on x
          turns the circles into flat slivers, and ran the plot under the value
          labels. Each part now gets its own grid column. */}
      <div className="dumb">
        {data.map((d, i) => {
          const on = hover === i;
          const a = Math.min(x(d.raw), x(d.adj));
          const b = Math.max(x(d.raw), x(d.adj));
          return (
            <div key={d.label} className={`dumbrow${on ? " on" : ""}`}
                 onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>
              <span className="dumblabel">{d.label}</span>
              <span className="dumbtrack">
                <span className="dumbzero" style={{ left: `${zero}%` }} />
                <span className="dumbconn" style={{ left: `${a}%`, width: `${b - a}%` }} />
                <span className="dumbdot raw" style={{ left: `${x(d.raw)}%` }}
                      title={`Raw ${format(d.raw)}`} />
                <span className="dumbdot adj" style={{ left: `${x(d.adj)}%` }}
                      title={`Adjusted ${format(d.adj)}`} />
              </span>
              <span className="dumbval">
                <span style={{ color: "var(--series-2)" }}>{format(d.raw)}</span>
                <span className="muted"> &rarr; </span>
                <span style={{ color: "var(--series-1)", fontWeight: 650 }}>{format(d.adj)}</span>
              </span>
            </div>
          );
        })}
      </div>
      <div style={{ height: 4 }} />
    </div>
  );
}

/** Multi-series line with a crosshair and a shared tooltip. */
export function LineChart({
  series, x, fmt, height = 220, yLabel,
}: {
  series: { name: string; color: string; points: { x: string; y: number }[] }[];
  x: string[];
  fmt?: Fmt;
  height?: number;
  yLabel?: string;
}) {
  const yFormat = (v: number) => fmtVal(v, fmt);
  const [idx, setIdx] = useState<number | null>(null);
  // r must fit the longest series name, which is direct-labelled at the line
  // end instead of carried by a legend. Too small and the name is clipped.
  const W = 720, H = height, P = { t: 12, r: 108, b: 26, l: 44 };

  const ys = series.flatMap((s) => s.points.map((p) => p.y));
  const hi = Math.max(...ys, 0), lo = Math.min(...ys, 0);
  const top = hi + (hi - lo) * 0.1 || 1;
  const px = (i: number) => P.l + (i / Math.max(1, x.length - 1)) * (W - P.l - P.r);
  const py = (v: number) => P.t + (1 - (v - lo) / (top - lo || 1)) * (H - P.t - P.b);

  const ticks = useMemo(() => {
    const step = Math.max(1, Math.floor(x.length / 6));
    return x.map((v, i) => ({ v, i })).filter((t) => t.i % step === 0);
  }, [x]);
  const yTicks = [lo, lo + (top - lo) / 2, top];

  return (
    <div className="chart" style={{ position: "relative" }}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
           aria-label={`${series.map((s) => s.name).join(" and ")} over time`}
           onMouseLeave={() => setIdx(null)}
           onMouseMove={(e) => {
             const r = (e.currentTarget as SVGSVGElement).getBoundingClientRect();
             const rel = ((e.clientX - r.left) / r.width) * W;
             const i = Math.round(((rel - P.l) / (W - P.l - P.r)) * (x.length - 1));
             setIdx(Math.max(0, Math.min(x.length - 1, i)));
           }}>
        {yTicks.map((t) => (
          <g key={t}>
            <line x1={P.l} x2={W - P.r} y1={py(t)} y2={py(t)} stroke="var(--grid)" strokeWidth={1} />
            <text className="axistick" x={P.l - 8} y={py(t) + 4} textAnchor="end">{yFormat(t)}</text>
          </g>
        ))}
        {ticks.map((t) => (
          <text key={t.v} className="axistick" x={px(t.i)} y={H - 8} textAnchor="middle">
            {t.v.slice(0, 7)}
          </text>
        ))}
        {idx !== null && (
          <line x1={px(idx)} x2={px(idx)} y1={P.t} y2={H - P.b}
                stroke="var(--axis)" strokeWidth={1} strokeDasharray="3 3" />
        )}
        {series.map((s) => {
          const d = s.points
            .map((p, i) => `${i ? "L" : "M"}${px(i)},${py(p.y)}`)
            .join(" ");
          const last = s.points[s.points.length - 1];
          return (
            <g key={s.name}>
              <path d={d} fill="none" stroke={s.color} strokeWidth={2}
                    strokeLinejoin="round" strokeLinecap="round" />
              {/* direct label at the line end, so identity is never colour alone */}
              <text x={W - P.r + 6} y={py(last.y) + 4} fontSize={11.5}
                    fill="var(--text-2)" fontWeight={600}>{s.name}</text>
              {idx !== null && s.points[idx] && (
                <circle cx={px(idx)} cy={py(s.points[idx].y)} r={4.5} fill={s.color}
                        stroke="var(--surface-1)" strokeWidth={2} />
              )}
            </g>
          );
        })}
      </svg>
      {idx !== null && (
        <div style={{
          position: "absolute", top: 4,
          left: `calc(${(px(idx) / W) * 100}% + 8px)`,
          transform: px(idx) > W * 0.6 ? "translateX(-110%)" : undefined,
          background: "var(--surface-1)", border: "1px solid var(--ring)",
          borderRadius: 7, padding: "7px 10px", fontSize: 12.5, pointerEvents: "none",
          boxShadow: "0 2px 10px rgba(0,0,0,0.08)", whiteSpace: "nowrap", zIndex: 5,
        }}>
          <div style={{ fontWeight: 650, marginBottom: 2 }}>{x[idx]}</div>
          {series.map((s) => (
            <div key={s.name} className="row" style={{ gap: 6, justifyContent: "space-between" }}>
              <span className="row" style={{ gap: 5 }}>
                <span style={{ width: 8, height: 8, borderRadius: 999, background: s.color, display: "inline-block" }} />
                {s.name}
              </span>
              <strong style={{ fontVariantNumeric: "tabular-nums" }}>
                {s.points[idx] ? yFormat(s.points[idx].y) : "—"}
              </strong>
            </div>
          ))}
        </div>
      )}
      {yLabel && <div className="small muted" style={{ marginTop: 2 }}>{yLabel}</div>}

      {/* The table-view twin. A tooltip must never be the only way to read a
          value, so every point is also reachable as text and by keyboard. */}
      <p className="small muted" style={{ marginTop: 4 }}>
        Neither axis starts at zero: this shows how the two move together, not
        their size.
      </p>
      <Accordion type="single" collapsible className="tableview">
        <AccordionItem value="numbers">
          <AccordionTrigger>Show the numbers</AccordionTrigger>
          <AccordionContent>
        <div className="tablewrap" style={{ maxHeight: 300, overflowY: "auto" }}>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Month</TableHead>
                {series.map((s) => <TableHead key={s.name} className="num">{s.name}</TableHead>)}
              </TableRow>
            </TableHeader>
            <TableBody>
              {x.map((xv, i) => (
                <TableRow key={xv}>
                  <TableCell style={{ fontVariantNumeric: "tabular-nums" }}>{xv}</TableCell>
                  {series.map((s) => (
                    <TableCell key={s.name} className="num">
                      {s.points[i] ? yFormat(s.points[i].y) : "\u2014"}
                    </TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </AccordionContent>
        </AccordionItem>
      </Accordion>
    </div>
  );
}

/* ------------------------------------------------------------------ *
 * Forest plot: a point estimate with its confidence interval, against
 * a reference line. The right form for rate ratios, because whether an
 * interval crosses 1 is the whole question. Log scale, since a ratio of
 * 0.8 and one of 1.25 are the same size of effect in opposite
 * directions and a linear axis would hide that.
 * ------------------------------------------------------------------ */
export type ForestRow = {
  label: string; where?: string;
  value: number; lo: number; hi: number;
  p?: number; pAdj?: number;
};

export function Forest({
  data, refValue = 1, fmt, refLabel = "no difference",
}: {
  data: ForestRow[];
  refValue?: number;
  fmt?: Fmt;
  refLabel?: string;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const f = (v: number) => fmtVal(v, fmt ?? { decimals: 2 });

  const lows = data.map((d) => d.lo).concat(refValue);
  const highs = data.map((d) => d.hi).concat(refValue);
  const lo = Math.min(...lows) * 0.92;
  const hi = Math.max(...highs) * 1.08;
  const L = Math.log(lo), H = Math.log(hi);
  const x = (v: number) => ((Math.log(v) - L) / (H - L)) * 100;

  // ticks a clinician reads: halving, no change, doubling, where they fit
  const ticks = [0.5, 0.67, 1, 1.5, 2].filter((t) => t >= lo && t <= hi);

  return (
    <div className="chart">
      <div className="forest">
        {data.map((d, i) => {
          const crosses = d.lo <= refValue && d.hi >= refValue;
          return (
            <div key={d.label} className={`forestrow${hover === i ? " on" : ""}`}
                 onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>
              <span className="forestlabel">
                {d.label}
                {d.where && <span className="small muted"> &middot; {d.where}</span>}
              </span>
              <span className="foresttrack">
                <span className="forestref" style={{ left: `${x(refValue)}%` }} />
                <span className="forestci"
                      style={{ left: `${x(d.lo)}%`, width: `${x(d.hi) - x(d.lo)}%` }} />
                <span className={`forestdot${crosses ? " crosses" : ""}`}
                      style={{ left: `${x(d.value)}%` }} />
              </span>
              <span className="forestval">
                <strong>{f(d.value)}</strong>
                <span className="muted"> [{f(d.lo)}, {f(d.hi)}]</span>
              </span>
            </div>
          );
        })}
        {/* the axis, aligned to the same track column */}
        <div className="forestrow forestaxis">
          <span />
          <span className="foresttrack">
            {ticks.map((t) => (
              <span key={t} className="foresttick" style={{ left: `${x(t)}%` }}>
                {t === refValue ? refLabel : f(t)}
              </span>
            ))}
          </span>
          <span />
        </div>
      </div>

      <Accordion type="single" collapsible className="tableview">
        <AccordionItem value="numbers">
          <AccordionTrigger>Show the numbers</AccordionTrigger>
          <AccordionContent>
        <div className="tablewrap">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Programme</TableHead><TableHead>Compared with</TableHead>
                <TableHead className="num">Rate ratio</TableHead><TableHead className="num">95% CI</TableHead>
                <TableHead className="num">p</TableHead><TableHead className="num">p adjusted</TableHead>
                <TableHead>Crosses 1?</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.map((d) => {
                const crosses = d.lo <= refValue && d.hi >= refValue;
                return (
                  <TableRow key={d.label}>
                    <TableCell>{d.label}</TableCell>
                    <TableCell className="small muted">{d.where ?? "—"}</TableCell>
                    <TableCell className="num">{f(d.value)}</TableCell>
                    <TableCell className="num">[{f(d.lo)}, {f(d.hi)}]</TableCell>
                    <TableCell className="num">{d.p != null ? d.p : "—"}</TableCell>
                    <TableCell className="num">{d.pAdj != null ? d.pAdj : "—"}</TableCell>
                    <TableCell>{crosses ? "Yes — not distinguishable from chance" : "No"}</TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </div>
      </AccordionContent>
        </AccordionItem>
      </Accordion>
    </div>
  );
}

/* ------------------------------------------------------------------ *
 * Scatter. Positioned in HTML so the dots stay round at any width.
 * ------------------------------------------------------------------ */
export function Scatter({
  points, xLabel, yLabel, xFmt, yFmt, height = 300,
}: {
  points: { x: number; y: number; label: string; sub?: string }[];
  xLabel: string; yLabel: string;
  xFmt?: Fmt; yFmt?: Fmt;
  height?: number;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const xs = points.map((p) => p.x), ys = points.map((p) => p.y);
  // A scatter shows a relationship, not magnitude from zero, so the axes are
  // padded around the data instead of anchored at 0 - otherwise two narrow
  // rate ranges collapse into one corner. The caption says they do not start
  // at zero.
  const padRange = (v: number[]) => {
    const a = Math.min(...v), b = Math.max(...v);
    const pad = (b - a) * 0.09 || 1;
    return [a - pad, b + pad] as const;
  };
  const [x0, x1] = padRange(xs);
  const [y0, y1] = padRange(ys);
  const px = (v: number) => ((v - x0) / (x1 - x0)) * 100;
  const py = (v: number) => ((v - y0) / (y1 - y0)) * 100;
  const fx = (v: number) => fmtVal(v, xFmt ?? { decimals: 0 });
  const fy = (v: number) => fmtVal(v, yFmt ?? { decimals: 0 });
  const h = hover != null ? points[hover] : null;

  return (
    <div className="chart">
      <div className="small muted" style={{ marginBottom: 4 }}>
        {yLabel} &uarr;
      </div>
      <div className="scatterwrap" style={{ height, maxWidth: 620 }}>
        <div className="scatteryaxis">
          <span>{fy(y1)}</span><span>{fy(y0)}</span>
        </div>
        <div className="scatterplot">
          {[0.25, 0.5, 0.75].map((g) => (
            <span key={g} className="scattergrid" style={{ bottom: `${g * 100}%` }} />
          ))}
          {points.map((p, i) => (
            <span key={p.label} className={`scatterdot${hover === i ? " on" : ""}`}
                  style={{ left: `${px(p.x)}%`, bottom: `${py(p.y)}%` }}
                  onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}
                  tabIndex={0} role="img"
                  aria-label={`${p.label}: ${fx(p.x)} ${xLabel}, ${fy(p.y)} ${yLabel}`}
                  onFocus={() => setHover(i)} onBlur={() => setHover(null)} />
          ))}
          {h && (
            <span className="scattertip" style={{
              left: `${px(h.x)}%`, bottom: `${py(h.y)}%`,
              transform: px(h.x) > 60 ? "translate(-108%, 50%)" : "translate(12px, 50%)",
            }}>
              <strong>{h.label}</strong>
              <span className="small">{fx(h.x)} {xLabel} &middot; {fy(h.y)} {yLabel}</span>
              {h.sub && <span className="small muted">{h.sub}</span>}
            </span>
          )}
        </div>
      </div>
      {/* same grid as .scatterwrap, so the axis lines up with the plot */}
      <div className="scatterxaxis" style={{ maxWidth: 620 }}>
        <span />
        <span className="scatterxticks">
          <span>{fx(x0)}</span>
          <span className="small muted">{xLabel} &rarr;</span>
          <span>{fx(x1)}</span>
        </span>
      </div>

      <p className="small muted" style={{ marginTop: 4 }}>
        Neither axis starts at zero: this shows how the two move together, not
        their size.
      </p>
      <Accordion type="single" collapsible className="tableview">
        <AccordionItem value="numbers">
          <AccordionTrigger>Show the numbers</AccordionTrigger>
          <AccordionContent>
        <div className="tablewrap" style={{ maxHeight: 300, overflowY: "auto" }}>
          <Table>
            <TableHeader>
              <TableRow><TableHead>Community</TableHead><TableHead className="num">{xLabel}</TableHead><TableHead className="num">{yLabel}</TableHead></TableRow>
            </TableHeader>
            <TableBody>
              {/* alphabetical: a list sorted by a rate is a ranking, which the ground rules bar */}
              {[...points].sort((a, b) => a.label.localeCompare(b.label)).map((p) => (
                <TableRow key={p.label}>
                  <TableCell>{p.label}</TableCell>
                  <TableCell className="num">{fx(p.x)}</TableCell>
                  <TableCell className="num">{fy(p.y)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </AccordionContent>
        </AccordionItem>
      </Accordion>
    </div>
  );
}
