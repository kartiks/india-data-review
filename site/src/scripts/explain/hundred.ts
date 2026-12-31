// The script for components/explain/Hundred.astro.
import { describe, hundredFinding, people } from "../../lib/explain/hundred";
import { choices, packed, say } from "./controls";

interface Place { name: string; counts: Record<string, [women: number[], men: number[]] | null> }

export function setupHundred(fig: HTMLElement) {
  const places = packed<Place[]>(fig), svgs = [...fig.querySelectorAll<SVGElement>("svg.who")];
  const select = fig.querySelector("select")!, rows = [...fig.querySelectorAll(".key tbody tr")];
  let sector = "all";
  const paint = () => {
    const place = places[select.selectedIndex], both = place.counts[sector], finding = fig.querySelector(".finding")!;
    svgs.forEach((svg, g) => {
      const kinds = both ? people(both[g]) : [];
      svg.querySelectorAll("path").forEach((p, i) => { p.setAttribute("class", `k${kinds[i] ?? 5}`); });
      svg.classList.toggle("empty", !both);
      svg.setAttribute("aria-label", both ? `100 ${g ? "men" : "women"}. ${describe(both[g])}` : "No figures");
      rows.forEach((r, k) => { r.children[g + 1].textContent = both ? String(both[g][k]) : "–"; });
    });
    say(finding, both ? hundredFinding(both[0], both[1], place.name, sector) : `MoSPI publishes no figures for ${sector === "all" ? "" : sector === "rural" ? "the villages of " : "the towns of "}${place.name}.`);
  };
  select.addEventListener("change", paint);
  choices(fig, "sector", (v) => { sector = v; paint(); });
  if (select.selectedIndex > 0) paint(); // the browser may restore the place when the reader comes back
  // Tap a kind of work to pick it out; tap it again for everyone
  const kinds = [...fig.querySelectorAll<HTMLButtonElement>("button[data-kind]")];
  for (const b of kinds) {
    b.addEventListener("click", () => {
      const on = b.getAttribute("aria-pressed") !== "true";
      kinds.forEach((x) => x.setAttribute("aria-pressed", String(on && x === b)));
      if (on) fig.dataset.only = b.dataset.kind!; else delete fig.dataset.only;
    });
  }
}
