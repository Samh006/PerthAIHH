import { BarList } from "@/components/Charts";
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

      <section className="card stack" style={{ gap: 16 }}>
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
                { label: "Positive results", value: s.positive, color: "var(--neutral)" },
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
              color: "var(--neutral)" },
            { label: g.after.label, value: g.after.pct, sub: `${n(g.after.untreated)} of ${n(g.after.n)}`,
              color: "var(--series-1)" },
            { label: g.never.label, value: g.never.pct, sub: `${n(g.never.untreated)} of ${n(g.never.n)}`,
              color: "var(--neutral)" },
          ]} />
          <p className="small muted">
            Positives never treated. Communities drop when their analyser arrives; the
            five communities that never had one stay where they were over the same years.
          </p>
        </div>
      </section>

      <section className="card stack" style={{ gap: 16 }}>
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
                color: "var(--neutral)" },
            ]} />
          </div>
        ))}
        <div className="callout warn">
          <strong>Small numbers, said out loud.</strong>
          <p className="small">
            The untreated group is {treat.a.n} people with {treat.a.k} episodes, and this was
            one of a handful of comparisons we looked at. Treat it as a strong lead to
            confirm with more data, not a proof. What it does say clearly: speed after
            treatment starts makes no difference here, and the analyser does not cut
            rheumatic fever directly. Its value runs through the people it stops us losing.
          </p>
        </div>
      </section>

      <section className="card stack" style={{ gap: 16, borderLeft: "3px solid var(--critical)" }}>
        <div>
          <h2>Tempting, and false</h2>
          <p className="small muted">
            Two things an AI assistant will happily tell you about this data. We tested both.
          </p>
        </div>
        <div className="grid2">
          <div className="stack" style={{ gap: 10 }}>
            <div className="row" style={{ gap: 10 }}>
              <strong>&ldquo;Strep A positives predict rheumatic fever&rdquo;</strong>
              <Verdict v="trap" />
            </div>
            <div className="tablewrap">
              <table>
                <thead>
                  <tr><th>Rheumatic fever measured</th><th className="num">Raw link</th>
                      <th className="num">Once testing volume is removed</th></tr>
                </thead>
                <tbody>
                  {cascade.predictsArf.map((l) => (
                    <tr key={l.lag}>
                      <td>{l.lag === 0 ? "same month" : `${Math.abs(l.lag)} month${Math.abs(l.lag) > 1 ? "s" : ""} ${l.lag < 0 ? "before" : "after"}`}</td>
                      <td className="num">{r2(l.raw)}</td>
                      <td className="num"><strong>{r2(l.beyondVolume)}</strong></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="small">
              Positives track rheumatic fever because both track how much testing
              happens, and the raw link runs backwards in time as strongly as forwards.
              Remove test volume and it is zero, except one blip three months out: one
              look in six, outside the 2 to 6 weeks in which Strep A triggers rheumatic
              fever. Not an early warning.
            </p>
          </div>
          <div className="stack" style={{ gap: 10 }}>
            <div className="row" style={{ gap: 10 }}>
              <strong>&ldquo;Build an outbreak alarm&rdquo;</strong>
              <Verdict v="noise" />
            </div>
            <p style={{ fontSize: 34, fontWeight: 650, margin: 0, fontVariantNumeric: "tabular-nums" }}>
              {cascade.dispersion.toFixed(2)}
            </p>
            <p className="small">
              How much positivity varies across {n(cascade.dispersionCells)} community-months,
              as a multiple of what pure chance produces. <strong>1.00 is chance.</strong>{" "}
              There are no outbreaks in this data for an alarm to find, so every alert it
              raised would be a false one, and false alarms are how remote clinics learn
              to ignore a tool.
            </p>
          </div>
        </div>
      </section>

      <section className="card stack" style={{ gap: 14 }}>
        <div>
          <h2>The nurse&rsquo;s list</h2>
          <p className="small muted">
            Every positive result with no treatment recorded: {n(cascade.openLoops.length)}{" "}
            across the program. One clinic at a time, oldest first.
          </p>
        </div>
        <OpenLoops loops={cascade.openLoops} />
      </section>

      <section className="card stack" style={{ gap: 12 }}>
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
        <p className="small muted">
          Open question we are taking to the domain specialist: for people already on the
          register, where the stakes are highest, should an untreated positive also go to
          the register coordinator who already manages their care?
        </p>
      </section>
    </div>
  );
}
