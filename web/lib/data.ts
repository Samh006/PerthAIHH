import summary from "@/public/data/summary.json";
import communities from "@/public/data/communities.json";
import regions from "@/public/data/regions.json";
import monthly from "@/public/data/monthly.json";
import symptoms from "@/public/data/symptoms.json";
import audit from "@/public/data/audit.json";
import categories from "@/public/data/categories.json";
import reliability from "@/public/data/reliability.json";
import cascade from "@/public/data/cascade.json";
import benchmarks from "@/public/data/benchmarks.json";

export type Community = (typeof communities)[number];
export type Region = (typeof regions)[number];
export type Finding = (typeof audit)["findings"][number];
export type Column = (typeof categories)["columns"][number];
export type Symptom = (typeof symptoms)["symptoms"][number];

export type OpenLoop = (typeof cascade)["openLoops"][number];
export type Comparison = (typeof benchmarks)["comparisons"][number];

export { summary, communities, regions, monthly, symptoms, audit, categories, reliability, cascade, benchmarks};

/** Metrics the map can colour by. Each one is a service measure -- something a
 *  health service can change -- not a judgement about a community. */
export const MAP_METRICS = [
  {
    id: "tests",
    label: "Tests done",
    unit: "tests",
    help: "How many Strep A tests the clinic recorded. Activity, not need.",
    get: (c: Community) => c.tests,
    fmt: (v: number) => v.toLocaleString(),
  },
  {
    id: "positives",
    label: "Positive results",
    unit: "positives",
    help: "Count of positive Strep A results. Scales with testing effort, so read it beside tests done.",
    get: (c: Community) => c.positives,
    fmt: (v: number) => v.toLocaleString(),
  },
  {
    id: "positivity",
    label: "Positivity",
    unit: "% of tests",
    help: "Share of tests that found Strep A. Among people who were tested, not among the population.",
    get: (c: Community) => c.positivity ?? NaN,
    fmt: (v: number) => `${v.toFixed(1)}%`,
  },
  {
    id: "sameDayPct",
    label: "Treated same day",
    unit: "% of treated",
    help: "Share treated on the day of the visit. This is what point-of-care testing moves.",
    get: (c: Community) => c.sameDayPct ?? NaN,
    fmt: (v: number) => `${v.toFixed(0)}%`,
  },
  {
    id: "medianTurnaround",
    label: "Result wait",
    unit: "hours (median)",
    help: "Median hours from swab to result. Around 0.7 h with an analyser on site, around 84 h without.",
    get: (c: Community) => c.medianTurnaround ?? NaN,
    fmt: (v: number) => (v < 10 ? `${v.toFixed(1)} h` : `${v.toFixed(0)} h`),
  },
  {
    id: "poctAvailablePct",
    label: "Analyser available",
    unit: "% of visits",
    help: "Share of visits where an analyser was available on the day.",
    get: (c: Community) => c.poctAvailablePct ?? NaN,
    fmt: (v: number) => `${v.toFixed(0)}%`,
  },
  {
    id: "untreatedPositives",
    label: "Positive, not treated",
    unit: "people",
    help: "Positive results with no treatment recorded. A follow-up list for a clinic nurse, not a judgement.",
    get: (c: Community) => c.untreatedPositives,
    fmt: (v: number) => v.toLocaleString(),
  },
  {
    id: "testsPer1k",
    label: "Tests per 1,000 people",
    unit: "per 1,000",
    help: "Testing effort against community population. Low can mean low need or low reach -- it cannot tell you which.",
    get: (c: Community) => c.testsPer1k ?? NaN,
    fmt: (v: number) => v.toFixed(1),
  },
] as const;

export type MapMetric = (typeof MAP_METRICS)[number];
