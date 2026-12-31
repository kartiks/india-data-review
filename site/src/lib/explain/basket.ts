// "Your own inflation rate" (components/explain/Basket.astro): each block is as wide as its share of spending and as tall
// as its price rise, so its area is what it adds to inflation. The reader changes how much they spend on each.
import { gpct } from "../format";
import { niceTicks } from "../chart";
import { esc } from "./text";

/** A division of the index: MoSPI's weight, and its index and yearly change in the month shown. */
export interface Item { name: string; short: string; weight: number; index: number; change: number }

/** What the average household now spends on an item, in no particular unit: its weight is a share of spending in the base
 *  year, so it is moved to a year ago with the item's own index. Weighted by this, the average of the price rises is
 *  exactly the rise of MoSPI's index, for the average basket and for the reader's. */
const lastYear = (i: Item) => (i.weight * i.index) / (1 + i.change / 100);

export interface Block { item: Item; at: number; share: number; adds: number }
/** The blocks, dearest first: `share` of spending in % (and `at`, where it starts), and the points it adds to the rate.
 *  `times`: how much of each item the reader buys, compared with the average household. */
export function blocks(items: readonly Item[], times: readonly number[]): { rate: number; blocks: Block[] } {
  const cost = items.map((i, n) => lastYear(i) * times[n]);
  const total = cost.reduce((a, b) => a + b, 0);
  let at = 0;
  const out = items.map((item, n) => ({ item, share: total ? (cost[n] / total) * 100 : 0 }))
    .sort((a, b) => b.item.change - a.item.change)
    .map(({ item, share }) => { const b = { item, at, share, adds: (share / 100) * item.change }; at += share; return b; });
  return { rate: out.reduce((a, b) => a + b.adds, 0), blocks: out };
}

/** The height of the figure over a block, in % of the chart's 300px (styles/explain.css). */
const FIGURE = 7;
/** The chart: one button per block, over ruled lines; heights and widths in %, so it fits any screen. */
export function basketHtml(items: readonly Item[], times: readonly number[], official: number, open = ""): string {
  const { rate, blocks: bs } = blocks(items, times);
  const changes = items.map((i) => i.change);
  const ticks = niceTicks(Math.min(0, ...changes), Math.max(1, ...changes) * 1.06, 4);
  const lo = ticks[0], span = ticks[ticks.length - 1] - lo;
  const y = (v: number) => ((v - lo) / span) * 100;
  const f = (v: number) => v.toFixed(2);
  /** Where a block's figure stands: on top of the block, or on the dashed line where that would run through it. */
  const figureAt = (top: number) => { const line = y(rate); return line > top - 1 && line < top + FIGURE ? line : top; };
  const lines = ticks.map((t) => `<i class="rule${t === 0 ? " zero" : ""}" style="bottom:${f(y(t))}%"><span>${gpct(t, 0)}</span></i>`);
  const parts = bs.filter((b) => b.share > 0).map((b) => {
    const { item } = b, bottom = y(Math.min(0, item.change)), height = y(Math.max(0, item.change)) - bottom;
    return `<button type="button" class="block${item.change > official ? " hot" : ""}${item.name === open ? " on" : ""}" data-item="${esc(item.name)}" aria-pressed="${item.name === open}" ` +
      `style="left:${f(b.at)}%;width:${f(b.share)}%" aria-label="${esc(`${item.short}: ${gpct(b.share)} of spending, prices ${change(item.change)}`)}">` +
      `<span class="fill" style="bottom:${f(bottom)}%;height:${f(height)}%"><em>${esc(item.short)}</em></span><b style="bottom:${f(figureAt(bottom + height))}%">${gpct(item.change)}</b></button>`;
  });
  return `${lines.join("")}<div class="blocks">${parts.join("")}</div>` +
    `<i class="mine" style="bottom:${f(y(rate))}%"><span>${times.every((t) => t === 1) ? "average" : "yours"} ${gpct(rate)}</span></i>`;
}

const change = (v: number) => (v < 0 ? `down ${gpct(-v)}` : `up ${gpct(v)}`);
export const blockText = (b: Block, rate: number) =>
  `**${b.item.short}**: ₹${b.share.toFixed(1)} of every ₹100 spent. Prices are ${change(b.item.change)} in a year, which ${b.adds < 0 ? "takes" : "adds"} ${Math.abs(b.adds).toFixed(2)} points ${b.adds < 0 ? "off" : "to"} the total of ${gpct(rate, 2)}.`;

/** The sentence above the chart. */
export function basketFinding(items: readonly Item[], times: readonly number[], official: number, month: string): string {
  const { rate, blocks: bs } = blocks(items, times);
  const most = [...bs].sort((a, b) => b.adds - a.adds)[0], off = rate - official, shown = Math.round(rate * 10);
  const moved = shown === 0 ? "were **unchanged**" : `${shown < 0 ? "fell" : "rose"} **${gpct(Math.abs(rate))}**`;
  const against = Math.abs(off) < 0.05 ? "the same as the official rate" : `${Math.abs(off).toFixed(1)} points ${off > 0 ? "above" : "below"} the official rate`;
  return `Prices ${moved} in the year to ${month} for this basket, ${against}.` +
    (shown > 0 && most.adds >= 0.05 ? ` ${most.item.short} added the most: ${most.adds.toFixed(1)} points of it.` : "");
}
