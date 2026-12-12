import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Card } from "@/components/ui/card";
import { BarList, Dumbbell } from "@/components/Charts";
import { Verdict } from "@/components/Verdict";
import { symptoms } from "@/lib/data";
import { n, pval } from "@/lib/format";

export const metadata = { title: "What it looks like · Strep A Atlas" };

/** Signed percentage points with a real minus sign, e.g. +1.0pp / \u221212.6pp. */
function pp(v: number | null | undefined): string {
  if (v == null) return "\u2014";
  return `${v > 0 ? "+" : v < 0 ? "\u2212" : ""}${Math.abs(v).toFixed(1)}pp`;
}

export default function PresentationPage() {
  const s = symptoms.symptoms;
  const sores = s.find((x) => x.name === "Skin sores present")!;
  const throat = s.find((x) => x.name === "Sore throat")!;
  const dx = symptoms.byDiagnosis;

  return (
    <div className="stack" style={{ paddingTop: 26 }}>
      <section className="stack" style={{ gap: 12 }}>
        <div className="eyebrow">What people came in with</div>
        <h1>What Strep A looks like at the clinic door</h1>
        <p style={{ fontSize: 17 }}>
          Everyone counted here already walked into a clinic and was tested. So
          these are <strong>presentation patterns</strong> — what the people who
          turned out positive had been complaining of — and not a way to work out
          whether any individual has Strep A.
        </p>
      </section>

      <Card className="card stack" style={{ gap: 14, borderLeft: "3px solid var(--critical)" }}>
        <div className="row" style={{ gap: 10 }}>
          <h2>Read this before the charts</h2>
          <Verdict v="confounded" />
        </div>
        <p>
          Two things get tested at these visits, and they are very different. A{" "}
          <strong>skin sore</strong> visit tests positive{" "}
          {dx.find((d) => d.name === "GAS impetigo")?.positivity}% of the time. A{" "}
          <strong>throat</strong> visit tests positive{" "}
          {dx.find((d) => d.name === "GAS Pharyngitis")?.positivity}% of the time.
        </p>
        <p>
          Sore throat is recorded at {symptoms.soreThroatBySyndrome.find((x) => x.diagnosis === "GAS Pharyngitis")?.withSoreThroat}% of
          throat visits and only{" "}
          {symptoms.soreThroatBySyndrome.find((x) => x.diagnosis === "GAS impetigo")?.withSoreThroat}% of
          skin visits. So <em>sore throat</em> is mostly a label for which kind of
          visit it was — and because throat visits are the less positive kind, the
          raw numbers make sore throat look <strong>protective</strong>.
        </p>
        <p>
          It is not. Once you compare like with like, the effect disappears:{" "}
          <strong>
            {pp(throat.diff)} raw becomes {pp(throat.adjDiff)}
          </strong>{" "}
          within syndrome. Anyone shipping the raw number would be telling clinicians that
          a sore throat makes Strep A less likely, which is the opposite of useful.
        </p>
      </Card>

      <Card className="card stack" style={{ gap: 16 }}>
        <div>
          <h2>Every presenting feature, raw and adjusted</h2>
          <p className="small muted">
            Difference in positivity between people with and without each feature.
            The orange dot is the raw difference; the blue dot is the same
            comparison made separately within throat visits and skin visits, then
            recombined. The gap between the dots is the confounding.
          </p>
        </div>
        <Dumbbell
          data={s.map((x) => ({
            label: x.name, raw: x.diff ?? 0, adj: x.adjDiff ?? 0, verdict: x.verdict,
          }))}
          fmt={{ decimals: 1, suffix: "pp", sign: true }}
        />
        <div className="tablewrap">
          <Table>
            <caption className="small muted" style={{ captionSide: "top", padding: "8px 12px", textAlign: "left" }}>
              The same numbers, with sample sizes and significance.
            </caption>
            <TableHeader>
              <TableRow>
                <TableHead>Presenting feature</TableHead>
                <TableHead className="num">Visits</TableHead>
                <TableHead className="num">Positive with</TableHead>
                <TableHead className="num">Positive without</TableHead>
                <TableHead className="num">Raw</TableHead>
                <TableHead className="num">Adjusted</TableHead>
                <TableHead className="num">q</TableHead>
                <TableHead>Verdict</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {s.map((x) => (
                <TableRow key={x.name}>
                  <TableCell>{x.name}</TableCell>
                  <TableCell className="num">{n(x.withN)}</TableCell>
                  <TableCell className="num">{x.withPositivity}%</TableCell>
                  <TableCell className="num">{x.withoutPositivity}%</TableCell>
                  <TableCell className="num">{pp(x.diff)}</TableCell>
                  <TableCell className="num"><strong>{pp(x.adjDiff)}</strong></TableCell>
                  <TableCell className="num">{pval(x.q)}</TableCell>
                  <TableCell><Verdict v={x.verdict} /></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
        <p className="small muted">
          q is a false-discovery-adjusted p-value: seven features were tested, and
          the adjustment accounts for that.
        </p>
      </Card>

      <section className="grid2">
        <Card  className="card stack" style={{ gap: 12 }}>
          <h3>What the visit type tells you</h3>
          <p className="small muted">
            This is the one presentation fact that holds up, and it is the strongest
            thing on the page.
          </p>
          <BarList
            data={dx.map((d) => ({
              label: d.name, value: d.positivity ?? 0, sub: `${n(d.n)} visits`,
              color: "var(--series-1)",
            }))}
            fmt={{ decimals: 1, suffix: "%" }}
            max={60}
          />
          <p className="small">
            Skin sore visits are far more likely to find Strep A than throat visits.
            Where someone is looking matters more than any symptom they report.
          </p>
        </Card>

        <Card  className="card stack" style={{ gap: 12 }}>
          <h3>Number of skin sores</h3>
          <p className="small muted">
            More sores does not mean more likely positive. The line is flat.
          </p>
          <BarList
            data={symptoms.lesions.map((l) => ({
              label: `${l.band} ${l.band === "1" ? "sore" : "sores"}`,
              value: l.positivity ?? 0, sub: `${n(l.n)} visits`,
              color: "var(--mark-muted)",
            }))}
            fmt={{ decimals: 1, suffix: "%" }}
            max={60}
          />
          <div className="row" style={{ gap: 8 }}>
            <Verdict v="noise" />
            <span className="small muted">
              46% to 49% across every band — no gradient to use.
            </span>
          </div>
        </Card>
      </section>

      <Card className="card stack" style={{ gap: 12 }}>
        <h3>How people reached a test</h3>
        <p className="small muted">
          Positivity barely moves by route, which is reassuring: outreach and
          screening are finding much the same share of infection as people walking
          into the clinic.
        </p>
        <BarList
          data={symptoms.byRecruitment.map((r) => ({
            label: r.name, value: r.positivity ?? 0, sub: `${n(r.n)} visits`,
            color: "var(--series-3)",
          }))}
          fmt={{ decimals: 1, suffix: "%" }}
          max={60}
        />
      </Card>

      <Card className="card stack" style={{ gap: 10, borderLeft: "3px solid var(--warning)" }}>
        <h3>This page is not a diagnostic aid</h3>
        <p className="small">
          Nothing here decides whether a person has Strep A, and none of it should
          be used to decide who gets tested or treated. Deciding that is a
          clinician&rsquo;s job, with a swab. The purpose of the page is narrower
          and more honest: to show which presenting features carry information in
          this dataset — and that, once you compare like with like,{" "}
          <strong>almost none of them do</strong>.
        </p>
      </Card>
    </div>
  );
}
