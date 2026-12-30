// "Where India's energy goes" (components/explain/EnergyFlow.astro): 100 units of energy followed from the fuels, through
// power plants and refineries, to the people who use them.
import { decimal } from "../format";
import { esc } from "./text";

type Fuels = Partial<Record<"coal" | "crude" | "oil" | "gas" | "nuclear" | "hydro" | "solar_wind" | "electricity", number>>;
/** One year of the energy balance, in million tonnes of oil equivalent. Flows and users without any are left out. */
export interface EnergyYear { provisional: boolean; supply: Partial<Record<string, Fuels>>; use: Partial<Record<string, Fuels>> }

export const SOURCES = [
  { id: "coal", label: "Coal", color: "var(--s3)", of: ["coal"] },
  { id: "oil", label: "Oil", color: "var(--s1)", of: ["crude", "oil"] },
  { id: "gas", label: "Gas", color: "var(--s6)", of: ["gas"] },
  { id: "clean", label: "Water, sun, wind, nuclear", color: "var(--s2)", of: ["hydro", "solar_wind", "nuclear"] },
] as const satisfies readonly { id: string; label: string; color: string; of: readonly (keyof Fuels)[] }[];
export const USES = [
  { id: "industry", label: "Industry" }, { id: "transport", label: "Transport" }, { id: "homes", label: "Homes" }, { id: "farming", label: "Farming" },
  { id: "services", label: "Shops, offices" }, { id: "other", label: "Other uses" }, { id: "materials", label: "Raw materials" }, { id: "lost", label: "Lost on the way" },
] as const;
const PLANTS = "plants", ELECTRICITY = "electricity";

export interface Link { from: string; to: string; kind: string; units: number } // kind: a source's id, electricity or lost
const sum = (fuels: Fuels | undefined, of: readonly (keyof Fuels)[]) => of.reduce((a, f) => a + (fuels?.[f] ?? 0), 0);

/** Million tonnes of oil equivalent of some fuels: all that was supplied, or one part of it. Exports are negative. */
export const supplied = (y: EnergyYear, of: readonly (keyof Fuels)[], flow = "supply") => sum(y.supply[flow], of);

/** The flows of a year, in units of which the supply of all fuels is 100. What reaches no user directly goes into power plants
 *  and refineries; what does not come out of them as electricity is lost, or used by the plants themselves. */
export function links(y: EnergyYear): Link[] {
  const supply = y.supply.supply, total = SOURCES.reduce((a, s) => a + sum(supply, s.of), 0), unit = (v: number) => (v / total) * 100;
  const out: Link[] = [];
  let into = 0, electricity = 0;
  for (const s of SOURCES) {
    let left = unit(sum(supply, s.of));
    for (const u of USES) {
      // Fuel sold to ships and aircraft going abroad counts as another use
      const v = unit(sum(y.use[u.id], s.of) + (u.id === "other" ? sum(y.supply.ships, s.of) + sum(y.supply.aircraft, s.of) : 0));
      if (v > 0) out.push({ from: s.id, to: u.id, kind: s.id, units: v });
      left -= v;
    }
    if (Math.abs(left) > 1e-9) out.push({ from: s.id, to: PLANTS, kind: s.id, units: left });
    into += left;
  }
  for (const u of USES) {
    const v = unit(y.use[u.id]?.electricity ?? 0);
    if (v > 0) out.push({ from: PLANTS, to: u.id, kind: ELECTRICITY, units: v });
    electricity += v;
  }
  out.push({ from: PLANTS, to: "lost", kind: "lost", units: into - electricity });
  return out;
}
const at = (ls: readonly Link[], end: "from" | "to", id: string) => ls.filter((l) => l[end] === id).reduce((a, l) => a + l.units, 0);

/** What a fuel puts into power plants and refineries. */
const into = (ls: readonly Link[], fuel: string) => at(ls.filter((l) => l.to === PLANTS), "from", fuel);

