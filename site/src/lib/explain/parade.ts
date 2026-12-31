// "Where would your household stand?" (components/explain/SpendingParade.astro): India lined up by what each person spends,
// 5 in 100 people to a column, with the reader's own household marked.
import { niceTicks } from "../chart";
import { rupees, rupeesAxis } from "../format";

/** A class of the survey: from and to (% of people, poorest first) and its average spending per person a month. */
export interface SpendingClass { from: number; to: number; average: number }
/** "95-100" -> 95 and 100 */
export const classBounds = (name: string): [number, number] => {
  const m = /^(\d+)-(\d+)$/.exec(name);
  if (!m) throw new Error(`Not a spending class: ${name}`);
  return [Number(m[1]), Number(m[2])];
};

/** About how many in 100 people spend less than `amount`. The survey gives each class's average, taken here as the spending
 *  of the person in its middle, with a steady rate of increase between two middles. Beyond the first and last middles it
 *  only says so: [share, "under" | "over" | ""]. */
export function rank(classes: readonly SpendingClass[], amount: number): { share: number; beyond: "" | "under" | "over" } {
  const mid = classes.map((c) => (c.from + c.to) / 2);
  if (amount < classes[0].average) return { share: mid[0], beyond: "under" };
  const n = classes.length - 1;
  if (amount >= classes[n].average) return { share: mid[n], beyond: "over" };
  const i = classes.findIndex((c, k) => amount < classes[k + 1].average && amount >= c.average);
  const t = Math.log(amount / classes[i].average) / Math.log(classes[i + 1].average / classes[i].average);
  return { share: mid[i] + t * (mid[i + 1] - mid[i]), beyond: "" };
}
const upper = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
export const rankText = (r: ReturnType<typeof rank>) =>
  r.beyond === "under" ? `fewer than ${Math.ceil(r.share)}` : r.beyond === "over" ? `more than ${Math.floor(r.share)}` : `about ${Math.round(r.share)}`;

/** The columns of one place on a scale up to `top`, with a line at the reader's spending. */
export function paradeHtml(classes: readonly SpendingClass[], top: number, mine: number | null): string {
  const pc = (v: number) => Math.min(100, (v / top) * 100).toFixed(2);
  const ticks = niceTicks(0, top, 4).filter((t) => t <= top);
  const columns = classes.flatMap((c) => Array.from({ length: Math.round((c.to - c.from) / 5) }, () =>
    `<span class="column${mine != null && c.average <= mine ? " less" : ""}" style="height:${pc(c.average)}%"></span>`));
  return ticks.map((t) => `<i class="rule${t === 0 ? " zero" : ""}" style="bottom:${pc(t)}%"><span>${rupeesAxis(t)}</span></i>`).join("") +
    `<div class="columns">${columns.join("")}</div>` +
    (mine == null ? "" : `<i class="mine${mine > top ? " over" : ""}" style="bottom:${pc(mine)}%"><span>you${mine > top ? ` ↑ ${rupees(mine)}` : ""}</span></i>`);
}
/** The scale: up to the highest class of any place shown. */
export const paradeTop = (places: readonly (readonly SpendingClass[])[]) => niceTicks(0, Math.max(...places.flat().map((c) => c.average)), 4).at(-1)!;

export interface ParadePlace { id: string; name: string; classes: SpendingClass[] } // in today's prices
/** The sentence above the chart. `perPerson`: rupees a month. */
export function paradeFinding(places: readonly ParadePlace[], perPerson: number): string {
  const [villages, towns] = places.map((p) => rankText(rank(p.classes, perPerson)));
  return `Your household spends ${rupees(perPerson)} a month for each person. **${upper(villages)} in 100 people in villages** and **${towns} in 100 in towns** live on less than that.`;
}
/** "₹40,000" or "40000.50" -> 40000; null for nothing usable. */
export function amount(text: string): number | null {
  const v = Number(text.replace(/[₹,\s]/g, ""));
  return Number.isFinite(v) && v > 0 ? v : null;
}
