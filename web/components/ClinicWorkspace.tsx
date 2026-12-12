"use client";

import { useEffect, useMemo, useState } from "react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Tile } from "@/components/Kpi";
import { LineChart } from "@/components/Charts";
import { cascade, communities, monthly } from "@/lib/data";

/**
 * One clinic's Monday screen: who still needs a call, what next month needs,
 * and how testing is tracking. One clinic at a time, offered A to Z, never in
 * order of any measure -- that would rank communities. Ticks are saved in this
 * browser only; nothing leaves the device.
 */

const STATUS_KEY = "clinic-followup-status";
type St = "tried" | "done";
const PICK_KEY = "clinic-selected";

type Expected = Record<string, { tests: number | null; cartridges: number | null; lo: number; hi: number }>;
const expected = cascade.forecast.expected as unknown as Expected;

const MONTHS = Array.from(new Set(monthly.byCommunity.map((r) => r.ym))).sort();
const fmtMonth = (ym: string) =>
  new Date(`${ym}-01T00:00:00`).toLocaleDateString("en-AU", { month: "short", year: "numeric" });

function Info({ children }: { children: React.ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <button type="button" className="infodot" aria-label="What this means">i</button>
      </TooltipTrigger>
      <TooltipContent className="max-w-[280px]">{children}</TooltipContent>
    </Tooltip>
  );
}

