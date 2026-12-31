// Read-only access to the verified dataset in ../people/data/people.json (built and checked by its pipeline). This file only
// picks and labels published figures.
import { readAreaJson } from "../area-data";
import { stateKey } from "../states";
import type { AgeData } from "../explain/ages";

interface Dataset {
  generated_at: string;
  time_use: { surveys: string[]; ages: string[]; activities: Record<string, string>; minutes: Record<string, Record<string, number | null>> };
  ages: AgeData;
  states: Record<string, Record<string, number>>;
}
export const DS = readAreaJson<Dataset>("people", "people.json");
export const GENERATED = DS.generated_at;

// ---- time use (MoSPI's Time Use Survey, All India) -----------------------------------------------
export const SURVEYS = DS.time_use.surveys;
export const SURVEY_LATEST = SURVEYS[SURVEYS.length - 1];
export const ACTIVITIES = DS.time_use.activities; // code -> name: "3" a major division, "31" a division
export type TimeSector = "all" | "rural" | "urban";
/** Minutes a day an average person spends on each activity, counting those who did none of it. */
export function minutes(sex: "male" | "female" | "person", age = "15-59", sector: TimeSector = "all", survey = SURVEY_LATEST): Record<string, number | null> {
  const m = DS.time_use.minutes[[survey, age, sector, sex].join("|")];
  if (!m) throw new Error(`No time use figures for ${survey}, ${age}, ${sector}, ${sex}`);
  return m;
}

// ---- population (official projections based on the 2011 Census) ------------------------------------
export const AGES = DS.ages; // on 1 March of every fifth year, in thousands
export const AGE_YEARS = Object.keys(DS.ages.years);
export const BUILT = new Date().getFullYear(); // the year the site is built
/** The year of the projections nearest to that. */
export const NEAREST = AGE_YEARS.reduce((a, b) => (Math.abs(Number(b) - BUILT) < Math.abs(Number(a) - BUILT) ? b : a));
/** Share of people in the age groups from `from` up to and including `to`, in %. */
export function ageShare(year: string, from: string, to: string): number {
  const c = AGES.years[year].male.map((m, i) => m + AGES.years[year].female[i]);
  return (c.slice(AGES.groups.indexOf(from), AGES.groups.indexOf(to) + 1).reduce((a, b) => a + b, 0) / c.reduce((a, b) => a + b, 0)) * 100;
}
const BY_KEY = new Map(Object.entries(DS.states).map(([name, years]) => [stateKey(name), years]));
/** Projected population on 1 October of a year, in thousands; undefined outside 2011 to 2036 or for an unknown state. */
export const population = (state: string, year: string): number | undefined => BY_KEY.get(stateKey(state))?.[year];
export const INDIA_STATES = Object.keys(DS.states).filter((s) => s !== "All India");
