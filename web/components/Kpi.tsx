import { Card } from "@/components/ui/card";

/** A single headline number. shadcn Card for the shell, .tile for the type scale. */
export function Tile({
  value, unit, label, accent,
}: { value: string; unit?: string; label: string; accent?: string }) {
  return (
    <Card className="tile">
      <div className="v" style={accent ? { color: accent } : undefined}>
        {value}
        {unit ? <span className="u"> {unit}</span> : null}
      </div>
      <div className="k">{label}</div>
    </Card>
  );
}
