import { Badge } from "@/components/ui/badge";
import { VERDICT, type VerdictName } from "@/lib/palette";

/**
 * Colour + icon + label together. Hue never carries the meaning alone.
 *
 * shadcn's Badge supplies the structure, focus ring and sizing; the pill-*
 * class supplies the colour, because those steps were checked for contrast
 * and colour-vision separation in both schemes and shadcn's variants were
 * not. Our stylesheet is unlayered and Tailwind's utilities are layered, so
 * where the two disagree on colour or padding, the validated value wins.
 */
export function Verdict({ v, title }: { v: string | null; title?: boolean }) {
  if (!v) return <span className="muted small">not tested</span>;
  const key = (v in VERDICT ? v : "noise") as VerdictName;
  const { icon, label, help } = VERDICT[key];
  return (
    <Badge variant="outline" className={`pill pill-${key}`}
           title={title === false ? undefined : help}>
      <span className="ic" aria-hidden="true">{icon}</span>
      {label}
    </Badge>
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
