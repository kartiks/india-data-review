// "100 children under five" (components/explain/Children.astro): how many are too short, too thin or too light, or have
// too little iron-rich blood, in the last three rounds of the National Family Health Survey.

export const MEASURES = [
  { id: "stunted", label: "Too short for their age", are: "too short for their age", means: "Stunted: a sign of poor food or repeated illness over a long time." },
  { id: "wasted", label: "Too thin for their height", are: "too thin for their height", means: "Wasted: a sign of too little food or of illness in recent weeks." },
  { id: "underweight", label: "Too light for their age", are: "too light for their age", means: "Underweight: too short, too thin or both." },
  { id: "anaemic", label: "Anaemic (6 months and older)", are: "anaemic", means: "Anaemic: too little haemoglobin, which carries oxygen in the blood (under 11 grams a decilitre)." },
] as const;
export type Measure = (typeof MEASURES)[number]["id"];
export type Rates = Partial<Record<Measure, number>>; // % of children

/** Children out of 100, rounded as the Health Ministry rounds: to one decimal, then to a whole number (35.47 to 35.5 to 36). */
export const outOf = (percent: number) => Math.round(Math.round(percent * 10 + 1e-6) / 10);
/** The kind of each figure: k0 the children counted, k5 the rest. */
export const kinds = (n: number) => Array.from({ length: 100 }, (_, i) => (i < n ? 0 : 5));
export const label = (n: number, m: number, year: string) => `${year}: ${n} of 100 children ${MEASURES[m].are}`;

/** The sentence above the chart: the newest survey with a figure, beside the one before it. `rates`: one per survey, oldest first. */
export function childrenFinding(m: number, rates: readonly (Rates | undefined)[], place: string, sector: string, years: readonly string[]): string {
  const { id, are } = MEASURES[m], found = rates.flatMap((r, i) => (r?.[id] === undefined ? [] : [{ i, n: outOf(r[id]) }]));
  const towns = sector === "rural" ? "the villages" : sector === "urban" ? "the towns" : "", india = place === "All India";
  const at = towns ? ` in ${towns} of ${india ? "India" : place}` : india ? "" : ` in ${place}`;
  const now = found.at(-1), before = found.at(-2);
  if (!now) return `The survey gives no figure for ${towns ? `${towns} of ` : ""}${india ? "India" : place}.`;
  const change = !before ? ". No earlier survey has a figure to compare" : before.n === now.n ? `, the same as in ${years[before.i]}` : `, ${now.n < before.n ? "down" : "up"} from ${before.n} in ${years[before.i]}`;
  return `Of 100 children ${id === "anaemic" ? "aged 6 months to under five years" : "under five"}${at}, **${now.n} ${now.n === 1 ? "was" : "were"} ${are}** in ${years[now.i]}${change}.`;
}
