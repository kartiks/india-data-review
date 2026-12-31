// The script for components/explain/Twins.astro.
import { stripSvg, type Spot } from "../../lib/explain/twins";
import { draw, packed, say } from "./controls";

interface Data { spots: Spot[]; places: { name: string; gdp: number | null; twin: string; text: string }[] } // places: every state, then India

export function setupTwins(fig: HTMLElement) {
  const { spots, places } = packed<Data>(fig), india = places.length - 1;
  const strip = fig.querySelector(".strip-box")!, readout = fig.querySelector<HTMLElement>(".readout")!, back = fig.querySelector<HTMLButtonElement>(".back")!;
  const show = (i: number) => {
    const { name, gdp, twin, text } = places[i];
    fig.querySelector("g.on")?.classList.remove("on");
    fig.querySelector(`g.state[data-i="${i}"]`)?.classList.add("on");
    back.disabled = i === india;
    draw(strip, gdp == null ? "" : stripSvg(spots, { name, gdp }, twin)); // the box keeps its height
    say(readout, text);
  };
  for (const g of fig.querySelectorAll<SVGGElement>("g.state")) {
    const i = Number(g.dataset.i);
    g.addEventListener("click", () => show(i));
    g.addEventListener("focus", () => show(i));
    g.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") show(i); });
  }
  back.addEventListener("click", () => { readout.focus({ preventScroll: true }); show(india); }); // the button goes, so it cannot keep the focus
}
