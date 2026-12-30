// The script for components/explain/SizedMap.astro.
import { choices, packed, say } from "./controls";

interface Data { text: string[]; finding: Record<string, string>; spots: Record<string, [x: number, y: number, r: number, label: number][]> }

export function setupSizedMap(fig: HTMLElement) {
  const data = packed<Data>(fig), states = [...fig.querySelectorAll<SVGGElement>("g.state")], readout = fig.querySelector(".readout")!;
  const show = (g: SVGGElement) => {
    fig.querySelector("g.on")?.classList.remove("on");
    g.classList.add("on");
    say(readout, data.text[Number(g.dataset.i)]);
  };
  for (const g of states) {
    g.addEventListener("click", () => show(g));
    g.addEventListener("focus", () => show(g));
    g.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") show(g); });
  }
  choices(fig, "view", (view) => {
    fig.dataset.view = view;
    states.forEach((g, i) => {
      const [x, y, r, label] = data.spots[view][i], spot = g.querySelector<SVGCircleElement>(".spot")!, text = g.querySelector("text")!;
      // As attributes and as styles: browsers that know cx, cy and r in CSS move the circle, others jump
      for (const [k, v] of [["cx", x], ["cy", y], ["r", r]] as const) { spot.setAttribute(k, String(v)); spot.style.setProperty(k, `${v}px`); }
      g.setAttribute("tabindex", r ? "0" : "-1"); // nothing is drawn for a state without a figure
      text.setAttribute("x", String(x));
      text.setAttribute("y", String(y + 4));
      text.setAttribute("opacity", String(label));
    });
    say(fig.querySelector(".finding")!, data.finding[view]);
  });
}
