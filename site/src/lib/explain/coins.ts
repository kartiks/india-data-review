// "The Budget in ₹1 coins" (components/explain/Coins.astro): a budget divided by India's people and the days of the year.
import type { Part } from "../budget/views";

const CRORE = 1e7;
export interface CoinRow { id: string; label: string; rupees: number; href?: string; debt: boolean }
/** Rupees a day for each person: `value` in ₹ crore, `people` in thousands. */
export const perPersonPerDay = (value: number, people: number) => (value * CRORE) / (people * 1000) / 365;

/** Shorter names, since each row needs its coins on a phone; others lose "Ministry of". */
const SHORT: Record<string, string> = {
  consumer_affairs_food_pd: "Food subsidy and consumer affairs", finance: "Finance ministry, without interest",
  chemicals_fertilizers: "Fertilisers and chemicals", home_affairs: "Home affairs: police, some union territories",
  jal_shakti: "Water and sanitation", housing_urban_affairs: "Housing and cities", communications: "Telecom and post",
  road_transport_highways: "Roads and highways", rural_development: "Rural development", agriculture_farmers_welfare: "Farming", health_family_welfare: "Health",
};
const DEBT = new Set(["borrowing", "interest"]);
export function coinRows(parts: readonly Part[], people: number): CoinRow[] {
  return parts.map((p) => ({
    id: p.id, label: SHORT[p.id] ?? p.label.replace(/^Ministry of (the )?/, ""),
    rupees: perPersonPerDay(p.value, people), href: p.href, debt: DEBT.has(p.id),
  }));
}

export const COIN = 20; // width of one coin's place, in viewBox units
/** One coin, as a pattern that repeats along a row. The ₹ and the inner ring (.face) show only where there is room. */
export const coinPattern = (id: string, color: string) =>
  `<pattern id="${id}" width="${COIN}" height="${COIN}" patternUnits="userSpaceOnUse"><circle cx="10" cy="10" r="9" style="fill:${color}"/>` +
  `<g class="face"><circle cx="10" cy="10" r="7.2"/><text x="10" y="13.8">₹</text></g></pattern>`;
/** How long a row of ₹1 coins is; the last is cut to the part of a rupee. */
export const coinsWidth = (rupees: number) => Math.floor(rupees) * COIN + (rupees % 1 > 0.04 ? 1 + (rupees % 1) * (COIN - 2) : 0);

/** The sentence above each side of the chart. */
export function coinsFinding(rows: readonly CoinRow[], side: "to" | "from", year: string, estimate: boolean): string {
  const total = rows.reduce((a, r) => a + r.rupees, 0), of = (id: string) => rows.find((r) => r.id === id)?.rupees ?? 0;
  const day = `**₹${Math.round(total)} a day for each person** in India`;
  if (side === "to") {
    return `Budget ${year} ${estimate ? "comes" : "came"} to about ${day}. ₹${of("states").toFixed(0)} of it ${estimate ? "is" : "was"} passed to states as their share of taxes, ` +
      `and interest on past loans ${estimate ? "takes" : "took"} ₹${of("interest").toFixed(0)}.`;
  }
  const taxes = rows.filter((r) => r.id !== "borrowing" && r.id !== "non_tax" && r.id !== "non_debt");
  const top = Math.max(...taxes.map((r) => r.rupees));
  return `The Centre ${estimate ? "raises" : "raised"} about ${day}, and ${estimate ? "borrows" : "borrowed"} ₹${of("borrowing").toFixed(0)} of it` +
    (of("borrowing") > top ? `, more than it ${estimate ? "gets" : "got"} from any single tax.` : ".");
}
