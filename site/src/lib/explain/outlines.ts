// India's states as SVG outlines, for the maps in components/explain/ (SizedMap.astro and Twins.astro). Read when the site is built.
import fs from "node:fs";
import path from "node:path";
import { INDIA_STATES } from "../people/data";
import { stateKey } from "../states";
import { ringArea, ringCentre } from "./sized-map";

type Point = [number, number];
const geo = JSON.parse(fs.readFileSync(path.resolve(process.cwd(), "src", "data", "india-states.json"), "utf8")) as { states: { name: string; rings: Point[][] }[] };
export const W = 360, H = 410;
const PAD = 5, K = Math.cos((22 * Math.PI) / 180); // longitudes scaled for India's middle latitude, as in StateMap
const points = geo.states.flatMap((s) => s.rings.flat());
const span = (v: number[]) => [Math.min(...v), Math.max(...v)] as const;
const [x0, x1] = span(points.map((p) => p[0] * K)), [y0, y1] = span(points.map((p) => -p[1]));
const scale = Math.min((W - 2 * PAD) / (x1 - x0), (H - 2 * PAD) / (y1 - y0)), left = (W - scale * (x1 - x0)) / 2;
const place = ([x, y]: Point): Point => [left + (x * K - x0) * scale, PAD + (-y - y0) * scale];

/** Where a line of text fits best in a shape: a wide run inside it, over the height of the letters, near its middle. */
function widest(ring: readonly Point[]): { x: number; y: number; width: number } {
  const run = (y: number) => { // the widest stretch inside the shape at one height
    const cuts = ring.flatMap((p, i) => { const q = ring[(i + 1) % ring.length]; return p[1] > y !== q[1] > y ? [p[0] + ((y - p[1]) / (q[1] - p[1])) * (q[0] - p[0])] : []; }).sort((a, b) => a - b);
    let best: Point = [0, 0];
    for (let i = 0; i + 1 < cuts.length; i += 2) if (cuts[i + 1] - cuts[i] > best[1] - best[0]) best = [cuts[i], cuts[i + 1]];
    return best;
  };
  const [top, bottom] = span(ring.map((p) => p[1]));
  const middle = ringCentre(ring)[1], good = (width: number, y: number) => Math.min(width, 62) - Math.abs(y - middle) * 0.5; // 62: room for any name
  let best = { x: 0, y: middle, width: 0 };
  for (let y = top + 4; y <= bottom - 4; y += 1) {
    const rows = [run(y - 3.5), run(y), run(y + 3.5)], from = Math.max(...rows.map((r) => r[0])), to = Math.min(...rows.map((r) => r[1]));
    if (good(to - from, y) > good(best.width, best.y)) best = { x: (from + to) / 2, y, width: to - from };
  }
  return best;
}

/** Each state: its key, the site's name for it, the centre of its largest piece, where a name fits in it (`room`), its true land area (in no unit) and its outline. */
export const OUTLINES = geo.states.map((s) => {
  const rings = s.rings.map((r) => r.map(place)), size = (r: Point[]) => Math.abs(ringArea(r));
  const largest = rings.reduce((a, b) => (size(b) > size(a) ? b : a));
  const land = s.rings.reduce((a, r) => a + size(r.map(([x, y]): Point => [x, Math.sin((y * Math.PI) / 180)])), 0); // true areas: the drawing makes northern states a little too wide
  const d = rings.filter((r) => size(r) > 0.35 || r === largest).map((r) => "M" + r.map((p) => p.map((v) => v.toFixed(1)).join(" ")).join("L") + "Z").join("");
  return { key: stateKey(s.name), name: INDIA_STATES.find((x) => stateKey(x) === stateKey(s.name)) ?? s.name, centre: ringCentre(largest), room: widest(largest), land, d };
});
