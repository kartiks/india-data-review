// The script for components/explain/PriceStripes.astro.
import { monthText, type StripeRow } from "../../lib/explain/stripes";
import { packed, say } from "./controls";

const MOVES: Record<string, [months: number, items: number]> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
const within = (v: number, n: number) => Math.min(n - 1, Math.max(0, v));

export function setupStripes(fig: HTMLElement) {
  const { labels, rows, lastOld } = packed<{ labels: string[]; rows: StripeRow[]; lastOld: number }>(fig);
  const grid = fig.querySelector<HTMLElement>(".grid")!, strips = [...fig.querySelectorAll<HTMLElement>(".strip")], readout = fig.querySelector(".readout")!;
  const cursor = document.createElement("span");
  cursor.className = "cursor";
  let month = labels.length - 1, item = 0;
  const show = (m: number, i: number) => {
    if (m === month && i === item && cursor.isConnected) return;
    month = m; item = i;
    cursor.style.left = `${(m / labels.length) * 100}%`;
    cursor.style.width = `${100 / labels.length}%`;
    strips[i].append(cursor);
    say(readout, monthText(rows[i], m, labels[m], rows[0], lastOld));
  };
  const point = (e: PointerEvent) => {
    const box = strips[0].getBoundingClientRect();
    if (e.clientX < box.left - 4) return; // over the names
    let i = strips.findIndex((s) => e.clientY < s.getBoundingClientRect().bottom + 1);
    if (i < 0) i = strips.length - 1;
    show(within(Math.floor(((e.clientX - box.left) / box.width) * labels.length), labels.length), i);
  };
  grid.addEventListener("pointermove", point);
  grid.addEventListener("pointerdown", point);
  grid.addEventListener("keydown", (e) => {
    const move = MOVES[e.key];
    if (!move) return;
    e.preventDefault();
    show(within(month + move[0], labels.length), within(item + move[1], rows.length));
  });
}
