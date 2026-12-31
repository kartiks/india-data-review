// "Twelve years of prices at a glance" (components/explain/PriceStripes.astro): one coloured strip a month for each item.
import { gpct } from "../format";

/** Yearly price change, in the steps drawn. 2% to 6% is the band the RBI aims to keep overall inflation in. */
export const STEPS = [
  { below: 0, color: "var(--cool2)", label: "falling" },
  { below: 2, color: "var(--cool1)", label: "0 to 2%" },
  { below: 6, color: "var(--ok)", label: "2 to 6%" },
  { below: 10, color: "var(--hot1)", label: "6 to 10%" },
  { below: 20, color: "var(--hot2)", label: "10 to 20%" },
  { below: Infinity, color: "var(--hot3)", label: "over 20%" },
] as const;
/** The step of a change, as it is shown (one decimal): 2.0% and 6.0% are within the band. */
export function step(v: number): number {
  const r = Math.round(v * 10) / 10;
  return r < 0 ? 0 : r < 2 ? 1 : r <= 6 ? 2 : r <= 10 ? 3 : r <= 20 ? 4 : 5;
}

/** Neighbouring months of one step as one rectangle; months without a figure are left blank. */
export function stripeSvg(values: readonly (number | null)[]): string {
  const parts: string[] = [];
  for (let i = 0; i < values.length; ) {
    const v = values[i], s = v == null ? -1 : step(v);
    let j = i + 1;
    while (j < values.length && (values[j] == null ? -1 : step(values[j]!)) === s) j++;
    if (s >= 0) parts.push(`<rect x="${i}" width="${(j - i + (j < values.length ? 0.05 : 0)).toFixed(2).replace(/\.?0+$/, "")}" height="1" style="fill:${STEPS[s].color}"/>`);
    i = j;
  }
  return `<svg viewBox="0 0 ${values.length} 1" preserveAspectRatio="none" aria-hidden="true">${parts.join("")}</svg>`;
}

export interface StripeRow { name: string; values: (number | null)[]; gap: string } // gap: why the last months have no figure
/** What the readout says about one month of one item; `first` is the all-items row, to compare with. */
export function monthText(row: StripeRow, i: number, month: string, first: StripeRow, lastOld: number): string {
  const v = row.values[i], head = `**${row.name}, ${month}**`;
  if (v == null) return `${head}: ${i > lastOld ? row.gap : "no yearly change was published for this month."}`;
  const all = row === first || first.values[i] == null ? "" : ` All items: ${gpct(first.values[i]!)}.`;
  return `${head}: prices were ${v < 0 ? `${gpct(-v)} lower` : `${gpct(v)} higher`} than a year before${i > lastOld ? ", on the new index" : ""}.${all}`;
}
