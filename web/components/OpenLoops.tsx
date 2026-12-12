"use client";

import { useMemo, useState } from "react";
import type { OpenLoop } from "@/lib/data";

/** The clinic nurse's list: positive results with no treatment recorded, for
 *  one community at a time, oldest first. Communities are offered A to Z and
 *  never in order of how many open loops they have -- that would rank them. */
type Expected = Record<string, { tests: number | null; cartridges: number | null }>;

export default function OpenLoops({ loops, expected }: { loops: OpenLoop[]; expected?: Expected }) {
  const names = useMemo(
    () => Array.from(new Set(loops.map((l) => l.community))).sort((a, b) => a.localeCompare(b)),
    [loops]
  );
  const [community, setCommunity] = useState(names[0] ?? "");
  const rows = loops
    .filter((l) => l.community === community)
    .sort((a, b) => String(a.date).localeCompare(String(b.date)));

  return (
    <div className="stack" style={{ gap: 12 }}>
      <div className="row" style={{ gap: 10 }}>
        <label className="small muted" htmlFor="loop-community">Clinic</label>
        <select id="loop-community" value={community}
                onChange={(e) => setCommunity(e.target.value)}
                style={{
                  font: "inherit", fontSize: 13.5, padding: "6px 10px", borderRadius: 7,
                  border: "1px solid var(--ring)", background: "var(--surface-1)",
                  color: "var(--text-1)",
                }}>
          {names.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <span className="small muted">
          {rows.length} positive {rows.length === 1 ? "result" : "results"} with no treatment recorded
        </span>
      </div>
      {expected?.[community]?.tests != null && (
        <p className="small" style={{ margin: 0 }}>
          <strong>Planning for next month (a wet-season month):</strong> expect about{" "}
          {expected[community].tests} tests
          {expected[community].cartridges != null
            ? `, so about ${expected[community].cartridges} analyser cartridges`
            : " (lab pathway: no analyser here)"}
          . Based on this clinic&rsquo;s own wet-season months. Forecasts like this were off by
          about 30% either way when we tested them on 2025, which is close to the limit chance
          sets for counts this size, so order with a margin.
        </p>
      )}
      <div className="tablewrap" style={{ maxHeight: 300, overflowY: "auto" }}>
        <table>
          <thead>
            <tr>
              <th>Visit</th><th>Date</th><th>Tested by</th>
              <th>Referred</th><th>Follow-up done</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((l) => (
              <tr key={l.visit}>
                <td style={{ fontVariantNumeric: "tabular-nums" }}>{l.visit}</td>
                <td style={{ fontVariantNumeric: "tabular-nums" }}>{String(l.date)}</td>
                <td>{l.path}</td>
                <td>{l.referred ? "Yes" : "No"}</td>
                <td>{l.followedUp ? "Yes" : <strong>No</strong>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="small muted">
        Synthetic records. In real use this list stays inside the clinic: it goes to
        a named nurse, who decides what to do. It predicts nothing about anyone and
        scores no one.
      </p>
    </div>
  );
}
