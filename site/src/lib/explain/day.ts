// "Where the 24 hours go" (components/explain/DayDials.astro): the average day of women and men as two dials.
import { esc, hoursMinutes } from "./text";

/** MoSPI's divisions of activities, grouped into eight. "9" is self-care, which includes "91", sleep. The first three are
 *  the ones the chart is about, in colour; the rest in quiet tones, light next to dark. */
export const SLICES = [
  { label: "Unpaid housework and care", color: "var(--s5)", of: ["3", "4"] },
  { label: "Work in a job, farm or business, commuting", color: "var(--s1)", of: ["1"] },
  { label: "Growing or making things for home, volunteering", color: "var(--s3)", of: ["2", "5"] },
  { label: "Learning", color: "var(--rest3)", of: ["6"] },
  { label: "Friends, community, religion", color: "var(--rest1)", of: ["7"] },
  { label: "Leisure, TV, phone, sport", color: "var(--rest4)", of: ["8"] },
  { label: "Eating, washing, self-care", color: "var(--rest2)", of: ["9"], less: ["91"] },
  { label: "Sleep", color: "var(--rest5)", of: ["91"] },
] as const satisfies readonly { label: string; color: string; of: readonly string[]; less?: readonly string[] }[];

/** Minutes of each slice, from minutes by activity code. */
export function day(minutes: Record<string, number | null>): number[] {
  const sum = (codes: readonly string[]) => codes.reduce((a, c) => a + (minutes[c] ?? 0), 0);
  return SLICES.map((s) => sum(s.of) - sum("less" in s ? s.less : []));
}

const FULL = 1440;
const at = (r: number, minute: number) => {
  const a = (minute / FULL) * 2 * Math.PI;
  return `${(100 + r * Math.sin(a)).toFixed(2)} ${(100 - r * Math.cos(a)).toFixed(2)}`;
};
const ring = (a: number, b: number, inner: number, outer: number) => {
  const far = b - a > FULL / 2 ? 1 : 0;
  return `M${at(outer, a)}A${outer} ${outer} 0 ${far} 1 ${at(outer, b)}L${at(inner, b)}A${inner} ${inner} 0 ${far} 0 ${at(inner, a)}Z`;
};
/** A dial: 24 marks and one slice for each part of the day, from the top. */
export function dialSvg(slices: readonly number[], who: string): string {
  const total = slices.reduce((a, b) => a + b, 0) || 1; // rounded figures can add up to a minute or two more or less than a day
  const marks = Array.from({ length: 24 }, (_, h) => `<path class="${h % 6 ? "hour" : "hour six"}" d="M${at(h % 6 ? 96.5 : 95, h * 60)}L${at(99.5, h * 60)}"/>`);
  let a = 0;
  const arcs = slices.map((m, i) => {
    const b = a + (m / total) * FULL;
    const path = m > 0 ? `<path class="slice" d="${ring(a, b, 57, 92)}" style="fill:${SLICES[i].color}"/>` : "";
    a = b;
    return path;
  });
  const label = `${who}, average day. ${SLICES.map((s, i) => `${s.label}: ${hoursMinutes(slices[i])}`).join("; ")}`;
  return `<svg class="dial" viewBox="0 0 200 200" role="img" aria-label="${esc(label)}">${marks.join("")}${arcs.join("")}` +
    `<text class="big" x="100" y="95">${hoursMinutes(slices[0])}</text><text x="100" y="111">unpaid housework</text><text x="100" y="124">and care</text></svg>`;
}

export const AGE_WORDS: Record<string, [women: string, men: string]> = {
  "15-59": ["Women aged 15 to 59", "men"], "60+": ["Women aged 60 and over", "men"], "6+": ["Women and girls aged 6 and over", "men and boys"],
};
/** The sentence above the dials. */
export function dayFinding(women: readonly number[], men: readonly number[], survey: string, latest: string, age: string, sector: string): string {
  const [w, m] = AGE_WORDS[age], days = Math.round(((women[0] - men[0]) * 365) / FULL);
  const where = sector === "rural" ? " in villages" : sector === "urban" ? " in towns" : "";
  return `${w}${where} ${survey === latest ? "do" : "did"} **${hoursMinutes(women[0])} of unpaid housework and care a day**, against ${hoursMinutes(men[0])} for ${m}. ` +
    `Over a year, the gap comes to ${days} full days and nights.`;
}
