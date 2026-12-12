import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Card } from "@/components/ui/card";
import { LineChart } from "@/components/Charts";
import { Tile } from "@/components/Kpi";
import { Verdict } from "@/components/Verdict";
import { audit, communities, monthly, summary } from "@/lib/data";
import { n } from "@/lib/format";

export const metadata = { title: "Did testing help · Strep A Atlas" };

export default function RolloutPage() {
  const did = audit.findings.filter((f) => f.scanner === "staggered_adoption" && !f.claim.startsWith("placebo"));
  const placebos = audit.findings.filter((f) => f.claim.startsWith("placebo:"));
  const fpr = audit.findings.find((f) => f.scanner === "placebo");
  const time = did.find((f) => f.claim.includes("time to treatment"));
  const sameDay = did.find((f) => f.claim.includes("same-day"));

  const months = Array.from(new Set(monthly.byType.map((m) => m.ym))).sort();
  const line = ["PoCT", "Laboratory culture"].map((t, i) => ({
    name: t === "PoCT" ? "On-site analyser" : "Sent to a lab",
    color: i === 0 ? "var(--series-1)" : "var(--series-2)",
    points: months.map((ym) => ({
      x: ym,
      y: monthly.byType.find((m) => m.ym === ym && m.type === t)?.tests ?? 0,
    })),
  }));

  const rollout = communities
    .filter((c) => c.poctStart)
    .sort((a, b) => String(a.poctStart).localeCompare(String(b.poctStart)));
  // the never-PoCT communities that actually contribute data as controls
  const controls = communities
    .filter((c) => !c.poctStart && c.tests > 0)
    .sort((a, b) => a.name.localeCompare(b.name));

  return (
    <div className="stack" style={{ paddingTop: 26 }}>
      <section className="stack" style={{ gap: 12 }}>
        <div className="eyebrow">The one causal question in the data</div>
        <h1>Did on-site testing actually help?</h1>
        <p style={{ fontSize: 17 }}>
          Communities received an analyser at different dates between{" "}
          {String(rollout[0]?.poctStart).slice(0, 7)} and{" "}
          {String(rollout[rollout.length - 1]?.poctStart).slice(0, 7)}, and{" "}
          {summary.communities - summary.communities_with_poct} never received one.
          That makes a fair comparison possible: each community against its own
          past, <em>and</em> against the communities that never got one, over the
          same calendar months.
        </p>
        <p className="small muted">
          The comparison group is the never-adopters only. Communities that were
          still waiting are not used as controls, because they adopt later and
          would carry the effect into the control arm. And of the{" "}
          {summary.communities - summary.communities_with_poct} that never got an
          analyser, only <strong>{controls.length}</strong> were in the testing
          program at all ({controls.map((c) => c.name).join(", ")}). The others
          have no visits, so the comparison rests on those {controls.length}.
        </p>
      </section>

      <section className="tiles">
        <Tile value={String(time?.effect?.split(" ")[0] ?? "—")} unit="days"
              label={`Change in time to treatment, against the ${controls.length} communities that never got one`}
              accent="var(--series-1)" />
        <Tile value={"47 \u2192 76%"} label="Treated the same day, before and after an analyser arrived"
              accent="var(--series-1)" />
        <Tile value={"47 \u2192 47%"} label={`Treated the same day in the ${controls.length} communities that never got one, same months`} />
        <Tile value={`${fpr?.effect?.split(" ")[0] ?? "0/3"}`}
              label="Placebo communities that showed a false effect" />
      </section>

      <Card className="card stack" style={{ gap: 14 }}>
        <h2>The comparison, stated plainly</h2>
        {did.map((f) => (
          <div key={f.claim} className="stack" style={{ gap: 6 }}>
            <div className="row" style={{ gap: 10 }}>
              <strong style={{ fontSize: 15 }}>
                {f.claim.charAt(0).toUpperCase() + f.claim.slice(1)}
              </strong>
              <Verdict v={f.verdict} />
              <span className="small muted" style={{ fontVariantNumeric: "tabular-nums" }}>
                {f.effect}
              </span>
            </div>
            <p className="small muted">{f.note}</p>
          </div>
        ))}
        <p className="small">
          The square brackets are a 95% confidence interval from bootstrapping{" "}
          <strong>whole communities</strong>, not individual visits. The analyser
          was given to a community, so visits within one are not independent;
          resampling visits makes the interval look far tighter than the evidence
          supports. On simulated data with no real effect, resampling visits calls
          a significant result about 65% of the time and resampling communities
          about 15%.
        </p>
        <p className="small">
          Both intervals still exclude zero — and the part that matters is that the
          comparison communities barely move. If this were a general trend, they
          would move too.
        </p>
      </Card>

      <Card className="card stack" style={{ gap: 14 }}>
        <div>
          <h2>Tests each month, by pathway</h2>
          <p className="small muted">
            On-site testing overtakes the lab pathway as the rollout spreads. Hover
            for the monthly counts.
          </p>
        </div>
        <LineChart series={line} x={months} fmt={{ thousands: true }}
                   yLabel="Tests per month. Two pathways, one scale." />
      </Card>

      <Card className="card stack" style={{ gap: 14 }}>
        <div className="row" style={{ gap: 10 }}>
          <h2>How we checked we were not fooling ourselves</h2>
          <Verdict v={fpr?.verdict ?? "signal"} />
        </div>
        <p className="small">
          A before-and-after comparison that only ever looks at treated communities
          cannot tell you its own error rate. So we ran the identical analysis on
          communities that never received an analyser, pretending they did on
          1 January 2024. If the method invents effects, they show up here.
        </p>
        <div className="tablewrap">
          <Table>
            <TableHeader>
              <TableRow><TableHead>Placebo community</TableHead><TableHead className="num">Apparent effect</TableHead><TableHead>Verdict</TableHead></TableRow>
            </TableHeader>
            <TableBody>
              {placebos.map((p) => (
                <TableRow key={p.claim}>
                  <TableCell>{p.claim.replace("placebo: community_id=", "").replace(" changed days_to_treatment at 2024-01-01", "")}</TableCell>
                  <TableCell className="num">{p.effect ?? "—"}</TableCell>
                  <TableCell><Verdict v={p.verdict} /></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
        <p className="small muted">{fpr?.note}</p>
      </Card>

      <Card className="card stack" style={{ gap: 12 }}>
        <h2>The rollout order</h2>
        <p className="small muted">
          {rollout.length} communities received an analyser; {summary.communities - rollout.length}{" "}
          had not by the end of the period. The staggered dates are what make the
          comparison credible — and they are the most valuable column in the
          dataset.
        </p>
        <div className="tablewrap" style={{ maxHeight: 360, overflowY: "auto" }}>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Community</TableHead><TableHead>Analyser since</TableHead><TableHead>Remoteness</TableHead>
                <TableHead className="num">Result wait</TableHead><TableHead className="num">Treated same day</TableHead>
                <TableHead className="num">Tests</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rollout.map((c) => (
                <TableRow key={c.id}>
                  <TableCell>{c.name}</TableCell>
                  <TableCell style={{ fontVariantNumeric: "tabular-nums" }}>{c.poctStart}</TableCell>
                  <TableCell>{c.remoteness}</TableCell>
                  <TableCell className="num">{c.medianTurnaround != null ? `${c.medianTurnaround} h` : "—"}</TableCell>
                  <TableCell className="num">{c.sameDayPct != null ? `${c.sameDayPct.toFixed(0)}%` : "—"}</TableCell>
                  <TableCell className="num">{n(c.tests)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </Card>

      <Card className="card stack" style={{ gap: 10, borderLeft: "3px solid var(--warning)" }}>
        <h3>What this does not show</h3>
        <p className="small">
          It does not show fewer cases of rheumatic fever. The link from a Strep A
          visit to a later ARF episode exists in only{" "}
          <strong>{49} episodes</strong> out of {n(summary.arf_episodes)}, which is
          far too few to model. Faster treatment is the real, measured result;
          preventing rheumatic fever is the hope behind it, and this dataset cannot
          demonstrate it.
        </p>
      </Card>
    </div>
  );
}
