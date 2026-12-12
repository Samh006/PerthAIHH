"use client";

import { useState } from "react";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

type Pt = { ym: string; tests: number };
type Proj = { ym: string; tests: number; lo: number; hi: number; wet: boolean };

const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const label = (ym: string) => `${MON[+ym.slice(5, 7) - 1]} ${ym.slice(0, 4)}`;

/**
 * Workload, recorded and then projected, with the uncertainty drawn rather
 * than described. One series, so no legend: the history is solid, the
 * projection is the same hue dashed, and the band is that hue at low alpha.
 * The band is the measured backtest error, not an assumption.
 */
export default function Projection({
  history, months, band, backtestMeanErr, backtestN,
}: {
  history: Pt[]; months: Proj[];
  band: number; backtestMeanErr: number; backtestN: number;
}) {
  const [hi, setHi] = useState<number | null>(null);

  const all = [...history.map((h) => ({ ...h, proj: false as const })),
               ...months.map((m) => ({ ...m, proj: true as const }))];
  const W = 720, H = 250, P = { t: 16, r: 24, b: 30, l: 48 };
  const raw = Math.max(...all.map((d) => ("hi" in d ? d.hi : d.tests)));
  // round the axis up to a clean step, so the labels are 0 / 250 / 500 rather
  // than 0 / 246 / 491
  const step = Math.pow(10, Math.floor(Math.log10(raw))) / 2;
  const top = Math.ceil((raw * 1.04) / step) * step;
  const px = (i: number) => P.l + (i / (all.length - 1)) * (W - P.l - P.r);
  const py = (v: number) => P.t + (1 - v / top) * (H - P.t - P.b);

  const cut = history.length - 1;              // last recorded month
  const line = (pts: { x: number; y: number }[]) =>
    pts.map((p, i) => `${i ? "L" : "M"}${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" ");

  const histPts = history.map((h, i) => ({ x: px(i), y: py(h.tests) }));
  // the projection starts at the last recorded point, so the two join up
  const projPts = [{ x: px(cut), y: py(history[cut].tests) },
                   ...months.map((m, i) => ({ x: px(history.length + i), y: py(m.tests) }))];
  const bandPath =
    line([{ x: px(cut), y: py(history[cut].tests) },
          ...months.map((m, i) => ({ x: px(history.length + i), y: py(m.hi) }))]) +
    " " +
    [...months].reverse().map((m, i) =>
      `L${px(history.length + months.length - 1 - i).toFixed(1)} ${py(m.lo).toFixed(1)}`).join(" ") +
    " Z";

  const ticks = all.map((d, i) => ({ d, i })).filter(({ i }) => i % 6 === 0 || i === all.length - 1);
  const h = hi != null ? all[hi] : null;

  return (
    <div className="chart" style={{ position: "relative" }}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
           aria-label="Tests a month, recorded then projected six months ahead"
           onMouseLeave={() => setHi(null)}
           onMouseMove={(e) => {
             const r = e.currentTarget.getBoundingClientRect();
             const rel = ((e.clientX - r.left) / r.width) * W;
             const i = Math.round(((rel - P.l) / (W - P.l - P.r)) * (all.length - 1));
             setHi(Math.max(0, Math.min(all.length - 1, i)));
           }}>
        {[0, 0.5, 1].map((g) => (
          <g key={g}>
            <line x1={P.l} x2={W - P.r} y1={py(top * g)} y2={py(top * g)} stroke="var(--grid)" />
            <text x={P.l - 8} y={py(top * g) + 4} textAnchor="end" fontSize="10.5" fill="var(--text-2)">
              {Math.round(top * g)}
            </text>
          </g>
        ))}

        <path d={bandPath} fill="var(--series-1)" opacity="0.18" />
        <path d={line(histPts)} fill="none" stroke="var(--series-1)" strokeWidth="2"
              strokeLinejoin="round" strokeLinecap="round" />
        <path d={line(projPts)} fill="none" stroke="var(--series-1)" strokeWidth="2"
              strokeDasharray="5 4" strokeLinecap="round" />

        {/* where the record stops and the projection starts */}
        <line x1={px(cut)} x2={px(cut)} y1={P.t} y2={H - P.b} stroke="var(--axis)" strokeDasharray="2 3" />
        <text x={px(cut) + 6} y={P.t + 10} fontSize="10.5" fill="var(--text-2)">record ends</text>

        {h && (
          <>
            <line x1={px(hi!)} x2={px(hi!)} y1={P.t} y2={H - P.b} stroke="var(--axis)" />
            <circle cx={px(hi!)} cy={py(h.tests)} r="4.5" fill="var(--series-1)"
                    stroke="var(--surface-1)" strokeWidth="2" />
          </>
        )}

        {ticks.map(({ d, i }) => (
          <text key={d.ym} x={px(i)} y={H - 10} fontSize="10.5" fill="var(--text-2)"
                /* the last label would otherwise run off the right edge */
                textAnchor={i === all.length - 1 ? "end" : i === 0 ? "start" : "middle"}>
            {label(d.ym)}
          </text>
        ))}
      </svg>

      {h && (
        <div className="scattertip" style={{
          position: "absolute", top: 10,
          left: `${(px(hi!) / W) * 100}%`,
          transform: px(hi!) > W * 0.6 ? "translateX(-108%)" : "translateX(12px)",
        }}>
          <strong>{label(h.ym)}</strong>
          <span className="small">
            {Math.round(h.tests)} tests{h.proj ? " projected" : " recorded"}
          </span>
          {h.proj && <span className="small muted">likely {h.lo} to {h.hi}</span>}
        </div>
      )}

      <p className="small muted" style={{ marginTop: 6 }}>
        Solid is what happened; dashed with a band is projected. The band is
        &plusmn;{band}% &mdash; the measured error when this same method was
        backtested against {backtestN} months it had not seen, where it was out
        by {backtestMeanErr}% on average.
      </p>

      <Accordion type="single" collapsible className="tableview">
        <AccordionItem value="numbers">
          <AccordionTrigger>Show the numbers</AccordionTrigger>
          <AccordionContent>
            <div className="tablewrap">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Month</TableHead>
                    <TableHead className="num">Tests</TableHead>
                    <TableHead className="num">Likely range</TableHead>
                    <TableHead>Season</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {months.map((m) => (
                    <TableRow key={m.ym}>
                      <TableCell>{label(m.ym)}</TableCell>
                      <TableCell className="num"><strong>{m.tests}</strong></TableCell>
                      <TableCell className="num">{m.lo} to {m.hi}</TableCell>
                      <TableCell>{m.wet ? "Wet" : "Dry"}</TableCell>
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
