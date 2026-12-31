// The script for components/explain/EnergyFlow.astro.
import { energyFinding, energySvg, nodeText, type EnergyYear } from "../../lib/explain/energy";
import { draw, packed, say } from "./controls";

export function setupEnergy(fig: HTMLElement) {
  const { years } = packed<{ years: Record<string, EnergyYear> }>(fig), names = Object.keys(years);
  const slider = fig.querySelector<HTMLInputElement>("input[type=range]")!, flow = fig.querySelector(".flow")!, readout = fig.querySelector(".readout")!;
  const help = readout.textContent!;
  let open = "";
  const paint = () => {
    const name = names[Number(slider.value)], year = years[name];
    draw(flow, energySvg(year, open));
    fig.querySelector("output")!.textContent = name;
    slider.setAttribute("aria-valuetext", name);
    say(fig.querySelector(".finding")!, energyFinding(year, name));
    say(readout, open ? nodeText(year, open) : help);
  };
  const pick = (e: Event) => {
    const node = (e.target as Element).closest<SVGGElement>("[data-node]");
    if (!node) return;
    const id = node.dataset.node!;
    open = open === id ? "" : id;
    paint();
    flow.querySelector<SVGGElement>(`[data-node="${id}"]`)!.focus({ preventScroll: true }); // the bars were drawn again
  };
  slider.addEventListener("input", paint);
  flow.addEventListener("click", pick);
  flow.addEventListener("keydown", (e) => { if ((e as KeyboardEvent).key === "Enter" || (e as KeyboardEvent).key === " ") { e.preventDefault(); pick(e); } });
  if (slider.value !== slider.defaultValue) paint(); // restored by the browser
}
