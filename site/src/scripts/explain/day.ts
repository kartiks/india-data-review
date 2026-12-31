// The script for components/explain/DayDials.astro.
import { dayFinding, dialSvg } from "../../lib/explain/day";
import { hoursMinutes } from "../../lib/explain/text";
import { choices, draw, packed, say } from "./controls";

export function setupDay(fig: HTMLElement) {
  const { latest, days } = packed<{ latest: string; days: Record<string, [women: number[], men: number[]]> }>(fig);
  const dials = [...fig.querySelectorAll(".dial-box")], rows = [...fig.querySelectorAll(".key tbody tr")];
  const now = { age: "15-59", sector: "all", year: latest };
  const paint = () => {
    const [women, men] = days[`${now.year}|${now.age}|${now.sector}`];
    draw(dials[0], dialSvg(women, "Women"));
    draw(dials[1], dialSvg(men, "Men"));
    rows.forEach((r, i) => { r.children[1].textContent = hoursMinutes(women[i]); r.children[2].textContent = hoursMinutes(men[i]); });
    say(fig.querySelector(".finding")!, dayFinding(women, men, now.year, latest, now.age, now.sector));
  };
  for (const k of ["age", "sector", "year"] as const) choices(fig, k, (v) => { now[k] = v; paint(); });
}
