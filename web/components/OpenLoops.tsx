"use client";

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { useMemo, useState } from "react";
import type { OpenLoop } from "@/lib/data";
import Signoff from "@/components/Signoff";

/** The clinic nurse's list: positive results with no treatment recorded, for
 *  one community at a time, oldest first. Communities are offered A to Z and
 *  never in order of how many open loops they have -- that would rank them. */
type Expected = Record<string, { tests: number | null; cartridges: number | null;
                                 lo: number; hi: number }>;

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
          {expected[community].tests} tests, and in 8 months out of 10 between{" "}
          {expected[community].lo} and {expected[community].hi}
          {expected[community].cartridges != null
            ? `. Order about ${expected[community].cartridges} analyser cartridges — the top of that range`
            : " (lab pathway: no analyser here)"}
          . Based on this clinic&rsquo;s own wet-season months, with the range measured by
          backtesting the same method on 2025. One clinic averages around seven tests a
          month, and counts that small cannot be pinned down more tightly than this &mdash;
          which is the argument for ordering high. A clinic that runs out is back on the
          lab pathway, where nearly twice as many positives go untreated.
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
      <Signoff
        subject={community}
        what="list"
        lines={rows.map((l) =>
          `${l.visit}  ${String(l.date)}  ${l.path}  referred: ${l.referred ? "yes" : "no"}` +
          `  follow-up: ${l.followedUp ? "done" : "NOT DONE"}`)}
      />

      <p className="small muted">
        Synthetic records. In real use this list stays inside the clinic: it goes to
        a named nurse, who decides what to do. It predicts nothing about anyone and
        scores no one.
      </p>
    </div>
  );
}
