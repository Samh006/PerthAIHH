import { BarList } from "@/components/Charts";
import { Verdict, VerdictKey } from "@/components/Verdict";
import { audit, reliability } from "@/lib/data";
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

      <section className="card stack" style={{ gap: 10 }}>
        <h3>What the verdicts mean</h3>
        <VerdictKey />
      </section>

      {GROUPS.map((g) => {
        const items = f.filter((x) => g.verdicts.includes(x.verdict));
        if (!items.length) return null;
        return (
          <section key={g.title} className="card stack" style={{ gap: 12 }}>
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
          </section>
        );
      })}

      <section className="card stack" style={{ gap: 14 }}>
        <div>
          <h2>The clearest example: the analyser league table</h2>
          <p className="small muted">
            The instrument records its serial number, software version, tube lot and
            operator login on every run. {reliability.baseRate}% of runs fail. It is
            tempting to find the culprit — and there isn&rsquo;t one.
          </p>
        </div>
        <div className="tablewrap">
          <table>
            <thead>
              <tr>
                <th>Grouped by</th><th className="num">Groups</th>
                <th className="num">Spread seen</th><th className="num">Expected by chance</th>
                <th className="num">p</th><th>Worst single group</th><th>Verdict</th>
              </tr>
            </thead>
            <tbody>
              {reliability.tests.map((t) => (
                <tr key={t.field}>
                  <td><code style={{ fontSize: 12.5 }}>{t.field}</code></td>
                  <td className="num">{t.groups}</td>
                  <td className="num">{t.dispersion}</td>
                  <td className="num">{t.expected}</td>
                  <td className="num">{t.p}</td>
                  <td className="small">
                    {t.worst}
                    <div className="muted">
                      p {t.worstPraw} alone, {t.worstPadj} corrected
                    </div>
                  </td>
                  <td><Verdict v={t.verdict} /></td>
                </tr>
              ))}
            </tbody>
          </table>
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
      </section>

      <section className="card stack" style={{ gap: 10 }}>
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
      </section>
    </div>
  );
}
