"use client";

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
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
        <Select value={community} onValueChange={setCommunity}>
          <SelectTrigger id="loop-community" className="w-[260px]">
            <SelectValue placeholder="Choose a clinic" />
          </SelectTrigger>
          <SelectContent>
            {names.map((c) => <SelectItem key={c} value={c}>{c}</SelectItem>)}
          </SelectContent>
        </Select>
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
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Visit</TableHead><TableHead>Date</TableHead><TableHead>Tested by</TableHead>
              <TableHead>Referred</TableHead><TableHead>Follow-up done</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((l) => (
              <TableRow key={l.visit}>
                <TableCell style={{ fontVariantNumeric: "tabular-nums" }}>{l.visit}</TableCell>
                <TableCell style={{ fontVariantNumeric: "tabular-nums" }}>{String(l.date)}</TableCell>
                <TableCell>{l.path}</TableCell>
                <TableCell>{l.referred ? "Yes" : "No"}</TableCell>
                <TableCell>{l.followedUp ? "Yes" : <strong>No</strong>}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      <p className="small muted">
        Synthetic records. In real use this list stays inside the clinic: it goes to
        a named nurse, who decides what to do. It predicts nothing about anyone and
        scores no one.
      </p>
    </div>
  );
}
