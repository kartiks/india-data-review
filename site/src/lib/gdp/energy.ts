// Read-only access to India's energy balance, ../gdp/data/energy.json (built and checked by the GDP pipeline).
import { readAreaJson } from "../area-data";
import type { EnergyYear } from "../explain/energy";

const DS = readAreaJson<{ generated_at: string; years: Record<string, EnergyYear> }>("gdp", "energy.json");
export const ENERGY = DS.years; // year -> supply and use of each fuel, in million tonnes of oil equivalent
export const ENERGY_YEARS = Object.keys(ENERGY);
/** The years followed to their users. Until 2014-15 MoSPI counts nearly all diesel under "non-specified" use, not where it is used, so
 *  those years cannot be set beside later ones. What is supplied is comparable in every year. */
export const FLOW_YEARS = ENERGY_YEARS.filter((y) => y >= "2015-16");
export const ENERGY_LATEST = ENERGY_YEARS[ENERGY_YEARS.length - 1];
