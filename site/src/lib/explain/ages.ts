// "Where you stand among all Indians by age" (components/explain/AgeFinder.astro): people by age and sex as bars on both
// sides, with the reader's own age group followed from year to year.
import { esc } from "./text";
import { decimal } from "../format";

export interface AgeData { groups: string[]; years: Record<string, { male: number[]; female: number[] }> } // in thousands
const all = (d: AgeData, year: string) => d.years[year].male.map((m, i) => m + d.years[year].female[i]);
/** The five-year group an age falls in; the last holds everyone from there on. */
export const groupOf = (d: AgeData, age: number) => Math.min(d.groups.length - 1, Math.floor(age / 5));

/** Share of people younger than an age, in %. Within a group people are taken as spread evenly, so it is an estimate; in
 *  the last, open group it cannot be told. */
export function younger(d: AgeData, year: string, age: number): number | undefined {
  const counts = all(d, year), g = Math.floor(age / 5);
  if (g >= counts.length - 1) return undefined;
  const below = counts.slice(0, g).reduce((a, b) => a + b, 0) + counts[g] * ((age - g * 5) / 5);
  return (below / counts.reduce((a, b) => a + b, 0)) * 100;
}

/** The longest bar of any year, so that the years share one scale. */
export const longest = (d: AgeData) => Math.max(...Object.values(d.years).flatMap((y) => [...y.male, ...y.female]));
/** The rows, oldest first. */
export function pyramidHtml(d: AgeData, year: string, age: number): string {
  const max = longest(d);
  const { male, female } = d.years[year], mine = age < 0 ? -1 : groupOf(d, age);
  const bar = (v: number) => `<span class="bar-in" style="width:${((v / max) * 100).toFixed(2)}%"></span>`;
  return d.groups.map((g, i) => {
    const cls = i === mine ? ' class="you"' : i < mine ? ' class="younger"' : "";
    return `<li${cls}><span class="side m">${bar(male[i])}</span><span class="age">${esc(g.replace("-", "–"))}</span><span class="side f">${bar(female[i])}</span></li>`;
  }).reverse().join("");
}

/** The sentence above the chart, for someone born in `born`. `now`: the year today, which sets the tense. */
export function ageFinding(d: AgeData, year: string, born: number, now: number): string {
  const age = Number(year) - born, counts = all(d, year), total = counts.reduce((a, b) => a + b, 0);
  const are = Number(year) > now ? "will be" : Number(year) < now ? "were" : "are";
  if (age < 0) return `In ${year}, before you were born, India had about ${decimal(total / 1e4, 0)} crore people.`;
  const share = younger(d, year, age);
  if (share === undefined) {
    return `In ${year} you ${are} about ${age}, among the **${decimal((counts[counts.length - 1] / total) * 100)} in 100 Indians aged 80 or more**.`;
  }
  const last = Object.keys(d.years).at(-1)!, then = younger(d, last, age);
  return `In ${year} you ${are} about ${age}. **About ${Math.round(share)} in 100 Indians ${are} younger than you.**` +
    (year === last || then === undefined ? "" : ` In ${last}, someone of that same age will have about ${Math.round(then)} in 100 younger than them.`);
}