const W = 400, TOP = 18, SCALE = 3.5, GAP = 15, BAR = 9;
const X = { source: 0, plants: 164, use: 276 };
/** The chart: bars for fuels, plants and users, and a band for every flow. `open`: the bar picked out. */
export function energySvg(y: EnergyYear, open = ""): string {
  const ls = links(y), order = [...SOURCES.map((s) => s.id), PLANTS, ...USES.map((u) => u.id)] as string[];
  const column = (ids: readonly string[], end: "from" | "to", x: number, top: number) => {
    let at0 = top;
    return ids.map((id) => { const units = at(ls, end, id), n = { id, x, y: at0, h: units * SCALE, units }; at0 += n.h + GAP; return n; });
  };
  const sources = column(SOURCES.map((s) => s.id), "from", X.source, TOP + 26), users = column(USES.map((u) => u.id), "to", X.use, TOP);
  const height = Math.max(...users.map((n) => n.y + n.h)) + 8;
  const units = at(ls, "to", PLANTS), plants = { id: PLANTS, x: X.plants, y: (height - units * SCALE) * 0.72, h: units * SCALE, units };
  const node = new Map([...sources, plants, ...users].map((n) => [n.id, n]));
  const used = new Map<string, number>(); // how much of each bar's side is taken
  const slot = (key: string, start: number, h: number) => { const y0 = start + (used.get(key) ?? 0); used.set(key, (used.get(key) ?? 0) + h); return y0; };
  const color = (kind: string) => (kind === ELECTRICITY ? "var(--ink-2)" : kind === "lost" ? "var(--axis)" : SOURCES.find((s) => s.id === kind)!.color);
  const bands = [...ls].sort((a, b) => order.indexOf(a.from) - order.indexOf(b.from) || (a.to === PLANTS ? 1 : 0) - (b.to === PLANTS ? 1 : 0) || order.indexOf(a.to) - order.indexOf(b.to))
    .map((l) => {
      const a = node.get(l.from)!, b = node.get(l.to)!, h = l.units * SCALE;
      const y0 = slot(`${l.from}>`, a.y, h), y1 = slot(`>${l.to}`, b.y, h), xa = a.x + BAR, xb = b.x, xm = (xa + xb) / 2;
      const f = (v: number) => v.toFixed(1);
      const on = !open || l.from === open || l.to === open;
      return `<path class="band${on ? "" : " off"}" style="fill:${color(l.kind)}" d="M${xa} ${f(y0)}C${xm} ${f(y0)} ${xm} ${f(y1)} ${xb} ${f(y1)}V${f(y1 + h)}C${xm} ${f(y1 + h)} ${xm} ${f(y0 + h)} ${xa} ${f(y0 + h)}Z"/>`;
    });
  const label = (id: string) => SOURCES.find((s) => s.id === id)?.label ?? USES.find((u) => u.id === id)?.label ?? "Power plants, refineries";
  const bars = [...sources, plants, ...users].map((n) => {
    const text = n.id === PLANTS
      ? `<text x="${n.x + BAR / 2}" y="${(n.y - 22).toFixed(1)}" text-anchor="middle">Power plants,</text><text x="${n.x + BAR / 2}" y="${(n.y - 7).toFixed(1)}" text-anchor="middle">refineries <tspan>${whole(n.units)}</tspan></text>`
      : n.x === X.source
        ? `<text x="0" y="${(n.y - 4).toFixed(1)}">${esc(label(n.id))} <tspan>${whole(n.units)}</tspan></text>`
        : `<text x="${n.x + BAR + 6}" y="${(n.y + n.h / 2 + 4.5).toFixed(1)}">${esc(label(n.id))} <tspan>${whole(n.units)}</tspan></text>`;
    const wide = n.x === X.use ? W - X.use : 90, tall = Math.max(n.h, 14);
    return `<g class="node${n.id === open ? " on" : ""}" data-node="${n.id}" tabindex="0" role="button" aria-pressed="${n.id === open}" aria-label="${esc(`${label(n.id)}: ${whole(n.units)} of 100 units`)}">` +
      `<rect class="hit" x="${n.x - (n.id === PLANTS ? 40 : 0)}" y="${(n.y + n.h / 2 - tall / 2 - 2).toFixed(1)}" width="${wide}" height="${(tall + 4).toFixed(1)}"/>` +
      `<rect class="bar" x="${n.x}" y="${n.y.toFixed(1)}" width="${BAR}" height="${Math.max(n.h, 1).toFixed(1)}" style="fill:${color(SOURCES.some((s) => s.id === n.id) ? n.id : n.id === "lost" ? "lost" : ELECTRICITY)}"/>${text}</g>`;
  });
  return `<svg viewBox="0 0 ${W} ${Math.ceil(height)}" role="group" aria-label="Energy flows, in units of which all supply is 100">${bands.join("")}${bars.join("")}</svg>`;
}

