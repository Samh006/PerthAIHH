import { Alert } from "@/components/ui/alert";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Card } from "@/components/ui/card";
import { Scatter } from "@/components/Charts";
import { Tile } from "@/components/Kpi";
import Forecast from "@/components/Forecast";
import Projection from "@/components/Projection";
import { Verdict } from "@/components/Verdict";
import { cascade, communities } from "@/lib/data";
import { n } from "@/lib/format";

export const metadata = { title: "What we can plan for \u00b7 Strep A Atlas" };

const r2 = (v: number) => `${v > 0 ? "+" : v < 0 ? "\u2212" : ""}${Math.abs(v).toFixed(2)}`;

export default function ForecastPage() {
  return (
    <div className="stack" style={{ paddingTop: 26 }}>
      <section className="stack" style={{ gap: 12 }}>
        <div className="eyebrow">What we can plan for</div>
        <h1>Forecasting</h1>
        <p style={{ fontSize: 17.5 }}>
          Two different questions get called prediction. <strong>How much work
          arrives</strong> is forecastable here, and worth planning around.{" "}
          <strong>Who gets sick, and where</strong> is not &mdash; not in this data,
          and not in a way any model would fix.
        </p>
        <p className="small muted">
          Every figure on this page is reproduced by{" "}
          <code>analysis/11_mentor_questions.py</code>, and the projection by{" "}
          <code>web/scripts/build_data.py</code>. Forecasts are backtested against
          months the method had not seen, never scored on the months they were fitted to.
        </p>
      </section>

      <Card className="card stack" style={{ gap: 14 }}>
        <div>
          <h2>Workload forecasts, backtested</h2>
          <p className="small muted">
            We tested every clinic&rsquo;s 2025 months against forecasts made only from its own
            earlier months.
          </p>
        </div>
        <section className="tiles">
          <Tile value={`${Math.round(cascade.season.r2 * 100)}%`}
                label="Of the month-to-month change in testing explained by the calendar alone"
                accent="var(--series-1)" />
          <Tile value={`${cascade.forecast.meanTests}`} unit="tests"
                label="What a typical clinic does in a month, for scale" />
          <Tile value={`${cascade.forecast.n}`}
                label="Clinic-months the forecasts were tested against" />
        </section>

        <Forecast f={cascade.forecast} />

        <div className="stack" style={{ gap: 8 }}>
          <h3>The next six months of workload</h3>
          <p className="small muted">
            Because the season explains most of the movement, the months after the
            record ends can be projected. This is tests to run and cartridges to
            stock &mdash; not cases to expect.
          </p>
        </div>
        <Projection
          history={cascade.projection.history}
          months={cascade.projection.months}
          band={cascade.projection.band}
          backtestMeanErr={cascade.projection.backtestMeanErr}
          backtestN={cascade.projection.backtestN}
        />
        <div className="grid2">
          <Alert className="callout good">
            <div className="row" style={{ gap: 10 }}><strong>Workload: yes</strong><Verdict v="signal" /></div>
            <p className="small">
              The wet season brings about 1.4 times the tests, nearly the same every year.
              So a clinic can plan analyser cartridges and staff for the coming season.
              Each clinic&rsquo;s forecast is in the nurse&rsquo;s list below. A clinic that ran
              out of cartridges would be back on the lab pathway, where nearly twice as many
              positives go untreated.
            </p>
          </Alert>
          <Alert className="callout">
            <div className="row" style={{ gap: 10 }}><strong>Infection, outbreaks, rain: no</strong><Verdict v="noise" /></div>
            <p className="small">
              Rain changes how many people come in, not how many have Strep A. Positivity
              is flat across the seasons. The calendar already explains{" "}
              {Math.round(cascade.season.r2 * 100)}% of testing volume, which leaves almost
              nothing for rainfall data to add. The communities here are invented, so
              joining real weather would test the data generator, not the world.
            </p>
          </Alert>
        </div>
      </Card>

      <Card className="card stack" style={{ gap: 14 }}>
        <div>
          <h2>Why we will not draw a hotspot map</h2>
          <p className="small muted">
            Positivity across the {cascade.hotspots.communities} communities with a
            population figure ranges from {cascade.hotspots.min}% to{" "}
            {cascade.hotspots.max}%. That looks like hotspots. Plot it against how much
            testing each community does and the pattern resolves: where more positives
            are found, more tests were done. Hover any dot.
          </p>
        </div>
        <Scatter
          points={communities
            .filter((c) => c.population && c.tests)
            .map((c) => ({
              x: (c.tests / c.population!) * 1000,
              y: (c.positives / c.population!) * 1000,
              label: c.name,
              sub: `${c.remoteness} \u00b7 ${c.positivity?.toFixed(1)}% of tests positive`,
            }))}
          xLabel="tests per 1,000 people"
          yLabel="positives per 1,000 people"
          xFmt={{ decimals: 0 }}
          yFmt={{ decimals: 0 }}
        />
        <p className="small">
          The two move together (r &asymp; 0.6). A map coloured by positives would
          be a map of testing effort, not of disease &mdash; and the spread between
          communities is{" "}
          <strong>{cascade.hotspots.dispersion.toFixed(2)}&times; chance</strong>, which is
          to say no more varied than chance alone produces. Ranking communities is barred
          by the ground rules in any case.
        </p>
      </Card>

      <Card className="card stack" style={{ gap: 16, borderLeft: "3px solid var(--critical)" }}>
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
              <Table>
                <TableHeader>
                  <TableRow><TableHead>Rheumatic fever measured</TableHead><TableHead className="num">Raw link</TableHead>
                      <TableHead className="num">Once testing volume is removed</TableHead></TableRow>
                </TableHeader>
                <TableBody>
                  {cascade.predictsArf.map((l) => (
                    <TableRow key={l.lag}>
                      <TableCell>{l.lag === 0 ? "same month" : `${Math.abs(l.lag)} month${Math.abs(l.lag) > 1 ? "s" : ""} ${l.lag < 0 ? "before" : "after"}`}</TableCell>
                      <TableCell className="num">{r2(l.raw)}</TableCell>
                      <TableCell className="num"><strong>{r2(l.beyondVolume)}</strong></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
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
          <div className="stack" style={{ gap: 10 }}>
            <div className="row" style={{ gap: 10 }}>
              <strong>&ldquo;Find the hotspots&rdquo;</strong>
              <Verdict v="noise" />
            </div>
            <p style={{ fontSize: 34, fontWeight: 650, margin: 0, fontVariantNumeric: "tabular-nums" }}>
              {cascade.hotspots.dispersion.toFixed(2)}
            </p>
            <p className="small">
              Positivity across the {cascade.hotspots.communities} communities ranges from{" "}
              {cascade.hotspots.min}% to {cascade.hotspots.max}%, which looks like hotspots, but
              that spread is <strong>{cascade.hotspots.dispersion.toFixed(2)}× chance</strong>.
              Remote and very remote communities are the same ({cascade.hotspots.remote}% and{" "}
              {cascade.hotspots.veryRemote}%), and where there are more positives there is simply
              more testing. A hotspot map would colour noise, and ranking communities is barred
              by the ground rules anyway.
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
}
