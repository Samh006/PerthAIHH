import { Alert } from "@/components/ui/alert";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Card } from "@/components/ui/card";
import { BarList, Forest } from "@/components/Charts";
import { Tile } from "@/components/Kpi";
import OpenLoops from "@/components/OpenLoops";
import { Verdict } from "@/components/Verdict";
import { cascade } from "@/lib/data";
import { n } from "@/lib/format";

export const metadata = { title: "Close the loop · Strep A Atlas" };

const p = (v: number) => (v < 0.001 ? "< 0.001" : v.toFixed(2));
const r2 = (v: number) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(2)}`;

export default function LoopPage() {
  const [poct, lab] = cascade.steps;
  const { treat, speed, analyser } = cascade.arf;
  const g = Object.fromEntries(cascade.byGroup.map((x) => [x.group, x]));
  const per100 = (pct: number) => Math.round(pct);

  return (
    <div className="stack" style={{ paddingTop: 26 }}>
      <section className="stack" style={{ gap: 12 }}>
        <div className="eyebrow">Where we would take it</div>
        <h1>Close the loop</h1>
        <p style={{ fontSize: 17.5 }}>
          Everyone will tell you an on-site analyser saves two days. In this data,
          two days does not change what happens next. <strong>Being treated at all
          does</strong>, and the analyser nearly halves the number of people who are
          never treated.
        </p>
        <p className="small muted">
          Every figure on this page is reproduced by{" "}
          <code>analysis/10_care_cascade.py</code> and re-checked by{" "}
          <code>scripts/verify_findings.py</code> (checks C1 to C5).
        </p>
      </section>

      <section className="tiles">
        <Tile value={`${lab.untreatedPct}%`} label="Of positives never treated when the swab goes to a lab" />
        <Tile value={`${poct.untreatedPct}%`} label="Of positives never treated with an analyser on site"
              accent="var(--series-1)" />
        <Tile value={`${treat.a.pct.toFixed(1)}% vs ${treat.b.pct.toFixed(1)}%`}
              label="Rheumatic fever within 6 weeks: not treated vs treated (people already on the register)"
              accent="var(--series-1)" />
        <Tile value={`${speed.a.pct.toFixed(1)}% vs ${speed.b.pct.toFixed(1)}%`}
              label="Same: treated the same day vs 1 to 7 days later. No difference." />
      </section>

      <Card className="card stack" style={{ gap: 16 }}>
        <div>
          <h2>Where people fall out</h2>
          <p className="small muted">
            Every positive result should end in treatment. On the lab pathway, about{" "}
            {per100(lab.untreatedPct)} in 100 never get there; with an analyser on site,
            about {per100(poct.untreatedPct)}. The people who go untreated are mostly people
            the service lost touch with: follow-up was completed for{" "}
            {n(cascade.followUp.untreated[0])} of {n(cascade.followUp.untreated[1])} of them.
          </p>
        </div>
        <div className="grid2">
          {[lab, poct].map((s) => (
            <div key={s.path} className="stack" style={{ gap: 10 }}>
              <h3>{s.path}</h3>
              <BarList fmt={{ thousands: true }} max={s.positive} data={[
                { label: "Positive results", value: s.positive, color: "var(--mark-muted)" },
                { label: "Treated", value: s.treated,
                  sub: `${(100 - s.untreatedPct).toFixed(1)}%`, color: "var(--series-1)" },
                { label: "Never treated", value: s.positive - s.treated,
                  sub: `${s.untreatedPct}%`, color: "var(--critical)" },
              ]} />
            </div>
          ))}
        </div>
        <div className="stack" style={{ gap: 10 }}>
          <div className="row" style={{ gap: 10 }}>
            <h3>Is it the analyser, or just time passing?</h3>
            <Verdict v="signal" />
          </div>
          <BarList fmt={{ decimals: 1, suffix: "%" }} max={16} data={[
            { label: g.before.label, value: g.before.pct, sub: `${n(g.before.untreated)} of ${n(g.before.n)}`,
              color: "var(--mark-muted)" },
            { label: g.after.label, value: g.after.pct, sub: `${n(g.after.untreated)} of ${n(g.after.n)}`,
              color: "var(--series-1)" },
            { label: g.never.label, value: g.never.pct, sub: `${n(g.never.untreated)} of ${n(g.never.n)}`,
              color: "var(--mark-muted)" },
          ]} />
          <p className="small muted">
            Positives never treated. Communities drop when their analyser arrives; the
            five communities that never had one stay where they were over the same years.
          </p>
        </div>
      </Card>

      <Card className="card stack" style={{ gap: 16 }}>
        <div>
          <h2>What goes with rheumatic fever afterwards</h2>
          <p className="small muted">
            Rheumatic fever is only visible here for people already on the register, so
            this is about the {n(cascade.arf.registerPositives)} positive results from people
            who have had rheumatic fever or heart disease before: the people for whom a
            missed treatment matters most.
          </p>
        </div>
        {[
          { title: "Being treated at all", c: treat },
          { title: "Being treated fast", c: speed },
          { title: "Having the analyser on site", c: analyser },
        ].map(({ title, c }) => (
          <div key={title} className="stack" style={{ gap: 8 }}>
            <div className="row" style={{ gap: 10 }}>
              <strong>{title}</strong>
              <Verdict v={c.verdict} />
              <span className="small muted">p = {p(c.p)}</span>
            </div>
            <BarList fmt={{ decimals: 1, suffix: "%" }} max={45} data={[
              { label: c.a.label, value: c.a.pct, sub: `${c.a.k} of ${c.a.n}`,
                color: c.verdict === "signal" ? "var(--critical)" : "var(--neutral)" },
              { label: c.b.label, value: c.b.pct, sub: `${c.b.k} of ${c.b.n}`,
                color: "var(--mark-muted)" },
            ]} />
          </div>
        ))}
        <Alert className="callout warn">
          <strong>Small numbers, said out loud.</strong>
          <p className="small">
            The untreated group is {treat.a.n} people with {treat.a.k} episodes, and this was
            one of a handful of comparisons we looked at. Treat it as a strong lead to
            confirm with more data, not a proof. What it does say clearly: speed after
            treatment starts makes no difference here, and the analyser does not cut
            rheumatic fever directly. Its value runs through the people it stops us losing.
          </p>
        </Alert>
      </Card>



      <Card className="card stack" style={{ gap: 14 }}>
        <div>
          <h2>Conditions at home</h2>
          <p className="small muted">
            Crowded housing, safe water and working showers drive Strep A in real life. This
            data has no measure of any of them. What it does hold are modelled programmes,
            so we tested those against comparable regions.
          </p>
        </div>
        <Forest
          data={cascade.programmes.map((pg) => ({
            label: pg.name, where: pg.where,
            value: pg.rr, lo: pg.lo, hi: pg.hi, p: pg.p, pAdj: pg.pAdj,
          }))}
          refValue={1}
          refLabel="no change"
        />
        <p className="small muted">
          Left of the line is less rheumatic fever. A <strong>hollow</strong> dot means
          the interval spans the line, so that programme has not been shown to do
          anything either way. Three of the four are hollow. The fourth &mdash;
          screening after it stopped &mdash; clears the line on its own (p=0.036) but
          not once you account for having made four comparisons (p=0.144), so it is
          not a finding either.
        </p>
        <p className="small">
          The housing upgrade points the right way, about a fifth fewer cases, but it
          can&rsquo;t be told apart from chance. Four comparisons were made, and none survives
          correcting for that. Infection also doesn&rsquo;t recur in the same people:
          the next visit is positive {cascade.recurrence.afterPos}% of the time after a
          positive and {cascade.recurrence.afterNeg}% after a negative. So whatever drives it at
          home is not in this data. That&rsquo;s a gap for real, community-governed data to
          close, not a model to fit.
        </p>
      </Card>



      <Card className="card stack" style={{ gap: 14 }}>
        <div>
          <h2>The nurse&rsquo;s list</h2>
          <p className="small muted">
            Every positive result with no treatment recorded: {n(cascade.openLoops.length)}{" "}
            across the program. One clinic at a time, oldest first.
          </p>
        </div>
        <OpenLoops loops={cascade.openLoops} expected={cascade.forecast.expected} />
      </Card>

      <Card className="card stack" style={{ gap: 12 }}>
        <h2>Where we would take it: close the loop live, on the analyser&rsquo;s own feed</h2>
        <ol className="small" style={{ margin: 0, paddingLeft: 18, display: "flex", flexDirection: "column", gap: 6 }}>
          <li>
            <strong>The result already exists the moment the swab is run.</strong> The
            analyser sends it as an HL7 message. We parse that feed today
            (<code>analysis/09</code>), including the 39 messages it sends twice.
          </li>
          <li>
            <strong>Start the loop then.</strong> A positive with no treatment recorded
            after a set number of days lands on the clinic nurse&rsquo;s list. No new data
            entry for anyone.
          </li>
          <li>
            <strong>A person says yes.</strong> The nurse decides what happens next. The
            Aboriginal Community Controlled Health Organisation decides what leaves the
            community, and in what form.
          </li>
          <li>
            <strong>Measure the loop, not the community.</strong> The share of positives
            treated, compared only with that clinic&rsquo;s own past, is the number a
            health service can change.
          </li>
        </ol>
        <p className="small">
          <strong>And the conditions at home.</strong> With real household data, governed by the
          community, a second positive in the same household becomes the trigger to bring
          in environmental health: working showers and taps, laundry, less crowding. That
          answers a repeat infection with a fix, not a prediction.
        </p>
        <p className="small muted">
          The conditions-at-home step came from our session with a domain specialist on the
          day. Still open, and for the community rather than for us: for people already on
          the register, where the stakes are highest, should an untreated positive also go
          to the register coordinator who already manages their care? And who in a
          community should decide when environmental health is brought in?
        </p>
      </Card>
    </div>
  );
}
