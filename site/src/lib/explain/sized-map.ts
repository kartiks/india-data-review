// "India drawn by people, not by land" (components/explain/SizedMap.astro): each state as a circle as large as its people or
// its economy, near its place on the map. The layout is worked out when the site is built.

export interface Spot { x: number; y: number; r: number }
type Point = readonly [number, number];
const closed = (ring: readonly Point[]) => ring.map((p, i) => [p, ring[(i + 1) % ring.length]] as const);
export const ringArea = (ring: readonly Point[]) => closed(ring).reduce((a, [p, q]) => a + p[0] * q[1] - q[0] * p[1], 0) / 2;
export function ringCentre(ring: readonly Point[]): Point {
  const a = ringArea(ring);
  const c = (i: 0 | 1) => closed(ring).reduce((s, [p, q]) => s + (p[i] + q[i]) * (p[0] * q[1] - q[0] * p[1]), 0) / (6 * a);
  return [c(0), c(1)];
}

/** Circles whose areas are proportional to `sizes` and add up to `ink`, each pulled to its home and pushed off the others
 *  until none overlap: the smaller of two gives way more. Stays inside width × height. */
export function spread(homes: readonly Point[], sizes: readonly number[], ink: number, width: number, height: number, rounds = 3000): Spot[] {
  const total = sizes.reduce((a, b) => a + b, 0);
  const spots = homes.map(([x, y], i) => ({ x, y, r: Math.sqrt(((sizes[i] / total) * ink) / Math.PI) }));
  const shown = spots.filter((s) => s.r > 0);
  const GAP = 1.2, EDGE = 2;
  for (let n = 0; n < rounds; n++) {
    const pull = 0.03 * (1 - n / rounds);
    spots.forEach((s, i) => { s.x += (homes[i][0] - s.x) * pull; s.y += (homes[i][1] - s.y) * pull; });
    for (let i = 0; i < shown.length; i++) {
      for (let j = i + 1; j < shown.length; j++) {
        const a = shown[i], b = shown[j], dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 0.01, over = a.r + b.r + GAP - d;
        if (over <= 0) continue;
        const give = b.r ** 2 / (a.r ** 2 + b.r ** 2), ux = (dx / d) * over, uy = (dy / d) * over;
        a.x -= ux * give; a.y -= uy * give; b.x += ux * (1 - give); b.y += uy * (1 - give);
      }
    }
    for (const s of shown) {
      s.x = Math.min(width - s.r - EDGE, Math.max(s.r + EDGE, s.x));
      s.y = Math.min(height - s.r - EDGE, Math.max(s.r + EDGE, s.y));
    }
  }
  const round = (v: number) => Math.round(v * 10) / 10;
  return spots.map((s) => ({ x: round(s.x), y: round(s.y), r: round(s.r) }));
}

/** Two-letter codes, as on vehicle number plates (Uttarakhand keeps its older UK), by stateKey. */
export const STATE_CODES: Record<string, string> = {
  andamanandnicobar: "AN", andhrapradesh: "AP", arunachalpradesh: "AR", assam: "AS", bihar: "BR", chandigarh: "CH", chhattisgarh: "CG",
  dadraandnagarhavelianddamananddiu: "DD", delhi: "DL", goa: "GA", gujarat: "GJ", haryana: "HR", himachalpradesh: "HP",
  jammuandkashmir: "JK", jharkhand: "JH", karnataka: "KA", kerala: "KL", ladakh: "LA", lakshadweep: "LD", madhyapradesh: "MP",
  maharashtra: "MH", manipur: "MN", meghalaya: "ML", mizoram: "MZ", nagaland: "NL", odisha: "OD", puducherry: "PY", punjab: "PB",
  rajasthan: "RJ", sikkim: "SK", tamilnadu: "TN", telangana: "TS", tripura: "TR", uttarpradesh: "UP", uttarakhand: "UK", westbengal: "WB",
};

export type View = "land" | "people" | "economy";
export interface SizedState { key: string; name: string; people: number; economy: number | null; land: number; income: number | null } // people in thousands
export const share = (states: readonly SizedState[], s: SizedState, by: View) =>
  ((s[by] ?? 0) / states.reduce((a, x) => a + (x[by] ?? 0), 0)) * 100;
const about = (v: number) => (v < 1 ? "under 1%" : `${Math.round(v)}%`);

/** The sentence above the map. `india`: income per person for all India. */
export function sizedFinding(states: readonly SizedState[], by: View, india: number): string {
  const sorted = (v: View) => [...states].sort((a, b) => (b[v] ?? 0) - (a[v] ?? 0));
  const sum = (xs: readonly SizedState[], v: View) => Math.round(xs.reduce((a, s) => a + share(states, s, v), 0));
  if (by === "land") {
    const [big] = sorted("land");
    return `The usual map gives size to land. ${big.name} is the largest state, with ${about(share(states, big, "land"))} of the land but ${about(share(states, big, "people"))} of the people.`;
  }
  const poorest = states.filter((s) => s.income != null && s.people >= 10000).sort((a, b) => a.income! - b.income!).slice(0, 2); // of those with a crore people or more
  const two = poorest.map((s) => s.name).join(" and ");
  if (by === "people") {
    const below = states.filter((s) => s.income != null && s.income < india);
    return `**${sum(below, "people")} in 100 Indians live in states where income per person is below the All India figure.** ${two}, the two large states where it is lowest, hold ${sum(poorest, "people")} in 100.`;
  }
  const [first] = sorted("economy");
  return `By size of economy, ${first.name} leads with ${about(share(states, first, "economy"))}. ${two} shrink: ${sum(poorest, "people")}% of the people, ${sum(poorest, "economy")}% of the economy.`;
}
