// Read-only access to GDP per person and population of the world's countries, ../gdp/data/world.json (the World Bank's figures,
// downloaded and checked by the GDP pipeline).
import { readAreaJson } from "../area-data";

export interface Country { name: string; gdp_per_person: Record<string, number>; people: Record<string, number> }
const DS = readAreaJson<{ generated_at: string; years: string[]; countries: Record<string, Country> }>("gdp", "world.json");
/** By the World Bank's codes, as its names can change. */
export const { IND: INDIA, CHN: CHINA } = DS.countries;
export const OTHERS = Object.values(DS.countries).filter((c) => c !== INDIA);
export const WORLD_YEARS = DS.years; // 1990 onward
export const WORLD_LATEST = WORLD_YEARS[WORLD_YEARS.length - 1];
/** The World Bank files a fiscal year of India's under the calendar year it starts in. */
export const worldYear = (fy: string) => fy.slice(0, 4);

/** Of 100 people outside India, how many live in countries whose GDP per person is below `gdp`. Countries without a figure are left out. */
export function poorerThan(gdp: number, year: string, others: readonly Country[] = OTHERS): number {
  const known = others.filter((c) => c.gdp_per_person[year] != null && c.people[year] != null);
  const people = (xs: readonly Country[]) => xs.reduce((a, c) => a + c.people[year], 0);
  return (people(known.filter((c) => c.gdp_per_person[year] < gdp)) / people(known)) * 100;
}

/** The first year from which a country has stayed at or above `gdp`: null when it was there in its first year on record and ever
 *  since, undefined when it is below it now. */
export function passed(c: Country, gdp: number, years: readonly string[] = WORLD_YEARS): string | null | undefined {
  const known = years.filter((y) => c.gdp_per_person[y] != null);
  const below = known.map((y) => c.gdp_per_person[y] < gdp).lastIndexOf(true);
  return below === known.length - 1 ? undefined : below < 0 ? null : known[below + 1];
}
