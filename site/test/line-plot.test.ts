import { describe, expect, it } from "vitest";
import { lineGeometry, linePlotSvg, plotTicks } from "../src/lib/line-plot";
import { SIZES } from "../src/lib/chart";
import { axisPct, pct } from "../src/lib/format";

const xl = SIZES.find((s) => s.name === "xl")!;
const sm = SIZES.find((s) => s.name === "sm")!;
const endLabels = (svg: string) => [...svg.matchAll(/class="end-label">([^<]*)</g)].map((m) => m[1]);
const line = (values: (number | null)[]) => ({ name: "Gross saving", color: "var(--s1)", values });

describe("linePlotSvg end label", () => {
  it("formats the last value as the chart's values, not with the axis format", () => {
    const svg = linePlotSvg(xl, ["2023-24", "2024-25"], [line([29.5, 30.7379704282000022])], axisPct, "Saving", { endLabel: true, valueFormat: (v) => pct(v) });
    expect(endLabels(svg)).toEqual([pct(30.7379704282000022)]);
    expect(svg).not.toContain("30.7379704282");
  });
  it("labels the last year with a value, skipping trailing gaps", () => {
    const svg = linePlotSvg(xl, ["a", "b", "c"], [line([1, 2.25, null])], axisPct, "x", { endLabel: true, valueFormat: (v) => v.toFixed(1) });
    expect(endLabels(svg)).toEqual(["2.3"]);
  });
  it("falls back to the axis format, and draws no end label with two lines or where a size has no room", () => {
    expect(endLabels(linePlotSvg(xl, ["a", "b"], [line([1, 2])], axisPct, "x", { endLabel: true }))).toEqual(["2%"]);
    expect(endLabels(linePlotSvg(xl, ["a", "b"], [line([1, 2]), line([3, 4])], axisPct, "x", { endLabel: true }))).toEqual([]);
    expect(endLabels(linePlotSvg(sm, ["a", "b"], [line([1, 2])], axisPct, "x", { endLabel: true }))).toEqual([]);
  });
});

describe("annotation labels", () => {
  const years = Array.from({ length: 20 }, (_, i) => String(2000 + i));
  const l = line(years.map((_, i) => i % 7));
  it("sit in rows of their own above the plot, however many share a stretch of it", () => {
    for (const sz of SIZES) {
      const annotations = [{ year: "2009", label: "1991 crisis" }, { year: "2010", label: "Global crisis" }, { year: "2011", label: "COVID-19" }];
      const g = lineGeometry(sz, years, [l], plotTicks([l]), { annotations });
      const plain = lineGeometry(sz, years, [l], plotTicks([l]));
      expect(new Set(g.notes.map((n) => n.ty)).size).toBeGreaterThan(1);
      for (const n of g.notes) expect(n.ty + sz.font).toBeLessThanOrEqual(g.top);
      // no rule runs through a label
      for (const n of g.notes) for (const m of g.notes) {
        if (m !== n && g.xs[n.i] > m.x0 && g.xs[n.i] < m.x1) expect(n.ruleTop).toBeGreaterThan(m.ty);
      }
      // the plot keeps its height: the drawing grows instead
      expect(g.height - g.top).toBe(plain.height - plain.top);
      expect([plain.top, plain.height]).toEqual([sz.top, sz.height]);
    }
  });
});

describe("hatched area", () => {
  it("fills under the first line only, one shape per stretch without gaps, down to zero", () => {
    const svg = linePlotSvg(xl, ["a", "b", "c", "d"], [line([1, 2, null, 3]), line([4, 4, 4, 4])], axisPct, "x", { areaFill: "url(#h)" });
    const areas = [...svg.matchAll(/class="area" d="([^"]*)" fill="url\(#h\)"/g)].map((m) => m[1]);
    expect(areas).toHaveLength(2);
    const l = line([1, 2, null, 3]), other = line([4, 4, 4, 4]);
    const { xs, y } = lineGeometry(xl, ["a", "b", "c", "d"], [l, other], plotTicks([l, other]));
    expect(areas[0]).toBe(`M${xs[0].toFixed(1)},${y(1).toFixed(1)}L${xs[1].toFixed(1)},${y(2).toFixed(1)}L${xs[1].toFixed(1)},${y(0).toFixed(1)}L${xs[0].toFixed(1)},${y(0).toFixed(1)}Z`);
    expect(linePlotSvg(xl, ["a", "b"], [line([1, 2])], axisPct, "x")).not.toContain('class="area"');
  });
});
