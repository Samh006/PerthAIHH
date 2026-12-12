"use client";

import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useState } from "react";
import { BarList } from "./Charts";

type F = {
  testsFlat: number; testsSeason: number; testsLastYear: number;
  posFlat: number; posSeason: number;
  meanTests: number; meanPositives: number; n: number;
};

/**
 * The forecast backtest. Every clinic's 2025 months predicted from its own
 * earlier months only.
 *
 * Bars are error, so SHORTER IS BETTER - the opposite of every other bar on
 * the site, which is why it says so above the chart and why the flat average
 * is drawn as the baseline to beat. The honest reading is that the gain is
 * small for workload and almost nothing for infection, so the chart is built
 * to make the size of the gain visible rather than the ranking.
 */
export default function Forecast({ f }: { f: F }) {
  const [what, setWhat] = useState<"tests" | "positives">("tests");
  const tests = what === "tests";

  const mean = tests ? f.meanTests : f.meanPositives;
  const flat = tests ? f.testsFlat : f.posFlat;
  const season = tests ? f.testsSeason : f.posSeason;
  const gain = ((flat - season) / flat) * 100;

  const rows = tests
    ? [
        { label: "Same season, median of earlier months", value: f.testsSeason, color: "var(--series-1)", sub: "best" },
        { label: "Flat average of all earlier months", value: f.testsFlat, color: "var(--neutral-ink, var(--text-2))" },
        { label: "Same month last year", value: f.testsLastYear, color: "var(--series-2)", sub: "worse than a flat average" },
      ]
    : [
        { label: "Same season, median of earlier months", value: f.posSeason, color: "var(--series-1)", sub: "best" },
        { label: "Flat average of all earlier months", value: f.posFlat, color: "var(--neutral-ink, var(--text-2))" },
      ];

  return (
    <div className="stack" style={{ gap: 12 }}>
      <div className="row spread" style={{ alignItems: "center", gap: 12 }}>
        <Tabs value={what} onValueChange={(v) => setWhat(v as "tests" | "positives")}>
          <TabsList aria-label="What is being forecast">
            <TabsTrigger value="tests">Tests &mdash; workload</TabsTrigger>
            <TabsTrigger value="positives">Positives &mdash; infection</TabsTrigger>
          </TabsList>
        </Tabs>
        <span className="small muted">
          {f.n.toLocaleString()} clinic-months backtested
        </span>
      </div>

      <p className="small muted">
        Bars are how far out the forecast was, so <strong>shorter is better</strong>.
        The dashed line is the flat average &mdash; the method to beat.
      </p>

      <BarList
        data={rows}
        fmt={{ decimals: 2 }}
        baseline={flat}
        baselineLabel={`flat average ${flat.toFixed(2)}`}
      />

      <div className="grid2" style={{ gap: 12 }}>
        <div className="stack" style={{ gap: 2 }}>
          <span className="eyebrow">A typical clinic-month</span>
          <span>
            {mean} {tests ? "tests" : "positives"}
          </span>
        </div>
        <div className="stack" style={{ gap: 2 }}>
          <span className="eyebrow">What the season buys you</span>
          <span>
            <strong>{gain.toFixed(0)}%</strong> less error than a flat average
            <span className="muted">
              {" "}({flat.toFixed(2)} &rarr; {season.toFixed(2)})
            </span>
          </span>
        </div>
      </div>

      <p className="small">
        {tests ? (
          <>
            Workload is forecastable. Knowing the season cuts the error by about a
            sixth, and the error left over is close to the floor that chance sets for
            counts this small. Note that the obvious method &mdash; same month last
            year &mdash; is <strong>worse than a flat average</strong>: one year is
            one noisy number, while a season median pools several.
          </>
        ) : (
          <>
            Infection is not. The season barely helps, and an error of{" "}
            {season.toFixed(2)} against a typical {mean} positives is nearly half of
            the quantity being predicted. Positivity varies no more than chance, and
            positives do not lead rheumatic fever. So we forecast cartridges and
            staffing for the coming season &mdash; not outbreaks.
          </>
        )}
      </p>
    </div>
  );
}
