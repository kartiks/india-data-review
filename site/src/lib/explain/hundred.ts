// "100 women and 100 men" (components/explain/Hundred.astro): what every adult does, not only those the unemployment
// rate counts, as whole people out of 100.
import { esc, wholeParts } from "./text";

/** What a person mainly does, in the order drawn. The last is outside the workforce: drawn as an outline. */
export const KINDS = [
  { label: "Salaried job", color: "var(--s1)" },
  { label: "Own farm, shop or business", color: "var(--s2)" },
  { label: "Unpaid help in a family business", color: "var(--s3)" },
  { label: "Casual, day-wage work", color: "var(--s6)" },
  { label: "Looking for work (“unemployed”)", color: "var(--s5)" },
  { label: "Not working or looking: study, home, age, health", color: "" },
] as const;

export interface Shares { lfpr: number; wpr: number; own: number; helper: number; regular: number; casual: number }
/** Out of 100 people: workers split by type of work, those looking (participation less workers), and the rest. */
export function outOf100(s: Shares): number[] {
  const looking = Math.max(0, s.lfpr - s.wpr); // both are rounded, so a tiny state can come out just under zero
  return wholeParts([...[s.regular, s.own, s.helper, s.casual].map((v) => (s.wpr * v) / 100), looking, 100 - s.wpr - looking]);
}

/** The kind of each of the 100 people, in drawing order. */
export const people = (counts: readonly number[]) => counts.flatMap((n, k) => Array<number>(n).fill(k));

const PERSON = "M0-7.6a3.5 3.5 0 1 1 0 7a3.5 3.5 0 0 1 0-7M-5.6 8.6V5.4A4.7 4.7 0 0 1-.9.7H.9A4.7 4.7 0 0 1 5.6 5.4V8.6Z";
export const describe = (counts: readonly number[]) => KINDS.map((k, i) => `${k.label}: ${counts[i]}`).join("; ");
/** 100 figures, ten to a row, each of a kind (the class k0 to k5). The browser changes their classes and the label. */
export function figuresSvg(kinds: readonly number[], label: string): string {
  const figures = kinds.map((k, i) => `<path class="k${k}" d="${PERSON}" transform="translate(${10 + (i % 10) * 20} ${11 + Math.floor(i / 10) * 21})"/>`);
  return `<svg class="who" viewBox="0 0 200 212" role="img" aria-label="${esc(label)}">${figures.join("")}</svg>`;
}
export const hundredSvg = (counts: readonly number[], who: string) => figuresSvg(people(counts), `100 ${who}. ${describe(counts)}`);

/** The sentence above the chart. */
export function hundredFinding(women: readonly number[], men: readonly number[], place: string, sector: string): string {
  const whom = sector === "rural" ? "village " : sector === "urban" ? "town " : "";
  const at = place === "All India" ? "" : ` in ${place}`;
  const working = (x: readonly number[]) => x[0] + x[1] + x[2] + x[3];
  return `Of 100 ${whom}women${at}, **${women[5]} neither work nor look for work**, so the unemployment rate never counts them. ` +
    `Among men it is ${men[5]}. ${working(women)} women and ${working(men)} men have work, and ${women[0]} of those women ${women[0] === 1 ? "has" : "have"} a salaried job.`;
}
