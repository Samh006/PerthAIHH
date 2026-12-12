import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Card } from "@/components/ui/card";
import { BarList } from "@/components/Charts";
import { Verdict, VerdictKey } from "@/components/Verdict";
import { audit, benchmarks, reliability } from "@/lib/data";
import { n, pval } from "@/lib/format";

export const metadata = { title: "Signal and noise · Strep A Atlas" };

const GROUPS: { title: string; verdicts: string[]; blurb: string }[] = [
  { title: "Build on this", verdicts: ["signal"],
    blurb: "Large, survives testing, and the comparison is fair." },
  { title: "Traps and artefacts", verdicts: ["trap", "structural"],
    blurb: "These will actively mislead. Worth reading before modelling anything." },
  { title: "Tested and discarded", verdicts: ["noise", "trivial", "underpowered"],
    blurb: "Each of these is a claim somebody would reasonably make. None survived." },
];


const AGREE: Record<string, { icon: string; label: string; help: string; colour: string }> = {
  opposes:    { icon: "\u2716", label: "Points the other way", colour: "var(--critical)",
                help: "Our result contradicts the published one. Do not build on ours." },
  consistent: { icon: "\u2713", label: "Consistent", colour: "var(--good)",
                help: "Ours sits where the published evidence says it should." },
  supports:   { icon: "\u2714", label: "Backs our refusal", colour: "var(--good)",
                help: "The outside evidence is why we refuse to make a claim here." },
  // not --neutral: that token is a surface fill (#efefef light, #383838 dark)
  // and is unreadable as text in either mode.
  context:    { icon: "\u25cb", label: "Context", colour: "var(--text-2)",
                help: "Not a pass or a fail: it tells you how to read ours." },
};

