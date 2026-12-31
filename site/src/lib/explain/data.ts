// What the charts in components/explain/ show, picked from the areas' verified data. The arithmetic (rounding to whole
// people, shares, amounts per person, today's spending in survey prices) is said on the page wherever it is used.
import * as J from "../jobs-prices/data";
import * as P from "../people/data";
import { STATES, STATE_YEARS, LATEST as STATES_YEAR, sNode, gsdpCur, gsdpPerPerson, incomePerPerson } from "../gdp/states";
import * as G from "../gdp/data";
import { INDIA, WORLD_YEARS, worldYear } from "../gdp/world";
import { stateKey } from "../states";
import { outOf100 } from "./hundred";
import type { Item } from "./basket";
import type { StripeRow } from "./stripes";
import { classBounds, type SpendingClass } from "./parade";

const present = <T>(v: T | null | undefined): v is T => v != null;

// ---- 100 women and 100 men -------------------------------------------------------------------------
export const SECTOR_IDS = { all: "rural + urban", rural: "rural", urban: "urban" } as const;
export type SectorId = keyof typeof SECTOR_IDS;
export const WORK_YEAR = J.WORK_LATEST < J.PLFS_LATEST ? J.WORK_LATEST : J.PLFS_LATEST; // both parts must be out

/** 100 people of one sex in one place, or null where MoSPI has no figures (Chandigarh's villages). */
export function hundred(state: string, sector: SectorId, gender: "female" | "male", year = WORK_YEAR): number[] | null {
  const where = { year, state, sector: SECTOR_IDS[sector], gender };
  const r = J.rate(where);
  const kinds = J.WORKERS.filter((w) => w.year === year && w.state === state && w.sector === where.sector && w.gender === gender
    && w.status === J.USUAL && w.breakdown === "broad_status_employment");
  const of = (n: string) => kinds.find((w) => w.category.startsWith(n))?.value;
  const [own, helper, regular, casual] = ["1.", "2.", "4.", "5."].map(of);
  if (!present(r?.lfpr) || !present(r.wpr) || !present(own) || !present(helper) || !present(regular) || !present(casual)) return null;
  return own + helper + regular + casual ? outOf100({ lfpr: r.lfpr, wpr: r.wpr, own, helper, regular, casual }) : null;
}
export const HUNDRED_PLACES = ["All India", ...J.PLFS_STATES];

// ---- your own inflation ------------------------------------------------------------------------------
const DIVISION_NAMES: Record<string, string> = { // the names of the divisions as people say them, by code
  "01": "Food and drink at home", "02": "Paan, tobacco, alcohol", "03": "Clothes and shoes", "04": "Rent, power, gas, water",
  "05": "Furniture and home goods", "06": "Health", "07": "Transport and fuel", "08": "Phone and internet", "09": "Fun, sport, culture",
  "10": "Education", "11": "Eating out, hotels", "13": "Personal care, jewellery, other",
};
const COLUMN = { rural: 0, urban: 1, all: 2 } as const;
/** The divisions of the new index in its latest month, and the official rate, for one kind of place. */
export function basket(sector: SectorId): { items: Item[]; official: number } {
  const i = COLUMN[sector], field = (["rural_2024", "urban_2024", "combined_2024"] as const)[i];
  const rows = J.cpi24Rows("divisions"), total = rows.find((r) => r.code === "00")!;
  const items = rows.filter((r) => r.code !== "00").map((r) => {
    const w = J.CPI24_WEIGHTS.find((x) => x.division.toLowerCase() === r.name.toLowerCase());
    const index = r.index[i], change = r.inflation[i];
    if (!w || index == null || change == null) throw new Error(`Own inflation: no weight, index or change for ${r.name}`);
    return { name: r.code, short: DIVISION_NAMES[r.code] ?? r.name, weight: w[field], index, change };
  });
  return { items, official: total.inflation[i]! };
}

// ---- twelve years of prices ---------------------------------------------------------------------------
const FB = "Food and Beverages|", MISC = "Miscellaneous|";
const STRIPES: [key: string, name: string][] = [
  [J.GENERAL, "All items"], [J.FOOD, "All food"], [`${FB}Vegetables`, "Vegetables"], [`${FB}Pulses and Products`, "Pulses"],
  [`${FB}Oils and Fats`, "Cooking oil"], [`${FB}Spices`, "Spices"], [`${FB}Cereals and Products`, "Cereals"], [`${FB}Fruits`, "Fruit"],
  [`${FB}Egg`, "Eggs"], [`${FB}Meat and Fish`, "Meat and fish"], [`${FB}Milk and Products`, "Milk"],
  ["Fuel and Light|Fuel and Light-Overall", "Fuel and light"], ["Clothing and Footwear|Clothing and Footwear-Overall", "Clothes and shoes"],
  ["Housing|Housing-Overall", "Housing (towns)"], [`${MISC}Health`, "Health"], [`${MISC}Education`, "Education"],
  [`${MISC}Transport and Communication`, "Transport, phones"],
];
/** The divisions of the new index that MoSPI's table of old and new weights matches with a group of the old one drawn here. */
const DIVISION_OF: Record<string, string> = { "Clothing and Footwear|Clothing and Footwear-Overall": "03", [`${MISC}Health`]: "06", [`${MISC}Education`]: "10" };
/** Every month with a yearly change: the old series to its end, then the new one for the rows it has too; `lastOld` is the
 *  position of the old series' last month. */