export default function ClinicWorkspace() {
  const clinics = useMemo(
    () => communities.filter((c) => c.tests > 0).sort((a, b) => a.name.localeCompare(b.name)),
    []
  );
  const [name, setName] = useState(clinics[0]?.name ?? "");
  const [status, setStatus] = useState<Record<string, St>>({});
  const [show, setShow] = useState<"todo" | "all">("todo");

  // restore the last clinic and the ticks, after hydration
  useEffect(() => {
    try {
      const q = new URLSearchParams(window.location.search).get("c");
      const saved = q ?? localStorage.getItem(PICK_KEY);
      if (saved && clinics.some((c) => c.name === saved)) setName(saved);
      setStatus(JSON.parse(localStorage.getItem(STATUS_KEY) ?? "{}"));
    } catch { /* storage unavailable: start fresh */ }
  }, [clinics]);

  const pick = (v: string) => {
    setName(v);
    try { localStorage.setItem(PICK_KEY, v); } catch {}
  };
  const save = (next: Record<string, St>) => {
    try { localStorage.setItem(STATUS_KEY, JSON.stringify(next)); } catch {}
    return next;
  };
  // click the state a row is in to clear it; click the other to switch
  const mark = (visit: string, s: St) =>
    setStatus((prev) => {
      const next = { ...prev };
      if (next[visit] === s) delete next[visit]; else next[visit] = s;
      return save(next);
    });

  const c = clinics.find((x) => x.name === name) ?? clinics[0];
  const loops = cascade.openLoops
    .filter((l) => l.community === c.name)
    .sort((a, b) => String(a.date).localeCompare(String(b.date)));
  const nDone = loops.filter((l) => status[l.visit] === "done").length;
  const nTried = loops.filter((l) => status[l.visit] === "tried").length;
  const shown = show === "todo" ? loops.filter((l) => status[l.visit] !== "done") : loops;
  const resetClinic = () =>
    setStatus((prev) => {
      const next = { ...prev };
      loops.forEach((l) => delete next[l.visit]);
      return save(next);
    });

  const byMonth = new Map(monthly.byCommunity.filter((r) => r.id === c.id).map((r) => [r.ym, r.n]));
  const first = MONTHS.findIndex((m) => (byMonth.get(m) ?? 0) > 0);
  const span = MONTHS.slice(Math.max(0, first));
  const ex = expected[c.name];

  return (
    <TooltipProvider delayDuration={150}>
      <div className="stack" style={{ gap: 18 }}>
        {/* the clinic bar */}
        <Card className="card">
          <div className="row spread" style={{ gap: 12 }}>
            <div className="row" style={{ gap: 10 }}>
              <label className="small muted" htmlFor="clinic-pick">Clinic</label>
              <Select value={c.name} onValueChange={pick}>
                <SelectTrigger id="clinic-pick" className="w-[260px]">
                  <SelectValue placeholder="Choose a clinic" />
                </SelectTrigger>
                <SelectContent>
                  {clinics.map((x) => <SelectItem key={x.id} value={x.name}>{x.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="row" style={{ gap: 8 }}>
              <Badge variant="outline" className={`pill ${c.poctStart ? "pill-structural" : "pill-noise"}`}>
                {c.poctStart ? `Analyser since ${fmtMonth(c.poctStart.slice(0, 7))}` : "Lab pathway"}
              </Badge>
              {c.quietMonths > 0 && (
                <span className="row" style={{ gap: 4 }}>
                  <Badge variant="outline" className="pill pill-trivial">
                    Quiet {c.quietMonths} {c.quietMonths === 1 ? "month" : "months"}
                  </Badge>
                  <Info>
                    Months when testing fell well below this clinic&rsquo;s own level for
                    the same season. Fewer tests is not fewer cases: a closed road or a
                    staff gap looks the same. A prompt to ask why, not good news.
                  </Info>
                </span>
              )}
              <span className="small muted">{c.remoteness} &middot; {c.region}</span>
            </div>
          </div>
        </Card>

        {/* the numbers, counts beside every percentage */}
        <section className="tiles">
          <Tile value={c.tests.toLocaleString()} label="Tests, Jan 2023 to Nov 2025" />
          <Tile value={`${c.positivity?.toFixed(1)}%`}
                label={`Found Strep A: ${c.positives.toLocaleString()} of ${c.tests.toLocaleString()} tests`} />
          <Tile value={c.sameDayPct != null ? `${Math.round(c.sameDayPct)}%` : "—"}
                label="Of treated visits, treated the same day" accent="var(--series-1)" />
          <Tile value={`${loops.length - nDone}`}
                label={`Positives still to follow up${nTried ? `, ${nTried} not reached yet` : ""} (${loops.length} with no treatment recorded)`}
                accent={loops.length - nDone > 0 ? "var(--critical)" : "var(--good)"} />
        </section>

        <div className="clinicgrid">
          {/* the to-do list */}
          <Card className="card stack" style={{ gap: 12 }}>
            <div className="row spread">
              <h2 style={{ margin: 0 }}>
                Follow up{" "}
                <Info>
                  Positive results with no treatment recorded, oldest first. Mark
                  &ldquo;No answer&rdquo; when contact is missed, so the team can agree who
                  checks back and how. Losing touch is where these patients are lost:
                  follow-up was completed for 7% of them. A named nurse decides what
                  happens; the list predicts nothing about anyone.
                </Info>
              </h2>
              <Tabs value={show} onValueChange={(v) => setShow(v as "todo" | "all")}>
                <TabsList aria-label="Which results to show">
                  <TabsTrigger value="todo">To do</TabsTrigger>
                  <TabsTrigger value="all">All {loops.length}</TabsTrigger>
                </TabsList>
              </Tabs>
            </div>

            <div className="stack" style={{ gap: 4 }}>
              <div className="row spread small">
                <span>
                  <strong>{nDone}</strong> of {loops.length} done
                  {nTried > 0 && <span className="muted"> &middot; {nTried} no answer yet, needs a fallback</span>}
                </span>
                {nDone > 0 && (
                  <Button variant="ghost" size="xs" onClick={resetClinic}>Reset this clinic</Button>
                )}
              </div>
              <div className="progress" role="progressbar" aria-valuemin={0}
                   aria-valuemax={loops.length} aria-valuenow={nDone}>
                <span style={{ width: `${loops.length ? (100 * nDone) / loops.length : 0}%` }} />
              </div>
            </div>

            {shown.length === 0 ? (
              <p className="small muted" style={{ margin: "12px 0" }}>
                {loops.length === 0 ? "No positives without treatment at this clinic." : "All done for this clinic."}
              </p>
            ) : (
              <div className="tablewrap" style={{ maxHeight: 360, overflowY: "auto" }}>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Tested</TableHead><TableHead>Visit</TableHead>
                      <TableHead>Pathway</TableHead><TableHead>Referred</TableHead>
                      <TableHead className="num">Status</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {shown.map((l) => {
                      const st = status[l.visit];
                      const on = st === "done";
                      return (
                        <TableRow key={l.visit} className={on ? "rowdone" : undefined}>
                          <TableCell style={{ fontVariantNumeric: "tabular-nums" }}>{String(l.date)}</TableCell>
                          <TableCell style={{ fontVariantNumeric: "tabular-nums" }}>{l.visit}</TableCell>
                          <TableCell>{l.path}</TableCell>
                          <TableCell>{l.referred ? "Yes" : "No"}</TableCell>
                          <TableCell className="num">
                            <span className="row" style={{ gap: 6, justifyContent: "flex-end", flexWrap: "nowrap" }}>
                              {!on && (
                                <Button size="xs" variant="outline" aria-pressed={st === "tried"}
                                        className={st === "tried" ? "pill pill-trivial" : undefined}
                                        onClick={() => mark(l.visit, "tried")}>
                                  No answer
                                </Button>
                              )}
                              <Button size="xs" variant={on ? "secondary" : "outline"}
                                      aria-pressed={on} onClick={() => mark(l.visit, "done")}>
                                {on ? "✓ Done" : "Done"}
                              </Button>
                            </span>
                          </TableCell>
                        </TableRow>
                      );
                    })}
                  </TableBody>
                </Table>
              </div>
            )}
            <p className="small muted" style={{ margin: 0 }}>
              Synthetic records. Ticks are saved in this browser only.
            </p>
          </Card>

          {/* next month */}
          <Card className="card stack" style={{ gap: 10 }}>
            <h2 style={{ margin: 0 }}>
              Next month{" "}
              <Info>
                From this clinic&rsquo;s own wet-season months. The range is how far the
                same method was out when tested on 2025: about 8 months in 10 fall inside
                it. Order to the top, because a clinic that runs out of cartridges is back
                on the lab pathway, where nearly twice as many positives go untreated.
              </Info>
            </h2>
            {ex?.tests != null ? (
              <>
                <div className="bignum">{ex.tests}<span className="u"> tests expected</span></div>
                <div className="small muted">likely between {ex.lo} and {ex.hi}</div>
                <div className="rangebar" aria-hidden>
                  <span style={{ left: 0, right: 0 }} />
                  <i style={{ left: `${(100 * (ex.tests - ex.lo)) / Math.max(1, ex.hi - ex.lo)}%` }} />
                </div>
                {ex.cartridges != null ? (
                  <div className="orderbox">
                    <span className="small muted">Order</span>
                    <strong>{ex.cartridges} analyser cartridges</strong>
                  </div>
                ) : (
                  <div className="small">Lab pathway: no cartridges to order.</div>
                )}
              </>
            ) : (
              <p className="small muted">Not enough history at this clinic to forecast.</p>
            )}
          </Card>
        </div>

        {/* testing over time */}
        <Card className="card stack" style={{ gap: 8 }}>
          <h2 style={{ margin: 0 }}>
            Tests each month{" "}
            <Info>
              Wet-season months (November to April) bring about 1.4 times the tests, nearly
              the same every year, so compare a month with the same season, not the month before.
            </Info>
          </h2>
          <LineChart
            x={span}
            series={[{
              name: "Tests", color: "var(--series-1)",
              points: span.map((m) => ({ x: m, y: byMonth.get(m) ?? 0 })),
            }]}
            height={200}
          />
        </Card>

        {/* a teammate's offline trainer; relative link so it works under the Pages base path */}
        <Card className="card">
          <div className="row spread" style={{ gap: 12 }}>
            <div className="stack" style={{ gap: 2 }}>
              <strong>Practise a run on the analyser</strong>
              <span className="small muted">
                A 3D bench trainer, including what to do with an invalid result. In this data,
                30 invalid runs were abandoned, with only 1 retested.
              </span>
            </div>
            <Button asChild variant="outline" size="sm">
              <a href="../trainer/">Open the trainer</a>
            </Button>
          </div>
        </Card>
      </div>
    </TooltipProvider>
  );
}
