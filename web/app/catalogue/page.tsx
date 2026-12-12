import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Card } from "@/components/ui/card";
import { Verdict, VerdictKey } from "@/components/Verdict";
import { categories } from "@/lib/data";

export const metadata = { title: "Every field · Strep A Atlas" };

const ORDER = ["Where", "Who", "Presentation", "Testing", "Analyser",
                "Treatment", "Outcome", "Programme", "Other"];

const BLURB: Record<string, string> = {
  Where: "Geography and denominators: the regions, communities, clinics and populations everything else hangs off.",
  Who: "Demographics and identifiers. The trial cohort and the register cohort are separate populations.",
  Presentation: "What the person came in with. Almost all of it is confounded by which syndrome was being looked at.",
  Testing: "The test itself: type, timing, protocol, and what came back.",
  Analyser: "The instrument's own record. Rich in detail, and almost entirely noise.",
  Treatment: "What was given and when. The timing fields are where the real effect lives.",
  Outcome: "Follow-up, and the register's long-run clinical history.",
  Programme: "The modelled initiatives and how people were recruited.",
  Other: "Everything that does not fall into the groups above.",
};

export default function CataloguePage() {
  const cols = categories.columns;
  const byTheme = ORDER.map((t) => ({
    theme: t,
    cols: cols.filter((c) => c.theme === t),
  })).filter((g) => g.cols.length);

  const tested = cols.filter((c) => c.verdict).length;

  return (
    <div className="stack" style={{ paddingTop: 26 }}>
      <section className="stack" style={{ gap: 12 }}>
        <div className="eyebrow">The whole dataset, sorted</div>
        <h1>Every field, categorised</h1>
        <p style={{ fontSize: 17 }}>
          All {cols.length} columns across {categories.tables.length} tables, grouped
          by what they are about. {tested} of them we tested directly and carry a
          verdict; the rest are identifiers, dates and descriptive fields that no
          claim rests on.
        </p>
        <p className="small muted">
          Nothing is hidden here, including the fields that turned out to be noise.
          A field being noise is a finding about the field, not a reason to leave it
          out of the catalogue.
        </p>
      </section>

      <Card className="card stack" style={{ gap: 10 }}>
        <h3>What the verdicts mean</h3>
        <VerdictKey />
      </Card>

      {byTheme.map((g) => (
        <Card key={g.theme}  className="card stack" style={{ gap: 12 }}>
          <div className="row spread">
            <h2>{g.theme}</h2>
            <span className="small muted">{g.cols.length} columns</span>
          </div>
          <p className="small muted">{BLURB[g.theme]}</p>
          <div className="tablewrap">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Table</TableHead><TableHead>Column</TableHead><TableHead>What it is</TableHead>
                  <TableHead className="num">Blank</TableHead><TableHead>Verdict</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {g.cols.map((c) => (
                  <TableRow key={`${c.table}.${c.column}`}>
                    <TableCell className="muted small">{c.table}</TableCell>
                    <TableCell><code style={{ fontSize: 12.5 }}>{c.column}</code></TableCell>
                    <TableCell>
                      {c.description}
                      {c.allowed && (
                        <div className="small muted" style={{ marginTop: 2 }}>
                          {c.allowed.length > 90 ? `${c.allowed.slice(0, 90)}…` : c.allowed}
                        </div>
                      )}
                    </TableCell>
                    <TableCell className="num">{c.blankPct ? `${c.blankPct}%` : "—"}</TableCell>
                    <TableCell>{c.verdict ? <Verdict v={c.verdict} /> : <span className="muted small">—</span>}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </Card>
      ))}
    </div>
  );
}
