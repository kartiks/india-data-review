// The script for components/explain/Coins.astro.
import { choices } from "./controls";

export function setupCoins(fig: HTMLElement) {
  choices(fig, "side", (v) => fig.querySelectorAll<HTMLElement>("[data-side]").forEach((el) => { el.hidden = el.dataset.side !== v; }));
}
