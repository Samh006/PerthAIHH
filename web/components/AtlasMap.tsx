"use client";

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { useEffect, useMemo, useRef, useState } from "react";
import "leaflet/dist/leaflet.css";
import { MAP_METRICS, type Community, type MapMetric } from "@/lib/data";
import { SEQ, breakIndex, quantileBreaks } from "@/lib/palette";
import { n } from "@/lib/format";

type Mode = "circles" | "heat";

// Australia. The dataset is Australian only, so the map never leaves it.
const AUS_CENTER: [number, number] = [-23.5, 133.5];
const AUS_BOUNDS: [[number, number], [number, number]] = [[-44.5, 111], [-9.5, 154.5]];

export default function AtlasMap({ communities }: { communities: Community[] }) {
  const holder = useRef<HTMLDivElement | null>(null);
  const map = useRef<any>(null);
  const layer = useRef<any>(null);
  const heat = useRef<any>(null);
  const L = useRef<any>(null);

  const [metricId, setMetricId] = useState<string>("positives");
  const [mode, setMode] = useState<Mode>("circles");
  const [showTable, setShowTable] = useState(false);
  const [ready, setReady] = useState(false);
  const [hasHeat, setHasHeat] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tileErrors, setTileErrors] = useState(0);
  const [tilesLoaded, setTilesLoaded] = useState(false);

  const metric: MapMetric = useMemo(
    () => MAP_METRICS.find((m) => m.id === metricId) ?? MAP_METRICS[1],
    [metricId]
  );

  const placed = useMemo(
    () => communities.filter((c) => c.lat != null && c.lon != null),
    [communities]
  );

  const values = useMemo(
    () => placed.map((c) => metric.get(c)).filter((v) => Number.isFinite(v)) as number[],
    [placed, metric]
  );
  const breaks = useMemo(() => quantileBreaks(values, SEQ.length), [values]);
  const max = values.length ? Math.max(...values) : 1;
  const min = values.length ? Math.min(...values) : 0;

  // -- create the map once ------------------------------------------------
  useEffect(() => {
    let cancelled = false;
    (async () => {
     try {
      const leaflet = await import("leaflet");
      const Lf = (leaflet as any).default ?? leaflet;

      // leaflet.heat 0.2.0 has no UMD wrapper and no require("leaflet") - it
      // assigns straight onto a bare global `L`. Without this the import
      // throws ReferenceError and takes the whole map down with it.
      (window as any).L = Lf;
      let heatOk = false;
      try {
        await import("leaflet.heat");
        heatOk = typeof (Lf as any).heatLayer === "function";
      } catch {
        heatOk = false; // the base map is what matters; the heat layer is optional
      }

      if (cancelled || !holder.current || map.current) return;
      L.current = Lf;
      setHasHeat(heatOk);

      map.current = L.current.map(holder.current, {
        center: AUS_CENTER,
        zoom: 4,
        minZoom: 3,
        // padded, so panning does not fight the edge of the fitted view
        maxBounds: L.current.latLngBounds(AUS_BOUNDS).pad(0.25),
        maxBoundsViscosity: 0.75,
        scrollWheelZoom: false,
        worldCopyJump: false,
      });
      // Frame Australia rather than trusting a fixed zoom: the container is
      // responsive, so a fixed zoom leaves most of the view as ocean.
      map.current.fitBounds(AUS_BOUNDS, { padding: [10, 10] });

      const tiles = L.current.tileLayer(
        "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
          maxZoom: 17,
          attribution:
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        }
      );
      // A map with no tiles looks identical to a map that never started, so
      // report the difference rather than leaving a grey panel.
      tiles.on("load", () => setTilesLoaded(true));
      tiles.on("tileerror", () => setTileErrors((k) => k + 1));
      tiles.addTo(map.current);

      // click to enable wheel zoom, so the page still scrolls past the map
      map.current.on("click", () => map.current.scrollWheelZoom.enable());
      map.current.on("mouseout", () => map.current.scrollWheelZoom.disable());

      layer.current = L.current.layerGroup().addTo(map.current);
      // The container gets its height from CSS, so measure after layout.
      requestAnimationFrame(() => map.current?.invalidateSize(false));
      setReady(true);
     } catch (e: unknown) {
      if (cancelled) return;
      const err = e as { name?: string; message?: string };
      setError(`${err?.name ?? "Error"}: ${err?.message ?? String(e)}`);
     }
    })();
    return () => {
      cancelled = true;
      if (map.current) {
        map.current.remove();
        map.current = null;
      }
    };
  }, []);

  // -- redraw when metric or mode changes --------------------------------
  useEffect(() => {
    if (!ready || !L.current || !map.current) return;
    const Lf = L.current;
    layer.current.clearLayers();
    if (heat.current) {
      map.current.removeLayer(heat.current);
      heat.current = null;
    }

    if (mode === "heat" && typeof (Lf as any).heatLayer === "function") {
      const pts = placed
        .map((c) => {
          const v = metric.get(c);
          if (!Number.isFinite(v) || v <= 0) return null;
          return [c.lat, c.lon, Math.max(0.08, (v as number) / max)];
        })
        .filter(Boolean) as [number, number, number][];

      // leaflet.heat sizes its canvas from map.getSize() and then calls
      // getImageData(0, 0, w, h). A map that has not been laid out yet reports
      // 0, and getImageData(0,0,0,0) throws IndexSizeError straight out of
      // .addTo(). So measure first, and never let the plugin crash the page.
      map.current.invalidateSize(false);
      const size = map.current.getSize();
      if (pts.length && size.x > 0 && size.y > 0) {
        try {
          heat.current = (Lf as any).heatLayer(pts, {
            radius: 34,
            blur: 24,
            maxZoom: 9,
            minOpacity: 0.25,
            // sequential blue, light -> dark, so intensity reads as magnitude
            gradient: {
              0.0: SEQ[0], 0.2: SEQ[1], 0.4: SEQ[2],
              0.6: SEQ[3], 0.8: SEQ[5], 1.0: SEQ[6],
            },
          }).addTo(map.current);
        } catch {
          heat.current = null;
          setHasHeat(false); // fall back to circles rather than a broken view
          setMode("circles");
        }
      }
    }

    placed.forEach((c) => {
      const v = metric.get(c);
      const has = Number.isFinite(v);
      const idx = has ? breakIndex(v as number, breaks) : -1;
      const fill = has ? SEQ[Math.min(idx, SEQ.length - 1)] : "#c2c2c2";
      // area, not radius, carries magnitude
      const frac = has && max > min ? ((v as number) - min) / (max - min) : 0;
      const r = mode === "heat" ? 4 : 6 + Math.sqrt(frac) * 16;

      const marker = Lf.circleMarker([c.lat, c.lon], {
        radius: r,
        fillColor: fill,
        fillOpacity: mode === "heat" ? 0.9 : 0.85,
        color: "#ffffff",      // 2px surface ring on overlapping marks
        weight: 2,
        opacity: 0.95,
      });

      marker.bindTooltip(
        `<strong>${c.name}</strong><br>${metric.label}: ${
          has ? metric.fmt(v as number) : "no data"
        }`,
        { direction: "top", offset: [0, -4] }
      );

      marker.bindPopup(
        `<div style="min-width:216px;font:13px/1.5 system-ui,sans-serif">
           <div style="font-weight:650;font-size:14px">${c.name}</div>
           <div style="color:#666">${c.clinic}</div>
           <div style="color:#666;margin-bottom:6px">${c.remoteness} &middot; region ${c.region}</div>
           <table style="width:100%;border-collapse:collapse">
             ${row("Population", n(c.population))}
             ${row("Tests", n(c.tests))}
             ${row("Positive", `${n(c.positives)}${c.positivity != null ? ` (${c.positivity.toFixed(1)}%)` : ""}`)}
             ${row("Result wait", c.medianTurnaround != null ? `${c.medianTurnaround} h` : "—")}
             ${row("Treated same day", c.sameDayPct != null ? `${c.sameDayPct.toFixed(0)}%` : "—")}
             ${row("Analyser since", c.poctStart ?? "not yet")}
             ${row("Positive, not treated", n(c.untreatedPositives))}
           </table>
         </div>`
      );

      marker.addTo(layer.current);
    });
  }, [ready, metric, mode, placed, breaks, max, min]);

  // Alphabetical, never by value: a table of communities sorted by a measure
  // is a league table, and the ground rules bar ranking communities.
  const sorted = useMemo(
    () => [...placed].sort((a, b) => a.name.localeCompare(b.name)),
    [placed]
  );

  return (
    <div className="stack" style={{ gap: 14 }}>
      <div className="row spread">
        <div className="row" style={{ gap: 10 }}>
          <label className="small muted" htmlFor="metric">Colour by</label>
          <Select value={metricId} onValueChange={setMetricId}>
            <SelectTrigger id="metric" className="w-[300px]">
              <SelectValue placeholder="Choose a measure" />
            </SelectTrigger>
            <SelectContent>
              {MAP_METRICS.map((m) => (
                <SelectItem key={m.id} value={m.id}>{m.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Tabs value={mode} onValueChange={(v) => setMode(v as "circles" | "heat")}>
            <TabsList aria-label="Map style">
              <TabsTrigger value="circles">Communities</TabsTrigger>
              {/* stays disabled, and says why, when the heat plugin is absent */}
              <TabsTrigger value="heat" disabled={!hasHeat}
                           title={hasHeat ? undefined : "The heatmap plugin did not load"}>
                Heatmap
              </TabsTrigger>
            </TabsList>
          </Tabs>
        </div>
        <Button variant="ghost" size="sm" onClick={() => setShowTable((s) => !s)}>
          {showTable ? "Hide the numbers" : "Show the numbers"}
        </Button>
      </div>

      <p className="small muted">{metric.help}</p>

      <div className="mapwrap">
        {/* Leaflet owns this node's children, so React must never render any. */}
        <div className="maparea" ref={holder} role="img"
             aria-label={`Map of Australia showing ${metric.label} by community`} />
        {!ready && (
          <div className="mapfallback">
            {error ? (
              <div className="stack" style={{ gap: 6, maxWidth: "52ch" }}>
                <strong>The map could not start.</strong>
                <code style={{ fontSize: 12, wordBreak: "break-word" }}>{error}</code>
                <span className="small muted">
                  Every number is still in &ldquo;Show the numbers&rdquo; above.
                </span>
              </div>
            ) : (
              <span>Loading the map&hellip;</span>
            )}
          </div>
        )}
      </div>
      {ready && !tilesLoaded && tileErrors > 0 && (
        <p className="small" style={{ color: "var(--warning-ink, var(--text-2))" }}>
          The map started, but {tileErrors} map tiles failed to load, so the
          background is blank. The community markers and all the numbers are
          still correct. This is usually a network block or a browser extension
          stopping requests to tile.openstreetmap.org.
        </p>
      )}

      <div className="row spread" style={{ alignItems: "flex-end" }}>
        <div className="legend" style={{ minWidth: 240 }}>
          <div className="eyebrow">{metric.label}</div>
          <div className="ramp">
            {SEQ.map((c) => <span key={c} style={{ background: c }} />)}
          </div>
          <div className="rampaxis">
            <span>{values.length ? metric.fmt(min) : "—"}</span>
            <span>{values.length ? metric.fmt(max) : "—"}</span>
          </div>
          <div className="small muted">
            {mode === "circles"
              ? "Circle area and shade both carry the value. Grey means no tests recorded."
              : "Warmth is the density of the value across space; dots mark the clinics."}
          </div>
        </div>
        <p className="small muted" style={{ maxWidth: "46ch" }}>
          Click the map to enable wheel zoom. Synthetic data: community names and
          locations are invented, so nothing here maps to a real place.
        </p>
      </div>

      {showTable && (
        <div className="tablewrap" style={{ maxHeight: 420, overflowY: "auto" }}>
          <Table>
            <caption className="small muted" style={{ captionSide: "top", padding: "8px 12px", textAlign: "left" }}>
              Every community, A to Z, showing {metric.label.toLowerCase()}. This
              table is the accessible equivalent of the map. It is deliberately not
              sorted by value, because that would rank communities.
            </caption>
            <TableHeader>
              <TableRow>
                <TableHead>Community</TableHead><TableHead>Region</TableHead><TableHead>Remoteness</TableHead>
                <TableHead className="num">{metric.label}</TableHead>
                <TableHead className="num">Tests</TableHead><TableHead className="num">Positive</TableHead>
                <TableHead>Analyser since</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {sorted.map((c) => {
                const v = metric.get(c);
                return (
                  <TableRow key={c.id}>
                    <TableCell>{c.name}</TableCell>
                    <TableCell>{c.region}</TableCell>
                    <TableCell>{c.remoteness}</TableCell>
                    <TableCell className="num"><strong>{Number.isFinite(v) ? metric.fmt(v as number) : "—"}</strong></TableCell>
                    <TableCell className="num">{n(c.tests)}</TableCell>
                    <TableCell className="num">{n(c.positives)}</TableCell>
                    <TableCell>{c.poctStart ?? <span className="muted">not yet</span>}</TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}

function row(k: string, v: string) {
  return `<tr><td style="color:#666;padding:1px 0">${k}</td>
          <td style="text-align:right;font-variant-numeric:tabular-nums;padding:1px 0">${v}</td></tr>`;
}