export function stripes(): { months: string[]; rows: StripeRow[]; lastOld: number } {
  const first = J.cpiAllIndia(J.GENERAL).find((p) => p.inflation != null)!.month;
  const months = J.monthRange(first, J.CPI24_LATEST > J.CPI_LAST ? J.CPI24_LATEST : J.CPI_LAST);
  const lastOld = months.indexOf(J.CPI_LAST);
  const now = (key: string, m: string) => key === J.GENERAL ? J.CPI24.find((p) => p.month === m)?.inflation[2] : key === J.FOOD ? J.cfpi24(m)?.inflation?.[2]
    : J.cpi24Rows("divisions", m).find((r) => r.code === DIVISION_OF[key])?.inflation[2];
  const rows = STRIPES.map(([key, name]) => {
    const points = J.cpiAllIndia(key), use = points.length ? points : J.cpiAllIndia(key, "Urban"); // housing: towns only
    if (!use.length) throw new Error(`Price stripes: no series for ${key}`);
    const old = new Map(use.map((p) => [p.month, p.inflation]));
    return { name, values: months.map((m, i) => (i <= lastOld ? old.get(m) : now(key, m)) ?? null), gap: "not shown, because the new index groups items differently." };
  });
  return { months, rows, lastOld };
}

// ---- where your household stands -------------------------------------------------------------------------
export interface Place { id: "rural" | "urban"; name: string; survey: SpendingClass[]; prices: number; classes: SpendingClass[] }
/** The spending classes of villages and towns as surveyed and in today's prices (`classes`), and `prices`: how much prices have risen there since the survey year, as a
 *  factor. The survey ran from August to July, so the index is averaged over those months; MoSPI's linking factor turns
 *  the new index into the old one's terms, for today and for any survey month after the old index ended. */
export function spendingPlaces(year = J.HCES_LATEST): Place[] {
  const start = Number(year.slice(0, 4)), survey = J.monthRange(`${start}-08`, `${start + 1}-07`);
  return (["Rural", "Urban"] as const).map((sector, i) => {
    const surveyed = J.hces({ indicator: "classes", year, state: "All India", sector, imputation_type: J.NOT_IMPUTED })
      .filter((r) => r.category !== "All" && r.value != null)
      .map((r) => { const [from, to] = classBounds(r.category); return { from, to, average: r.value! }; })
      .sort((a, b) => a.from - b.from);
    const old = new Map(J.cpiAllIndia(J.GENERAL, sector).map((p) => [p.month, p.index]));
    const next = new Map(J.CPI24.map((p) => [p.month, p.index[i] / J.CPI24_LINKING[sector]]));
    const then = survey.map((m) => old.get(m) ?? next.get(m)).filter(present);
    if (then.length !== 12 || surveyed.at(-1)?.to !== 100) throw new Error(`Household spending: figures missing for ${sector}, ${year}`);
    const prices = next.get(J.CPI24_LATEST)! / (then.reduce((a, b) => a + b, 0) / 12);
    return { id: sector.toLowerCase() as Place["id"], name: sector === "Rural" ? "Villages" : "Towns", survey: surveyed, prices, classes: surveyed.map((c) => ({ ...c, average: Math.round(c.average * prices) })) };
  });
}

// ---- India by people and economy --------------------------------------------------------------------------
/** India's income per person (net national income) in the year the states are compared, on the states' base. */
export function indiaIncome(year = STATES_YEAR): number {
  const stage = G.latestStage(G.OLD, year, (n) => n.per_person?.nni?.cur);
  const v = stage && G.node(G.OLD, year, stage)?.per_person?.nni?.cur;
  if (!v) throw new Error(`No income per person for India in ${year}`);
  return v;
}
/** People (on 1 October, in thousands), GSDP and income per person of a state, however it is spelt. */
export function stateFacts(name: string, year = STATES_YEAR) {
  const state = STATES.find((s) => stateKey(s) === stateKey(name)), n = state ? sNode(state, year) : undefined;
  const people = P.population(name, year.slice(0, 4));
  if (!people) throw new Error(`No population for ${name} in ${year}`);
  return { people, economy: (n && gsdpCur(n)) ?? null, income: (n && incomePerPerson(n)) ?? null };
}

// ---- which country each state is like ---------------------------------------------------------------------
/** The latest year nearly all states have published and the World Bank has too. */
export const TWINS_YEAR = STATE_YEARS.filter((y) => y <= STATES_YEAR && WORLD_YEARS.includes(worldYear(y))).pop()!;
/** GDP per person of India and of each state in the World Bank's dollars. A state's is its ratio to India's GDP per person in MoSPI's accounts (both at
 *  current prices, on the states' base) times the World Bank's figure for India in the same year. */
export function amongCountries(year = TWINS_YEAR) {
  const stage = G.latestStage(G.OLD, year, (n) => n.per_person?.gdp?.cur), all = stage && G.node(G.OLD, year, stage)?.per_person?.gdp?.cur;
  const india = INDIA.gdp_per_person[worldYear(year)];
  if (!all || !india) throw new Error(`No GDP per person for India in ${year}`);
  const state = (name: string) => {
    const s = STATES.find((x) => stateKey(x) === stateKey(name)), n = s ? sNode(s, year) : undefined, own = n && gsdpPerPerson(n);
    return own ? (own / all) * india : null;
  };
  return { india, state };
}
