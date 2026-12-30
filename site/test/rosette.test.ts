// @vitest-environment happy-dom
// The home page's rosette: its geometry (src/lib/rosette.ts) and its readout (src/scripts/rosette.ts).
import { describe, expect, it } from "vitest";
import { PER_POINT, RINGS, SIZE, ZERO_R, at, dataPath, ringPaths, smooth } from "../src/lib/rosette";
import { indexAt, setupRosette } from "../src/scripts/rosette";

const VALUES = [2.9, 5, -5.7, 9.6];

describe("rosette geometry", () => {
  it("passes through every year's value exactly", () => {
    VALUES.forEach((v, i) => expect(smooth(VALUES, i)).toBe(v));
  });
  it("puts zero on the ring, growth outside it and a fall inside it, clockwise from the top", () => {
    const r = ([x, y]: [number, number]) => Math.hypot(x - SIZE / 2, y - SIZE / 2);
    expect(r(at(0.3, 0))).toBeCloseTo(ZERO_R);
    expect(r(at(0.3, 2))).toBeCloseTo(ZERO_R + 2 * PER_POINT);
    expect(r(at(0.3, -2))).toBeCloseTo(ZERO_R - 2 * PER_POINT);
    expect(at(0, 0)[1]).toBeCloseTo(SIZE / 2 - ZERO_R);
    expect(at(0.25, 0)[0]).toBeCloseTo(SIZE / 2 + ZERO_R);
  });
  it("draws a data line with a corner at every year's own point", () => {
    const [start, rest] = dataPath(VALUES).slice(1).split("l");
    let [x, y] = start.split(" ").map(Number);
    const corners = [`${x} ${y}`];
    const steps = (rest.match(/-?\d+/g) ?? []).map(Number);
    for (let i = 0; i < steps.length; i += 2) corners.push(`${(x += steps[i])} ${(y += steps[i + 1])}`);
    VALUES.forEach((v, i) => expect(corners).toContain(at(i / VALUES.length, v).map((c) => Math.round(c * 10)).join(" ")));
  });
  it("draws one data line that starts at the first value, and the fine lines inside it", () => {
    const [x, y] = at(0, VALUES[0]).map((c) => Math.round(c * 10));
    expect(dataPath(VALUES).startsWith(`M${x} ${y}l`)).toBe(true);
    expect(ringPaths(VALUES)).toHaveLength(RINGS);
    expect(ringPaths(VALUES).join("")).not.toMatch(/NaN|Infinity/);
  });
});

describe("setupRosette", () => {
  it("finds the year under a point", () => {
    expect([[0, -1], [1, 0], [0, 1], [-1, 0], [-0.01, -1]].map(([x, y]) => indexAt(x, y, 4))).toEqual([0, 1, 2, 3, 0]);
  });
  it("reads out years with the arrow keys, going round the ends", () => {
    const data = { base: "old base", years: ["a", "b", "c"], text: ["1%", "2%", "3%"], at: [[1, 1], [2, 2], [3, 3]] };
    document.body.innerHTML = `<figure><svg><g class="spoke" visibility="hidden"><line></line><circle></circle></g></svg>
      <span class="read"></span><script type="application/json" class="rosette-data">${JSON.stringify(data)}</script></figure>`;
    const fig = document.querySelector<HTMLElement>("figure")!, svg = fig.querySelector("svg")!;
    setupRosette(fig);
    const press = (key: string) => { svg.dispatchEvent(new KeyboardEvent("keydown", { key })); return fig.querySelector(".read")!.textContent; };
    expect(press("ArrowRight")).toBe("a: 1% real GDP growth (old base)");
    expect(press("ArrowLeft")).toBe("c: 3% real GDP growth (old base)");
    expect(press("ArrowRight")).toBe("a: 1% real GDP growth (old base)");
    expect(fig.querySelector(".spoke")!.getAttribute("visibility")).toBe("visible");
  });
});
