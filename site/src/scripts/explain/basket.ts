// The script for components/explain/Basket.astro.
import { basketFinding, basketHtml, blockText, blocks, type Item } from "../../lib/explain/basket";
import { gpct } from "../../lib/format";
import { choices, draw, packed, say } from "./controls";

const PLACES: Record<string, string> = { all: "All India", rural: "villages", urban: "towns" };

export function setupBasket(fig: HTMLElement) {
  const { month, data } = packed<{ month: string; data: Record<string, { items: Item[]; official: number }> }>(fig);
  const $ = (s: string) => fig.querySelector<HTMLElement>(s)!;
  const sliders = [...fig.querySelectorAll<HTMLInputElement>("input[data-item]")], stage = $(".stage"), readout = $(".readout");
  const help = readout.textContent!;
  let sector = "all", open = "";
  const paint = () => {
    const { items, official } = data[sector];
    const times = sliders.map((s) => Number(s.value));
    const spent = times.some((t) => t > 0) ? times : times.map(() => 1); // every slider at nothing: no basket, so the average
    const { rate, blocks: bs } = blocks(items, spent), of = new Map(bs.map((b) => [b.item.name, b]));
    if (open && !of.get(open)!.share) open = "";
    draw(stage, basketHtml(items, spent, official, open));
    say($(".finding"), basketFinding(items, spent, official, month));
    $(".rate").textContent = gpct(rate);
    $(".official").textContent = gpct(official);
    $(".place").textContent = PLACES[sector];
    sliders.forEach((s, n) => {
      const text = `₹${of.get(items[n].name)!.share.toFixed(0)} of ₹100`;
      s.parentElement!.querySelector("output")!.textContent = text;
      s.setAttribute("aria-valuetext", text);
    });
    if (open) say(readout, blockText(of.get(open)!, rate)); else readout.textContent = help;
  };
  sliders.forEach((s) => s.addEventListener("input", paint));
  choices(fig, "sector", (v) => { sector = v; paint(); });
  $(".reset").addEventListener("click", () => { sliders.forEach((s) => { s.value = "1"; }); open = ""; paint(); });
  stage.addEventListener("click", (e) => {
    const block = (e.target as Element).closest<HTMLElement>(".block");
    if (!block) return;
    const name = block.dataset.item!;
    open = open === name ? "" : name;
    paint();
    stage.querySelector<HTMLElement>(`[data-item="${name}"]`)?.focus({ preventScroll: true }); // the blocks were drawn again
  });
  if (sliders.some((s) => s.value !== "1")) paint(); // the browser may restore the sliders when the reader comes back
}