const whole = (v: number) => (v < 0.5 ? "under 1" : String(Math.round(v)));
/** The sentence above the chart. */
export function energyFinding(y: EnergyYear, year: string): string {
  const ls = links(y), coal = at(ls, "from", "coal"), clean = at(ls, "from", "clean"), lost = at(ls, "to", "lost");
  // At least this much coal was lost, even if all electricity had come from coal
  const inCoal = into(ls, "coal") - (at(ls, "from", PLANTS) - lost) > lost / 2;
  return `Of every 100 units of energy India took in during ${year}, **${whole(lost)} never reached a user**${inCoal ? ", lost mainly where coal is burnt to make electricity" : ""}. ` +
    `Coal gave ${whole(coal)} of the 100, and water, sun, wind and nuclear power together ${whole(clean)}.`;
}
/** What the readout says about one bar. */
export function nodeText(y: EnergyYear, id: string): string {
  const ls = links(y), mt = (flow: string, of: readonly (keyof Fuels)[]) => decimal(Math.abs(supplied(y, of, flow)), 0);
  const list = (xs: readonly Link[], name: (l: Link) => string) => xs.filter((l) => l.units >= 0.05).sort((a, b) => b.units - a.units).map((l) => `${name(l)} ${whole(l.units)}`).join(", ");
  const kind = (l: Link) => (l.kind === ELECTRICITY ? "electricity" : l.kind === "clean" ? "water, sun, wind, nuclear" : l.kind);
  const source = SOURCES.find((s) => s.id === id), units = whole(at(ls, "to", id) || at(ls, "from", id));
  if (source) {
    const start = `**${source.label}**: ${units} of every 100 units.`, spent = whole(into(ls, id));
    if (id === "clean") return `${start} All of it made electricity: nuclear ${mt("supply", ["nuclear"])}, sun, wind and others ${mt("supply", ["solar_wind"])} and water ${mt("supply", ["hydro"])} million tonnes of oil equivalent.`;
    const origin = `India produced ${mt("production", source.of)} and imported ${mt("imports", source.of)} million tonnes of oil equivalent${id === "oil" ? `, and exported ${mt("exports", source.of)}` : ""}.`;
    return id === "oil" ? `${start} ${spent} of them were used up in refineries and power plants; the rest reached users as petrol, diesel and other products. ${origin}`
      : `${start} ${spent} of them went into power plants and other plants; the rest went straight to users. ${origin}`;
  }
  if (id === PLANTS) return `**Power plants, refineries**: ${units} units went in for good (${list(ls.filter((l) => l.to === id), kind)}), and ${whole(at(ls, "from", id) - at(ls, "to", "lost"))} came out as electricity. Oil that only passes through a refinery is not counted.`;
  if (id === "lost") return `**Lost on the way**: ${units} units, worked out as supply less use: heat from power plants, losses in wires, what plants and refineries use themselves, and any gap in the statistics.`;
  const more = id === "materials" ? " Gas made into things, mostly fertiliser, not burnt. Oil made into plastics is under industry, and bitumen for roads under other uses."
    : id === "other" ? " Uses that MoSPI does not place, bitumen for roads, and fuel for ships and aircraft going abroad." : "";
  return `**${USES.find((u) => u.id === id)!.label}**: ${units} of every 100 units (${list(ls.filter((l) => l.to === id), kind)}).${more}`;
}
