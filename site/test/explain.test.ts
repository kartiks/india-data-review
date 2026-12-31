// The charts that explain (src/lib/explain/): their arithmetic, checked against figures worked out by hand and against
// the publishers' own totals, and the sentences that change with the reader's choices.
import { describe, expect, it } from "vitest";
import { ageFinding, groupOf, pyramidHtml, younger, type AgeData } from "../src/lib/explain/ages";
import { basketFinding, basketHtml, blockText, blocks, type Item } from "../src/lib/explain/basket";
import { coinRows, coinsFinding, coinsWidth, perPersonPerDay } from "../src/lib/explain/coins";
import * as D from "../src/lib/explain/data";
import { childrenFinding, kinds, outOf } from "../src/lib/explain/children";
import { SOURCES, USES, energyFinding, energySvg, links, nodeText, type EnergyYear } from "../src/lib/explain/energy";
import { SLICES, day, dayFinding, dialSvg } from "../src/lib/explain/day";
import { KINDS, hundredFinding, hundredSvg, outOf100, people } from "../src/lib/explain/hundred";
import { amount, classBounds, paradeFinding, paradeHtml, paradeTop, rank, rankText } from "../src/lib/explain/parade";
import { STATE_CODES, ringArea, ringCentre, share, sizedFinding, spread, type SizedState } from "../src/lib/explain/sized-map";
import { STEPS, monthText, step, stripeSvg } from "../src/lib/explain/stripes";
import { hoursMinutes, rich, wholeParts } from "../src/lib/explain/text";
import { dollars, stripSvg, swarm, twinOf, twinText, twinsFinding, xOf } from "../src/lib/explain/twins";
import * as B from "../src/lib/budget/data";
import { goesTo } from "../src/lib/budget/views";
import { ENERGY, FLOW_YEARS } from "../src/lib/gdp/energy";
import { LATEST as STATES_YEAR } from "../src/lib/gdp/states";
import { INDIA, OTHERS, WORLD_YEARS, passed, poorerThan, worldYear, type Country } from "../src/lib/gdp/world";
import * as J from "../src/lib/jobs-prices/data";
import * as P from "../src/lib/people/data";
import { stateKey } from "../src/lib/states";

const sum = (xs: readonly number[]) => xs.reduce((a, b) => a + b, 0);

describe("text", () => {
  it("escapes everything but its own bold marks", () => {
    expect(rich('**A & B** <i>"x"</i>')).toBe("<strong>A &amp; B</strong> &lt;i&gt;&quot;x&quot;&lt;/i&gt;");
  });
  it("rounds to whole parts that add up", () => {
    expect(wholeParts([1, 1, 1])).toEqual([34, 33, 33]);
    expect(wholeParts([0.4, 0.4, 99.2])).toEqual([1, 0, 99]);
    expect(wholeParts([0, 0])).toEqual([0, 0]);
  });
  it("says minutes as people do", () => {
    expect([42, 60, 341].map(hoursMinutes)).toEqual(["42 min", "1 h", "5 h 41 min"]);
  });
});

describe("100 women and 100 men", () => {
  it("splits workers by type of work and keeps the rest", () => {
    // 60 of 100 work; 5 more look for work
    expect(outOf100({ lfpr: 65, wpr: 60, own: 50, helper: 10, regular: 30, casual: 10 })).toEqual([18, 30, 6, 6, 5, 35]);
    expect(sum(outOf100({ lfpr: 40, wpr: 40.1, own: 25, helper: 25, regular: 25, casual: 25 }))).toBe(100); // participation rounded under the worker ratio
  });
  it("has 100 people for every place that has figures, and for all India", () => {
    for (const place of D.HUNDRED_PLACES) {
      for (const sector of ["all", "rural", "urban"] as const) {
        for (const sex of ["female", "male"] as const) {
          const n = D.hundred(place, sector, sex);
          if (place === "All India") expect(n).not.toBeNull();
          if (!n) continue; // MoSPI leaves out a few small places in some years
          expect(n, `${place}, ${sector}, ${sex}`).toHaveLength(KINDS.length);
          expect(sum(n)).toBe(100);
          expect(Math.min(...n)).toBeGreaterThanOrEqual(0);
        }
      }
    }
  });
  it("draws one figure a person, and says who is never counted", () => {
    const n = [7, 14, 11, 7, 1, 60];
    expect(people(n)).toHaveLength(100);
    expect(hundredSvg(n, "women").match(/<path class="k5"/g)).toHaveLength(60);
    expect(hundredFinding(n, [20, 33, 7, 17, 2, 21], "Kerala", "urban")).toBe(
      "Of 100 town women in Kerala, **60 neither work nor look for work**, so the unemployment rate never counts them. Among men it is 21. 39 women and 77 men have work, and 7 of those women have a salaried job.");
  });
});

