# Strep A Atlas

A map-first read of where Strep A is being found, how fast results come back, and which patterns in the data are real.

```bash
npm install
npm run data      # rebuild the JSON from ../data (needs ../.venv)
npm run dev       # http://localhost:3000
npm run build     # static export to out/
```

**Stop the dev server before running `npm run build`.** Both use `.next`, and a
build replaces the chunks the running dev server is holding open, so every
subsequent request dies with `Cannot find module './NNN.js'`. If that happens:

```bash
rm -rf .next && npm run dev
```

Giving the build its own `distDir` looks like the fix and is not — it redirects
the static export away from `out/`. Just stop dev first.

The build is a **static export** — `out/` is plain HTML, CSS and JS with no server, so it can be served from anywhere including GitHub Pages.

## The eight pages

| Page | What it answers |
|---|---|
| **Map** | Where tests, positives and treatment delays are, on an OpenStreetMap base bounded to Australia |
| **My clinic** | The clinic's follow-up list and service measures |
| **What it looks like** | Which presenting features carry information — and why the raw numbers mislead |
| **Did testing help** | The staggered-rollout comparison, with placebo checks |
| **Close the loop** | Where positive results fall out of care and what needs human follow-up |
| **Forecasting** | What workload can be planned for, and why infection cannot be forecast |
| **Every field** | All 167 columns grouped into nine themes, each with its verdict |
| **Signal & noise** | Every claim tested, including the ones that failed |

## The map

Leaflet with OpenStreetMap tiles, `maxBounds` locked to Australia because the dataset is Australian only. Two styles:

- **Communities** — graduated circles. Magnitude is carried by *area* (square-root scaled) and by shade on the sequential blue ramp, with quantile breaks so one outlier cannot flatten the ramp. Each mark has a 2px surface ring so overlapping clinics stay separable.
- **Heatmap** — `leaflet.heat` density weighted by the chosen metric, using the same blue ramp as its gradient so intensity still reads as magnitude.

Eight metrics, all **service measures** — testing reach, result speed, treatment timing, analyser availability. None of them ranks a community, which the event's house rules bar and the statistics do not support anyway.

Wheel zoom is off until you click the map, so the page still scrolls normally on a laptop.

## Checking it renders

`playwright` is a dev dependency, used to load the built site in headless
Chromium and check what actually appears: map size, tile and marker counts,
console errors, label collisions, horizontal overflow. Two of the bugs in this
app's history were invisible to typechecking and to the build, and only a real
browser caught them.

```bash
npx playwright install chromium   # one-off, ~100 MB
```

Installing the npm package also downloads browsers by default. To skip that:

```bash
PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install
```

## Design

Palette is the validated reference instance from the `dataviz` skill, run through its checker:

```
node scripts/validate_palette.js "#257de0,#f47230,#00b894" --mode light --pairs all
→ ALL CHECKS PASS
```

The map is a choropleth-like form, so it validates on the **all-pairs** list, which caps the categorical set at three hues — hence magnitude lives on the sequential ramp rather than on many colours. Light mode flags a sub-3:1 contrast warning on orange and aqua, so the relief rule applies: every chart ships visible direct labels and a table view.

Verdicts are status colours and always carry **an icon and a word** (`▲ Signal`, `○ Noise`), so meaning never rests on hue. Dark mode is a selected set of steps for the dark surface, not an inverted light palette.

## Data

`npm run data` runs `scripts/build_data.py`, which reads `../data`, runs the `signalscan` audit, and writes aggregates to `public/data/` (about 135 KB total). The browser never loads the 568k-row dose table.

Each JSON carries the verdicts alongside the numbers, so a figure cannot appear on screen without the evidence about whether it means anything.

| File | Holds |
|---|---|
| `summary.json` | headline figures |
| `communities.json` | per-community service measures and coordinates |
| `regions.json` | regional aggregates and ARF counts |
| `monthly.json` | monthly series by pathway and by community |
| `symptoms.json` | presenting features, raw and stratified |
| `audit.json` | every signalscan finding |
| `categories.json` | all 167 columns, themed |
| `reliability.json` | the analyser league-table null result |

## What the site deliberately does not do

- It does not diagnose or triage. The presentation page is explicit that it is not a diagnostic aid.
- It does not rank or score communities. Quiet-testing flags compare a community against its own history only.
- It does not show a figure without its verdict.
