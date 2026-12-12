import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import AtlasMap from "@/components/AtlasMap";
import { Tile } from "@/components/Kpi";
import { communities, regions, summary } from "@/lib/data";
import { n } from "@/lib/format";

export default function MapPage() {
  const withPoct = communities.filter((c) => c.poctStart).length;
  const quiet = communities.filter((c) => c.quietMonths > 0).length;
  const untreated = communities.reduce((a, c) => a + c.untreatedPositives, 0);

  return (
    <div className="stack" style={{ paddingTop: 26 }}>
      <section className="stack" style={{ gap: 14 }}>
        <div className="eyebrow">Where Strep A is being found</div>
        <h1>Strep A Atlas</h1>
        <p style={{ fontSize: 17.5 }}>
          Strep A causes sore throats and skin sores. Left untreated, repeated
          infections can lead to acute rheumatic fever and then to rheumatic heart
          disease — a lifelong heart condition that falls hardest on Aboriginal and
          Torres Strait Islander people in remote communities.
        </p>
        <p>
          This map shows <strong>{n(summary.tests)} Strep A tests</strong> across{" "}
          <strong>{summary.communities} communities</strong> between{" "}
          {String(summary.date_from).slice(0, 7)} and {String(summary.date_to).slice(0, 7)}.
          A new kind of test gives a result in minutes rather than days, and{" "}
          {withPoct} of these communities received one during the period. The
          clearest thing in the data is what that changed.
        </p>
      </section>

      <section className="tiles">
        <Tile value={`${summary.poct_turnaround_h}`} unit="h"
              label="Result wait with an analyser on site" accent="var(--series-1)" />
        <Tile value={`${summary.lab_turnaround_h}`} unit="h"
              label="Result wait when the swab goes to a lab" />
        <Tile value={`${summary.poct_same_day}%`}
              label="Treated the same day with on-site testing" accent="var(--series-1)" />
        <Tile value={`${summary.lab_same_day}%`}
              label="Treated the same day on the lab pathway" />
        <Tile value={`${summary.positivity}%`}
              label="Of all tests found Strep A" />
      </section>

      <Card className="card stack" style={{ gap: 16 }}>
        <div className="row spread">
          <h2>The map</h2>
          <span className="small muted">
            {communities.filter((c) => c.lat != null).length} communities · {regions.length} regions
          </span>
        </div>
        <AtlasMap communities={communities} />
      </Card>

      <section className="grid2">
        <Card  className="card stack" style={{ gap: 10 }}>
          <h3>How to read it</h3>
          <p className="small">
            Darker and larger means more. Because testing effort varies, a dark
            circle on <em>positive results</em> can mean a community with a lot of
            Strep A, or simply a community doing a lot of testing. Switch to{" "}
            <em>positivity</em> to see the share of tests that were positive, and
            to <em>tests per 1,000 people</em> to see reach.
          </p>
          <p className="small">
            Reading all three together is the honest way to use this map. No single
            layer tells you where the disease burden is.
          </p>
        </Card>
        <Card  className="card stack" style={{ gap: 10 }}>
          <h3>What it cannot tell you</h3>
          <ul className="small" style={{ margin: 0, paddingLeft: 18, display: "flex", flexDirection: "column", gap: 6 }}>
            <li>
              <strong>Positivity is among people who were tested</strong>, all of
              whom already came to a clinic. It is not a population infection rate.
            </li>
            <li>
              <strong>It does not rank communities.</strong> Every layer is a
              service measure — testing reach, result speed, treatment timing —
              things a health service can change.
            </li>
            <li>
              <strong>Low testing is ambiguous.</strong> It can mean little illness
              or little reach, and this data cannot separate the two.
            </li>
          </ul>
        </Card>
      </section>

      <Card className="card stack" style={{ gap: 12 }}>
        <h2>Two things worth a phone call</h2>
        <div className="grid2">
          <Alert className="callout">
            <h3>{n(untreated)} positive results with no treatment recorded</h3>
            <p className="small">
              Spread across {communities.filter((c) => c.untreatedPositives > 0).length}{" "}
              communities. Only {n(summary.untreated_referred)} were referred for
              follow-up. Switch the map to <em>positive, not treated</em> to see where
              they are. This is a follow-up list for a clinic nurse to work through,
              not a prediction about anybody.
            </p>
          </Alert>
          <Alert className="callout warn">
            <h3>{quiet} communities have quiet months in their testing</h3>
            <p className="small">
              Months where a community recorded 40% or less of its usual volume{" "}
              <strong>for that season</strong>. Testing is seasonal — wet months
              average about 1.4&times; dry ones — so an all-year average flags dry
              months simply for being dry. Each community is compared only against
              its own same-season months, never against other communities.
            </p>
            <p className="small muted">
              A quiet month means worth asking why: staff leave, a broken analyser,
              a wet-season road. It does not mean anything is wrong.
            </p>
          </Alert>
        </div>
      </Card>
    </div>
  );
}
