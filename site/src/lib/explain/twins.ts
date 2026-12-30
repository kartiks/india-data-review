// "Which country is your state like?" (components/explain/Twins.astro): each state beside the country with the nearest GDP per
// person, and where it stands among all the world's countries. The twins are found when the site is built; the strip of
// countries is drawn at build time and again by scripts/explain/twins.ts.
import { esc } from "./text";

export interface Nation { name: string; gdp: number; people: number }
export interface Spot extends Nation { x: number; y: number; r: number }
export interface Twin { twin: Nation; below: Nation | null; above: Nation | null }

/** The nearest of `nations` by ratio, and the next one below and above it. */
export function twinOf(gdp: number, nations: readonly Nation[]): Twin {
  const apart = (n: Nation) => Math.abs(Math.log(n.gdp / gdp));
  const twin = nations.reduce((a, b) => (apart(b) < apart(a) ? b : a));
  const rest = nations.filter((n) => n !== twin).sort((a, b) => a.gdp - b.gdp);
  return { twin, below: rest.filter((n) => n.gdp <= gdp).pop() ?? null, above: rest.find((n) => n.gdp > gdp) ?? null };
}

export const dollars = (v: number) => `$${(Math.round(v / 100) * 100).toLocaleString("en-US")}`;

// ---- the strip: every country a circle as large as its people, placed by GDP per person ---------------------------------
export const W = 360, H = 212;
const LOW = 900, HIGH = 160000, SIDE = 4, TOP = 34, FLOOR = 186, MIDDLE = (TOP + FLOOR) / 2, LARGEST = 27;
const TICKS = [1000, 2000, 5000, 10000, 20000, 50000, 100000];
export const xOf = (gdp: number) => SIDE + (Math.log(Math.min(HIGH, Math.max(LOW, gdp)) / LOW) / Math.log(HIGH / LOW)) * (W - 2 * SIDE);
const tenth = (v: number) => Math.round(v * 10) / 10;

/** Place the largest first, each as near the middle line as it fits without touching the ones already there. */
export function swarm(nations: readonly Nation[]): Spot[] {
  const most = Math.max(...nations.map((n) => n.people)), placed: Spot[] = [];
  for (const n of [...nations].sort((a, b) => b.people - a.people)) {
    const x = tenth(xOf(n.gdp)), r = tenth(Math.max(1.4, LARGEST * Math.sqrt(n.people / most)));
    let y = MIDDLE;
    for (let step = 1; placed.some((p) => Math.hypot(p.x - x, p.y - y) < p.r + r + 0.5); step++) y = MIDDLE + (step % 2 ? 0.5 : -0.5) * Math.ceil(step / 2);
    placed.push({ ...n, x, y, r });
  }
  return placed;
}

/** `place` (a state, or India) marked among the countries: those poorer than it are filled, its twin is ringed. */
export function stripSvg(spots: readonly Spot[], place: { name: string; gdp: number }, twin: string): string {
  const x = tenth(xOf(place.gdp)), anchor = x < 80 ? "start" : x > W - 80 ? "end" : "middle";
  const side = (s: Spot) => (s.gdp < place.gdp ? "under" : "over");
  const ticks = TICKS.map((t) => {
    const at = tenth(xOf(t));
    return `<line class="tick" x1="${at}" x2="${at}" y1="${FLOOR}" y2="${FLOOR + 5}"/><text class="at" x="${at}" y="${FLOOR + 18}">$${t / 1000}k</text>`;
  }).join("");
  const circles = spots.map((s) => `<circle class="${side(s)}${s.name === twin ? " twin" : ""}" cx="${s.x}" cy="${s.y}" r="${s.r}"><title>${esc(s.name)}: ${dollars(s.gdp)}</title></circle>`).join("");
  const names = spots.filter((s) => s.name.length * 5.6 < 2 * s.r).map((s) => `<text class="in ${side(s)}" x="${s.x}" y="${s.y + 3.5}">${esc(s.name)}</text>`).join("");
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(`${place.name} among the world's countries by GDP per person: ${dollars(place.gdp)}, nearest ${twin}`)}">` +
    `<line class="axis" x1="0" x2="${W}" y1="${FLOOR}" y2="${FLOOR}"/>${ticks}` +
    `<line class="here" x1="${x}" x2="${x}" y1="${TOP - 12}" y2="${FLOOR}"/>${circles}${names}` +
    `<text class="who" x="${x}" y="${TOP - 18}" text-anchor="${anchor}">${esc(place.name)}</text></svg>`;
}

/** What a tapped state says, for one year. `india`: GDP per person of India as a whole; `poorer`: of 100 people outside India, how many live in poorer countries. */
export function twinText(name: string, gdp: number, t: Twin, india: number, poorer: number, year: string): string {
  const ratio = gdp / india;
  const beside = name === "India" ? "" : Math.abs(ratio - 1) < 0.05 ? ", about the same as India as a whole" : ratio < 1 ? `, ${Math.round(ratio * 100)}% of India's figure` : `, ${ratio.toFixed(1)} times India's figure`;
  const next = [t.below && `${t.below.name} just below`, t.above && `${t.above.name} just above`].filter(Boolean).join(" and ");
  return `**${name}: ${dollars(gdp)} a person in ${year}${beside}.** The nearest country of a crore people or more is **${t.twin.name}** (${dollars(t.twin.gdp)})${next ? `, with ${next}` : ""}. ` +
    `Outside India, ${poorer < 0.5 ? "fewer than 1" : Math.round(poorer)} in 100 people live in countries poorer than this.`;
}

export interface TwinState { name: string; people: number; gdp: number | null; twin: string | null } // people in thousands
/** The sentence above the map, from the poorest and the richest state of a crore people or more. */
export function twinsFinding(states: readonly TwinState[], indiaTwin: string, year: string): string {
  const large = states.filter((s) => s.gdp != null && s.people >= 10000).sort((a, b) => a.gdp! - b.gdp!), low = large[0], high = large[large.length - 1];
  return `**By what each produced per person in ${year}, ${low.name} is like ${low.twin} and ${high.name} like ${high.twin}.** India as a whole is near ${indiaTwin}.`;
}
