import { VERDICT, type VerdictName } from "@/lib/palette";

/** Colour + icon + label together. Hue never carries the meaning alone. */
export function Verdict({ v, title }: { v: string | null; title?: boolean }) {
  if (!v) return <span className="muted small">not tested</span>;
  const key = (v in VERDICT ? v : "noise") as VerdictName;
  const { icon, label, help } = VERDICT[key];
  return (
    <span className={`pill pill-${key}`} title={title === false ? undefined : help}>
      <span className="ic" aria-hidden="true">{icon}</span>
      {label}
    </span>
  );
}

export function VerdictKey() {
  return (
    <div className="row small" style={{ gap: 8 }}>
      {(Object.keys(VERDICT) as VerdictName[]).map((k) => (
        <span key={k} className="row" style={{ gap: 6 }}>
          <Verdict v={k} />
          <span className="muted">{VERDICT[k].help}</span>
        </span>
      ))}
    </div>
  );
}
