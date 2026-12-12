export function Tile({
  value, unit, label, accent,
}: { value: string; unit?: string; label: string; accent?: string }) {
  return (
    <div className="tile">
      <div className="v" style={accent ? { color: accent } : undefined}>
        {value}
        {unit ? <span className="u"> {unit}</span> : null}
      </div>
      <div className="k">{label}</div>
    </div>
  );
}
