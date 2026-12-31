// The script for components/explain/Children.astro.
import { MEASURES, childrenFinding, kinds, label, outOf, type Rates } from "../../lib/explain/children";
import { choices, packed, say } from "./controls";

interface Data { rounds: string[]; places: { name: string; rates: Record<string, Rates | undefined> }[] }

export function setupChildren(fig: HTMLElement) {
  const { rounds, places } = packed<Data>(fig), svgs = [...fig.querySelectorAll<SVGElement>("svg.who")], none = [...fig.querySelectorAll<HTMLElement>(".none")];
  const select = fig.querySelector("select")!, rows = [...fig.querySelectorAll(".key tbody tr")];
  const buttons = [...fig.querySelectorAll<HTMLButtonElement>("button[data-measure]")];
  let sector = "all", m = 0;
  const paint = () => {
    const place = places[select.selectedIndex], rates = rounds.map((r) => place.rates[`${r}|${sector}`]);
    const of100 = (i: number, k: number) => { const v = rates[i]?.[MEASURES[k].id]; return v === undefined ? null : outOf(v); };
    svgs.forEach((svg, i) => {
      const n = of100(i, m), of = kinds(n ?? 0);
      svg.querySelectorAll("path").forEach((p, k) => { p.setAttribute("class", `k${of[k]}`); });
      svg.classList.toggle("empty", n === null);
      svg.setAttribute("aria-label", n === null ? `${rounds[i]}: no figure` : label(n, m, rounds[i]));
      none[i].hidden = n !== null;
      rows.forEach((r, k) => { r.children[i + 1].textContent = String(of100(i, k) ?? "–"); });
    });
    buttons.forEach((b, i) => b.setAttribute("aria-pressed", String(i === m)));
    fig.querySelector(".readout")!.textContent = MEASURES[m].means;
    say(fig.querySelector(".finding")!, childrenFinding(m, rates, place.name, sector, rounds));
  };
  select.addEventListener("change", paint);
  choices(fig, "sector", (v) => { sector = v; paint(); });
  buttons.forEach((b, i) => b.addEventListener("click", () => { m = i; paint(); }));
  if (select.selectedIndex > 0) paint(); // restored by the browser
}