export default function AuditPage() {
  const f = audit.findings;
  return (
    <div className="stack" style={{ paddingTop: 26 }}>
      <section className="stack" style={{ gap: 12 }}>
        <div className="eyebrow">What we would and would not claim</div>
        <h1>Signal and noise</h1>
        <p style={{ fontSize: 17 }}>
          Every figure on this site was tested before it was shown. Roughly ten
          effects in this dataset are large and hold up; a much wider surface of
          plausible-looking detail is chance. This page is the whole list, including
          the parts that did not survive.
        </p>
        <div className="row small" style={{ gap: 16 }}>
          {Object.entries(audit.counts).map(([k, v]) => (
            <span key={k} className="row" style={{ gap: 6 }}>
              <Verdict v={k} /> <strong>{v}</strong>
            </span>
          ))}
        </div>
      </section>

      <Card className="card stack" style={{ gap: 10 }}>
        <h3>What the verdicts mean</h3>
        <VerdictKey />
      </Card>

      {GROUPS.map((g) => {
        const items = f.filter((x) => g.verdicts.includes(x.verdict));
        if (!items.length) return null;
        return (
          <Card key={g.title}  className="card stack" style={{ gap: 12 }}>
            <div className="row spread">
              <h2>{g.title}</h2>
              <span className="small muted">{items.length} findings</span>
            </div>
            <p className="small muted">{g.blurb}</p>
            <div className="stack" style={{ gap: 14 }}>
              {items.map((x) => (
                <div key={x.claim} className="stack" style={{ gap: 5 }}>
                  <div className="row" style={{ gap: 9 }}>
                    <Verdict v={x.verdict} />
                    <strong style={{ fontSize: 14.5 }}>
                      {x.claim.charAt(0).toUpperCase() + x.claim.slice(1)}
                    </strong>
                    {x.effect && (
                      <span className="small muted" style={{ fontVariantNumeric: "tabular-nums" }}>
                        {x.effect}
                      </span>
                    )}
                    {x.p != null && (
                      <span className="small muted" style={{ fontVariantNumeric: "tabular-nums" }}>
                        p {pval(x.p)}
                      </span>
                    )}
                    {x.n != null && <span className="small muted">n={n(x.n)}</span>}
                  </div>
                  <p className="small muted">{x.note}</p>
                </div>
              ))}
            </div>
          </Card>
        );
      })}


      <Card className="card stack" style={{ gap: 14 }}>
        <div>
          <h2>Measured here, published elsewhere</h2>
          <p className="small muted">
            The data is synthetic, but it was generated to mirror real
            epidemiology &mdash; so the published literature is a fair test of
            whether a result is plausible. Nothing here is <em>joined</em> to
            real data: the communities are invented. These compare the finding,
            not the record. Every figure survived adversarial verification;
            provenance is in{" "}
            <code>docs/EXTERNAL-BENCHMARKS.md</code>.
          </p>
        </div>

        <div className="stack" style={{ gap: 16 }}>
          {benchmarks.comparisons.map((c) => {
            const a = AGREE[c.agreement] ?? AGREE.context;
            return (
              <div key={c.question} className="stack"
                   style={{ gap: 8, borderLeft: `3px solid ${a.colour}`, paddingLeft: 12 }}>
                <div className="row" style={{ gap: 10 }}>
                  <strong style={{ fontSize: 14.5 }}>{c.question}</strong>
                  {/* The colour rides on the icon and the rule; the words stay in
                      a text ink, so the label is readable and meaning never
                      rests on hue alone. */}
                  <span className="small" title={a.help}
                        style={{ fontWeight: 600, color: "var(--text-1)" }}>
                    <span aria-hidden="true" style={{ color: a.colour }}>{a.icon}</span>{" "}
                    {a.label}
                  </span>
                </div>
                <div className="grid2" style={{ gap: 12 }}>
                  <div className="stack" style={{ gap: 2 }}>
                    <span className="eyebrow">{c.oursLabel}</span>
                    <span style={{ fontVariantNumeric: "tabular-nums" }}>{c.ours}</span>
                  </div>
                  <div className="stack" style={{ gap: 2 }}>
                    <span className="eyebrow">Published</span>
                    <span style={{ fontVariantNumeric: "tabular-nums" }}>{c.published}</span>
                    <span className="small muted">{c.what} &middot; {c.source}</span>
                  </div>
                </div>
                <p className="small">{c.reading}</p>
              </div>
            );
          })}
        </div>
      </Card>

      <Card className="card stack" style={{ gap: 12, borderLeft: "3px solid var(--warning)" }}>
        <div>
          <h3>What we deliberately do not compare against</h3>
          <p className="small muted">
            Each of these looks like an obvious benchmark and is not one. A
            figure you cannot source is worse than no figure, so the failures are
            recorded rather than quietly dropped.
          </p>
        </div>
        <div className="tablewrap">
          <Table>
            <TableHeader><TableRow><TableHead>Not used</TableHead><TableHead>Why</TableHead></TableRow></TableHeader>
            <TableBody>
              {benchmarks.notCompared.map((x) => (
                <TableRow key={x.what}>
                  <TableCell style={{ whiteSpace: "nowrap" }}>{x.what}</TableCell>
                  <TableCell>{x.why}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </Card>

      <Card className="card stack" style={{ gap: 14 }}>
        <div>
          <h2>The clearest example: the analyser league table</h2>
          <p className="small muted">
            The instrument records its serial number, software version, tube lot and
            operator login on every run. {reliability.baseRate}% of runs fail. It is
            tempting to find the culprit — and there isn&rsquo;t one.
          </p>
        </div>
        <div className="tablewrap">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Grouped by</TableHead><TableHead className="num">Groups</TableHead>
                <TableHead className="num">Spread seen</TableHead><TableHead className="num">Expected by chance</TableHead>
                <TableHead className="num">p</TableHead><TableHead>Worst single group</TableHead><TableHead>Verdict</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {reliability.tests.map((t) => (
                <TableRow key={t.field}>
                  <TableCell><code style={{ fontSize: 12.5 }}>{t.field}</code></TableCell>
                  <TableCell className="num">{t.groups}</TableCell>
                  <TableCell className="num">{t.dispersion}</TableCell>
                  <TableCell className="num">{t.expected}</TableCell>
                  <TableCell className="num">{t.p}</TableCell>
                  <TableCell className="small">
                    {t.worst}
                    <div className="muted">
                      p {t.worstPraw} alone, {t.worstPadj} corrected
                    </div>
                  </TableCell>
                  <TableCell><Verdict v={t.verdict} /></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
        <p className="small">
          Read the last two columns together. The worst analyser looks convincing on
          its own. Once you account for having checked all{" "}
          {reliability.tests[0]?.groups} of them, it is nothing. The observed spread
          and the spread chance alone produces are the same number.
        </p>
        <BarList
          data={reliability.byInterpretation.map((i) => ({
            label: i.name,
            value: i.n,
            color: "var(--series-1)",
            sub: ["Invalid", "Indeterminate", "Aborted"].includes(i.name)
              ? "no usable result \u2014 needs a repeat swab"
              : "usable result",
          }))}
          fmt={{ thousands: true }}
        />
        <p className="small muted">
          Every analyser run by outcome. {reliability.baseRate}% produce no usable
          result, which is the thing worth chasing — but not by device, clinic or
          month, because none of those groupings explains it.
        </p>
      </Card>

      <Card className="card stack" style={{ gap: 10 }}>
        <h3>How this was produced</h3>
        <p className="small">
          Every verdict comes from <code>signalscan</code>, a small audit framework
          in this repository. Grouped rates are tested by permutation against a
          constant-rate null; differences of differences get a bootstrap interval
          that resamples whole units where the intervention was assigned to units;
          multiple comparisons are corrected. The framework is itself tested against
          planted signal and planted noise, because a scanner that cannot tell them
          apart would launder guesswork as statistics.
        </p>
        <p className="small muted">
          Run it yourself: <code>python -m signalscan data</code>
        </p>
      </Card>
    </div>
  );
}
