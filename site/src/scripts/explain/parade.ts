// The script for components/explain/SpendingParade.astro.
import { amount, paradeFinding, paradeHtml, type ParadePlace } from "../../lib/explain/parade";
import { rupees } from "../../lib/format";
import { draw, packed, say } from "./controls";

export function setupParade(fig: HTMLElement) {
  const { places, top } = packed<{ places: ParadePlace[]; top: number }>(fig);
  const spend = fig.querySelector<HTMLInputElement>(".spend")!, size = fig.querySelector<HTMLSelectElement>(".size")!;
  const paint = () => {
    const total = amount(spend.value), each = total && total / Number(size.value);
    for (const p of places) draw(fig.querySelector(`[data-place="${p.id}"]`)!, paradeHtml(p.classes, top, each && each / p.prices));
    say(fig.querySelector(".finding")!, each ? paradeFinding(places, each) : "Type what your household spends in a month, in rupees.");
  };
  spend.addEventListener("input", paint);
  spend.addEventListener("change", () => { const v = amount(spend.value); if (v) spend.value = rupees(v); });
  size.addEventListener("change", paint);
  if (spend.value !== spend.defaultValue || !size.options[size.selectedIndex].defaultSelected) paint(); // restored by the browser
}