describe("your own inflation", () => {
  it("gives MoSPI's own rate for the average basket, for every kind of place", () => {
    for (const sector of ["all", "rural", "urban"] as const) {
      const { items, official } = D.basket(sector);
      const { rate, blocks: bs } = blocks(items, items.map(() => 1));
      expect(Math.abs(rate - official), sector).toBeLessThan(0.02);
      expect(sum(bs.map((b) => b.share))).toBeCloseTo(100, 6);
    }
  });
  const items: Item[] = [
    { name: "1", short: "Food", weight: 50, index: 110, change: 10 }, { name: "2", short: "Rent & power", weight: 50, index: 100, change: 0 },
  ];
  it("follows the reader's spending", () => {
    expect(blocks(items, [1, 1]).rate).toBeCloseTo(5, 6); // both cost 50 a year ago
    expect(blocks(items, [1, 0]).rate).toBeCloseTo(10, 6);
    expect(blocks(items, [3, 1]).blocks.map((b) => [b.item.name, b.at, b.share])).toEqual([["1", 0, 75], ["2", 75, 25]]);
    expect(basketFinding(items, [3, 1], 5, "Nov 2026")).toBe(
      "Prices rose **7.5%** in the year to Nov 2026 for this basket, 2.5 points above the official rate. Food added the most: 7.5 points of it.");
    expect(blockText(blocks(items, [3, 1]).blocks[0], 7.5)).toBe("**Food**: ₹75.0 of every ₹100 spent. Prices are up 10.0% in a year, which adds 7.50 points to the total of 7.50%.");
  });
  it("says when prices fell or stood still, and names no cause then", () => {
    const fall = [{ ...items[0], change: -5 }, items[1]];
    expect(basketFinding(fall, [1, 0], 2, "Nov 2026")).toBe("Prices fell **5.0%** in the year to Nov 2026 for this basket, 7.0 points below the official rate.");
    expect(basketFinding(fall, [0, 1], 0, "Nov 2026")).toBe("Prices were **unchanged** in the year to Nov 2026 for this basket, the same as the official rate.");
    expect(blockText(blocks(fall, [1, 0]).blocks[1], -5)).toContain("down 5.0% in a year, which takes 5.00 points off the total of −5.0");
  });
  it("draws falling prices below the zero line, leaves out what is not bought, and escapes names", () => {
    const html = basketHtml([{ ...items[0], change: -5 }, items[1]], [1, 1], 1);
    const [, bottom, height] = /bottom:([\d.]+)%;height:([\d.]+)%"><em>[^<]*<\/em><\/span><b style="[^"]*">−5.0%/.exec(html)!;
    const zero = Number(/rule zero" style="bottom:([\d.]+)%/.exec(html)![1]);
    expect(Number(bottom) + Number(height)).toBeCloseTo(zero, 1);
    expect(html).toContain("Rent &amp; power");
    expect(basketHtml(items, [1, 0], 5)).not.toContain('data-item="2"');
  });
  it("keeps the dashed line from running through a block's figure", () => {
    for (const s of ["all", "rural", "urban"] as const) {
      const { items, official } = D.basket(s);
      // the average basket, each item nearly left out in turn, and a price that falls
      const falling = items.map((i, n) => (n === 2 ? { ...i, change: -3 } : i));
      for (const [list, times] of [[items, items.map(() => 1)], [falling, items.map(() => 1)], ...items.map((_, k) => [items, items.map((_, n) => (n === k ? 0.1 : 1))] as const)] as const) {
        const html = basketHtml(list, times, official);
        const line = Number(/class="mine" style="bottom:([\d.]+)%/.exec(html)![1]);
        const figures = [...html.matchAll(/class="fill" style="bottom:([\d.]+)%;height:([\d.]+)%">.*?<b style="bottom:([\d.]+)%"/g)].map((m) => m.slice(1).map(Number));
        expect(figures).toHaveLength(items.length);
        for (const [bottom, height, at] of figures) {
          expect(line <= at || line >= at + 6.98).toBe(true);
          if (at !== line) expect(at).toBeCloseTo(bottom + height, 1); // otherwise it stands on its block
        }
      }
    }
  });
});

describe("the 24 hours", () => {
  it("covers the whole day, once, in every survey, age, area and sex", () => {
    for (const y of P.SURVEYS) for (const a of ["15-59", "60+", "6+"]) for (const s of ["all", "rural", "urban"] as const) for (const g of ["male", "female"] as const) {
      const d = day(P.minutes(g, a, s, y));
      expect(Math.abs(sum(d) - 1440), `${y} ${a} ${s} ${g}`).toBeLessThanOrEqual(4);
      expect(Math.min(...d)).toBeGreaterThanOrEqual(0);
    }
    expect(() => P.minutes("male", "0-5")).toThrow("No time use figures");
  });
  it("draws a slice for each part and the gap in days", () => {
    const women = [341, 86, 25, 46, 126, 129, 153, 534], men = [42, 360, 20, 55, 125, 148, 166, 524];
    expect(dialSvg(women, "Women").match(/class="slice"/g)).toHaveLength(SLICES.length);
    expect(dayFinding(women, men, "2024", "2024", "15-59", "rural")).toBe(
      "Women aged 15 to 59 in villages do **5 h 41 min of unpaid housework and care a day**, against 42 min for men. Over a year, the gap comes to 76 full days and nights.");
  });
});

describe("the Budget in coins", () => {
  it("divides by people and days", () => {
    expect(perPersonPerDay(36500, 1e6)).toBeCloseTo(1, 9); // ₹36,500 crore over 100 crore people is ₹365 a year
  });
  it("adds up to the budget and the states' share", () => {
    const y = B.LATEST_YEAR, kind = B.yearKind(y), parts = goesTo(y, kind, 14)!, n = P.population("All India", y.slice(0, 4))!;
    const rows = coinRows(parts, n), total = B.headline(y, "total_expenditure", kind)!.value + parts.find((p) => p.id === "states")!.value;
    expect(sum(rows.map((r) => r.rupees)) / perPersonPerDay(total, n)).toBeCloseTo(1, 2);
    expect(rows.filter((r) => r.debt).map((r) => r.id)).toEqual(["interest"]);
    expect(rows.map((r) => r.label).join()).not.toContain("Ministry of");
    expect(coinsFinding(rows, "to", y, true)).toContain("a day for each person** in India");
  });
  it("cuts the last coin", () => {
    expect(coinsWidth(2)).toBe(40);
    expect(coinsWidth(2.5)).toBe(50);
    expect(coinsWidth(0.02)).toBe(0);
  });
});

describe("your place by age", () => {
  const flat: AgeData = { groups: P.AGES.groups, years: { "2026": { male: Array(17).fill(10), female: Array(17).fill(10) }, "2036": { male: Array(17).fill(10), female: Array(17).fill(10) } } };
  it("counts people below an age, spreading a group evenly", () => {
    expect(younger(flat, "2026", 10)).toBeCloseTo((2 / 17) * 100, 9);
    expect(younger(flat, "2026", 12.5)).toBeCloseTo((2.5 / 17) * 100, 9);
    expect(younger(flat, "2026", 80)).toBeUndefined(); // the last group is open
    expect([0, 4, 5, 79, 80, 101].map((a) => groupOf(flat, a))).toEqual([0, 0, 1, 15, 16, 16]);
  });
  it("speaks of the past, the present and the future", () => {
    expect(ageFinding(P.AGES, "2011", 2015, 2026)).toContain("before you were born");
    expect(ageFinding(P.AGES, "2016", 1985, 2026)).toContain("you were about 31");
    expect(ageFinding(P.AGES, "2036", 1985, 2026)).toMatch(/^In 2036 you will be about 51\. [^.]+\.\*\*$/);
    expect(ageFinding(P.AGES, "2026", 1940, 2026)).toContain("aged 80 or more");
  });
  it("marks the reader's group and those younger", () => {
    const html = pyramidHtml(P.AGES, "2026", 12);
    expect(html.match(/class="younger"/g)).toHaveLength(2);
    expect(html).toContain('<li class="you"><span class="side m">');
    expect(html.startsWith("<li>")).toBe(true); // the oldest first
  });
});

describe("population", () => {
  it("shares out the ages", () => {
    expect(P.ageShare("2026", "0-4", "80+")).toBeCloseTo(100, 9);
    expect(P.AGE_YEARS).toContain(P.NEAREST);
  });
});

describe("price stripes", () => {
  it("puts a change in the step its printed figure is in", () => {
    expect([-0.1, 0, 1.94, 2, 6, 6.04, 6.1, 10, 20, 20.1].map(step)).toEqual([0, 1, 1, 2, 2, 2, 3, 3, 4, 5]);
    expect(STEPS).toHaveLength(6);
  });
  it("joins months of one step and leaves gaps blank", () => {
    expect(stripeSvg([3, 4, null, 12]).match(/<rect[^>]+>/g)).toEqual([
      '<rect x="0" width="2.05" height="1" style="fill:var(--ok)"/>', '<rect x="3" width="1" height="1" style="fill:var(--hot2)"/>']);
  });
  it("has every item to the end of the old series, and after it those the new index has too", () => {
    const { months, rows, lastOld } = D.stripes();
    expect(months[lastOld]).toBe(J.CPI_LAST);
    expect(rows).toHaveLength(17);
    for (const r of rows) {
      expect(r.values).toHaveLength(months.length);
      expect(r.values.slice(0, lastOld + 1).filter((v) => v == null).length, r.name).toBeLessThanOrEqual(2);
    }
    expect(rows.filter((r) => r.values[months.length - 1] != null).map((r) => r.name)).toEqual(["All items", "All food", "Clothes and shoes", "Health", "Education"]);
    expect(rows.find((r) => r.name === "Health")!.values.at(-1)).toBe(J.cpi24Rows("divisions").find((r) => r.name === "Health")!.inflation[2]);
    expect(monthText(rows[2], months.length - 1, "Nov 2026", rows[0], lastOld)).toContain("not shown, because the new index groups items differently");
    expect(monthText({ name: "Pulses", values: [-3], gap: "" }, 0, "Jan 2014", { name: "All items", values: [8.6], gap: "" }, 0)).toBe(
      "**Pulses, Jan 2014**: prices were 3.0% lower than a year before. All items: 8.6%.");
    expect(monthText(rows[0], months.length - 1, "Nov 2026", rows[0], lastOld)).toMatch(/than a year before, on the new index\.$/);
  });
});

describe("your household's place", () => {
  const classes = [{ from: 0, to: 50, average: 100 }, { from: 50, to: 100, average: 400 }];
  it("reads between the averages of two classes, and stops beyond the last", () => {
    expect(rank(classes, 100)).toEqual({ share: 25, beyond: "" });
    expect(rank(classes, 200).share).toBeCloseTo(50, 9); // half way, at a steady rate of increase
    expect([50, 200, 400].map((v) => rankText(rank(classes, v)))).toEqual(["fewer than 25", "about 50", "more than 75"]);
  });
  it("uses the survey's 12 classes, whose average is the survey's own, and prices since then", () => {
    for (const p of D.spendingPlaces()) {
      const mpce = J.hcesValue({ indicator: "mpce", year: J.HCES_LATEST, state: "All India", sector: p.id === "rural" ? "Rural" : "Urban", imputation_type: J.NOT_IMPUTED })!;
      expect(p.classes).toHaveLength(12);
      expect(sum(p.survey.map((c) => (c.average * (c.to - c.from)) / 100)) / mpce).toBeCloseTo(1, 2);
      expect(p.prices).toBeGreaterThan(1);
      expect(p.prices).toBeLessThan(2);
      expect(p.classes[0].average).toBe(Math.round(p.survey[0].average * p.prices));
    }
  });
  it("draws 20 columns and the reader's line", () => {
    const top = paradeTop([classes]), html = paradeHtml(classes, top, 200);
    expect(html.match(/class="column[" ]/g)).toHaveLength(20);
    expect(html.match(/class="column less"/g)).toHaveLength(10);
    expect(paradeHtml(classes, top, null)).not.toContain('class="mine"');
    expect(html).toContain('class="mine"');
    expect(paradeHtml(classes, top, top * 2)).toContain('class="mine over" style="bottom:100.00%"');
  });
  it("understands an amount as people type it", () => {
    expect(["₹40,000", " 40000 ", "0", "", "abc", "1.5"].map(amount)).toEqual([40000, 40000, null, null, null, 1.5]);
    expect(classBounds("95-100")).toEqual([95, 100]);
    expect(() => classBounds("All")).toThrow();
    expect(paradeFinding(D.spendingPlaces(), 1)).toContain("**Fewer than 3 in 100 people in villages** and **fewer than 3 in 100 in towns**");
  });
});

describe("India by people", () => {
  it("measures outlines", () => {
    const square = [[0, 0], [2, 0], [2, 2], [0, 2]] as const;
    expect(ringArea(square)).toBe(4);
    expect(ringCentre(square)).toEqual([1, 1]);
  });
  it("spreads circles so that none overlap, all inside, with areas in proportion", () => {
    const homes = [[50, 50], [52, 50], [50, 53], [0, 0]] as const;
    const s = spread(homes, [4, 1, 1, 0], 3000, 100, 100);
    for (let i = 0; i < 3; i++) {
      expect(Math.min(s[i].x - s[i].r, s[i].y - s[i].r, 100 - s[i].x - s[i].r, 100 - s[i].y - s[i].r)).toBeGreaterThanOrEqual(0);
      for (let j = i + 1; j < 3; j++) expect(Math.hypot(s[i].x - s[j].x, s[i].y - s[j].y)).toBeGreaterThan(s[i].r + s[j].r - 0.2);
    }
    expect(s[0].r / s[1].r).toBeCloseTo(2, 1);
    expect(s[3].r).toBe(0);
  });
  it("has a code and a population for every state", () => {
    expect(P.INDIA_STATES).toHaveLength(36);
    for (const s of P.INDIA_STATES) { expect(STATE_CODES[stateKey(s)], s).toMatch(/^[A-Z]{2}$/); expect(D.stateFacts(s).people).toBeGreaterThan(0); }
    expect(new Set(Object.values(STATE_CODES)).size).toBe(36);
    expect(sum(P.INDIA_STATES.map((s) => D.stateFacts(s).people)) / P.population("All India", STATES_YEAR.slice(0, 4))!).toBeCloseTo(1, 3);
    expect(D.indiaIncome()).toBeGreaterThan(D.indiaIncome("2011-12"));
  });
  it("finds the sentence in the figures", () => {
    const s = (name: string, people: number, economy: number | null, land: number, income: number | null): SizedState => ({ key: name, name, people, economy, land, income });
    const states = [s("Big", 10000, 10, 80, 50), s("Poor", 60000, 30, 10, 20), s("Rich", 30000, 60, 10, 200), s("Tiny", 5, null, 0, 1)];
    expect(share(states, states[1], "people")).toBeCloseTo(60, 1);
    expect(sizedFinding(states, "land", 100)).toBe("The usual map gives size to land. Big is the largest state, with 80% of the land but 10% of the people.");
    expect(sizedFinding(states, "people", 100)).toContain("**70 in 100 Indians live in states where income per person is below the All India figure.** Poor and Big, the two large states");
    expect(sizedFinding(states, "economy", 100)).toBe("By size of economy, Rich leads with 60%. Poor and Big shrink: 70% of the people, 40% of the economy.");
  });
});

describe("where energy goes", () => {
  // 100 of supply: 60 coal, 30 oil, 10 water. Coal: 20 to industry, 40 to power plants, which give 15 of electricity.
  const y: EnergyYear = { provisional: false,
    supply: { production: { coal: 60, crude: 5, hydro: 10 }, imports: { crude: 25 }, aircraft: { oil: 2 }, supply: { coal: 60, crude: 35, oil: -5, hydro: 10 } },
    use: { industry: { coal: 20, electricity: 5 }, transport: { oil: 24 }, homes: { electricity: 10 }, other: { oil: 1 } } };
  const flow = (from: string, to: string) => links(y).find((l) => l.from === from && l.to === to)?.units;
  it("follows every unit, and works out what is lost", () => {
    expect([flow("coal", "industry"), flow("coal", "plants"), flow("oil", "transport"), flow("oil", "other"), flow("oil", "plants"), flow("clean", "plants")]).toEqual([20, 40, 24, 3, 3, 10]);
    expect([flow("plants", "industry"), flow("plants", "homes"), flow("plants", "lost")]).toEqual([5, 10, 38]);
    expect(energyFinding(y, "2020-21")).toBe("Of every 100 units of energy India took in during 2020-21, **38 never reached a user**, lost mainly where coal is burnt to make electricity. Coal gave 60 of the 100, and water, sun, wind and nuclear power together 10.");
  });
  it("blames coal only when coal must account for most of the loss", () => {
    const gas = { ...y, supply: { ...y.supply, supply: { gas: 60, crude: 30, hydro: 10 } }, use: { ...y.use, industry: { gas: 20, electricity: 5 }, transport: { oil: 24 }, other: { oil: 1 } } };
    expect(energyFinding({ ...gas, supply: { ...gas.supply, supply: { ...gas.supply.supply, coal: 1 } } }, "2020-21")).not.toContain("lost mainly");
  });
  it("says what a bar holds", () => {
    expect(nodeText(y, "industry")).toBe("**Industry**: 25 of every 100 units (coal 20, electricity 5).");
    expect(nodeText(y, "oil")).toBe("**Oil**: 30 of every 100 units. 3 of them were used up in refineries and power plants; the rest reached users as petrol, diesel and other products. India produced 5 and imported 25 million tonnes of oil equivalent, and exported 0.");
    expect(nodeText(y, "plants")).toBe("**Power plants, refineries**: 53 units went in for good (coal 40, water, sun, wind, nuclear 10, oil 3), and 15 came out as electricity. Oil that only passes through a refinery is not counted.");
  });
  it("draws a bar for every fuel and user, and fades what is not picked", () => {
    const svg = energySvg(y, "homes");
    expect(svg.match(/data-node=/g)).toHaveLength(SOURCES.length + 1 + USES.length);
    expect(svg.match(/class="band"/g)).toHaveLength(1);
    expect(svg).not.toMatch(/NaN|undefined|Infinity/);
  });
  it.each(FLOW_YEARS)("adds up in %s: what comes in goes somewhere, and no flow runs backwards", (year) => {
    const ls = links(ENERGY[year]), of = (end: "from" | "to", ids: readonly string[]) => sum(ls.filter((l) => ids.includes(l[end])).map((l) => l.units));
    expect(of("from", SOURCES.map((s) => s.id))).toBeCloseTo(100, 6);
    expect(of("to", USES.map((u) => u.id))).toBeCloseTo(100, 6);
    expect(Math.min(...ls.map((l) => l.units))).toBeGreaterThanOrEqual(0);
  });
});

describe("100 children", () => {
  const years = ["2015-16", "2019-21", "2023-24"], say = (m: number, place: string, sector: string, year = CHILD) => childrenFinding(m, year(place, sector), place, sector, years);
  const CHILD = (place: string, sector: string) => P.ROUNDS.map((r) => P.CHILDREN[place][`${r}|${sector}`]);
  it("rounds as the Health Ministry does", () => {
    expect([35.47, 35.44, 32.11, 19.26, 22.45].map(outOf)).toEqual([36, 35, 32, 19, 23]);
    expect(kinds(3).filter((k) => k === 0)).toHaveLength(3);
  });
  it("compares the newest survey that has the figure with the one before", () => {
    expect(say(0, "All India", "all")).toBe("Of 100 children under five, **29 were too short for their age** in 2023-24, down from 36 in 2019-21.");
    expect(say(3, "All India", "all")).toBe("Of 100 children aged 6 months to under five years, **67 were anaemic** in 2019-21, up from 58 in 2015-16.");
    expect(say(1, "Kerala", "rural")).toBe("Of 100 children under five in the villages of Kerala, **16 were too thin for their height** in 2019-21, the same as in 2015-16.");
    expect(say(0, "Ladakh", "all")).toContain("No earlier survey has a figure to compare.");
    expect(say(0, "Chandigarh", "rural")).toBe("The survey gives no figure for the villages of Chandigarh.");
  });
  it("offers places as they now stand", () => {
    expect(P.CHILD_PLACES[0]).toBe("All India");
    expect(P.CHILD_PLACES).toHaveLength(37);
    expect(P.CHILD_PLACES).not.toContain("Daman & Diu");
  });
});

describe("which country your state is like", () => {
  const nations = [{ name: "Low", gdp: 2000, people: 30 }, { name: "Mid", gdp: 5000, people: 1000 }, { name: "Near", gdp: 5500, people: 10 }, { name: "High", gdp: 40000, people: 200 }];
  it("finds the nearest country by ratio, and its neighbours", () => {
    const t = twinOf(5200, nations);
    expect([t.twin.name, t.below?.name, t.above?.name]).toEqual(["Mid", "Low", "Near"]);
    expect(twinOf(15000, nations).twin.name).toBe("High"); // 2.7 times apart both ways: nearer to High than to Near by ratio
    const top = twinOf(90000, nations);
    expect([top.twin.name, top.below?.name, top.above]).toEqual(["High", "Near", null]);
  });
  it("places circles by income without letting them touch", () => {
    const spots = swarm(nations);
    expect(spots[0].name).toBe("Mid"); // the largest is placed first, on the middle line
    for (const [i, a] of spots.entries()) {
      expect(a.x).toBeCloseTo(xOf(a.gdp), 1);
      for (const b of spots.slice(i + 1)) expect(Math.hypot(a.x - b.x, a.y - b.y)).toBeGreaterThan(a.r + b.r);
    }
  });
  it("fills the poorer countries and rings the nearest", () => {
    const svg = stripSvg(swarm(nations), { name: "A & B", gdp: 5200 }, "Mid");
    expect(svg.match(/<circle class="under/g)).toHaveLength(2);
    expect(svg.match(/<circle class="over/g)).toHaveLength(2);
    expect(svg).toContain('class="under twin"');
    expect(svg).toContain(">A &amp; B</text>");
  });
  it("says it in a sentence", () => {
    expect(dollars(9456)).toBe("$9,500");
    expect(twinText("Goa", 15000, twinOf(5200, nations), 10000, 41.4, "2024-25")).toBe("**Goa: $15,000 a person in 2024-25, 1.5 times India's figure.** The nearest country of a crore people or more is **Mid** ($5,000), with Low just below and Near just above. Outside India, 41 in 100 people live in countries poorer than this.");
    expect(twinText("Bihar", 3000, twinOf(90000, nations), 10000, 0.2, "2024-25")).toContain("30% of India's figure.** The nearest country of a crore people or more is **High** ($40,000), with Near just below. Outside India, fewer than 1 in 100");
    expect(twinText("India", 10000, twinOf(5200, nations), 10000, 30, "2024-25")).toContain("**India: $10,000 a person in 2024-25.**");
    const state = (name: string, people: number, gdp: number | null, twin: string | null) => ({ name, people, gdp, twin });
    expect(twinsFinding([state("Tiny", 500, 90000, "High"), state("Poor", 90000, 3000, "Low"), state("Rich", 20000, 20000, "Near"), state("None", 90000, null, null)], "Mid", "2024-25"))
      .toBe("**By what each produced per person in 2024-25, Poor is like Low and Rich like Near.** India as a whole is near Mid.");
  });
  it("counts people in poorer countries, and the year a country passed a level for good", () => {
    const c = (gdp: Record<string, number>, people = 10): Country => ({ name: "", gdp_per_person: gdp, people: { "1990": people, "1991": people, "1992": people } });
    expect(poorerThan(150, "1990", [c({ "1990": 100 }, 30), c({ "1990": 200 }, 10), c({ "1991": 100 }, 99)])).toBe(75); // the last has no figure for 1990
    const years = ["1990", "1991", "1992"];
    expect(passed(c({ "1990": 1, "1991": 5, "1992": 6 }), 5, years)).toBe("1991");
    expect(passed(c({ "1990": 9, "1991": 1, "1992": 6 }), 5, years)).toBe("1992"); // it fell below and came back
    expect(passed(c({ "1990": 9, "1992": 6 }), 5, years)).toBeNull();
    expect(passed(c({ "1990": 9, "1992": 4 }), 5, years)).toBeUndefined();
  });
  it("puts India's own figure between those of its states", () => {
    const { india, state } = D.amongCountries(), of = (s: string) => state(s)!;
    expect(india).toBe(INDIA.gdp_per_person[worldYear(D.TWINS_YEAR)]);
    expect(of("Bihar")).toBeLessThan(india * 0.6);
    expect(of("Goa")).toBeGreaterThan(india * 1.5);
    expect(state("Lakshadweep")).toBeNull();
    expect(OTHERS.length).toBeGreaterThan(180);
    expect(WORLD_YEARS[0]).toBe("1990");
  });
});
