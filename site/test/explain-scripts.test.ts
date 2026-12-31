// @vitest-environment happy-dom
// The scripts behind the charts in components/explain/, on markup shaped like the components'.
import { afterEach, describe, expect, it } from "vitest";
import { setupAges } from "../src/scripts/explain/ages";
import { setupBasket } from "../src/scripts/explain/basket";
import { setupChildren } from "../src/scripts/explain/children";
import { setupCoins } from "../src/scripts/explain/coins";
import { setupDay } from "../src/scripts/explain/day";
import { setupEnergy } from "../src/scripts/explain/energy";
import { setupHundred } from "../src/scripts/explain/hundred";
import { setupParade } from "../src/scripts/explain/parade";
import { setupSizedMap } from "../src/scripts/explain/sized-map";
import { setupStripes } from "../src/scripts/explain/stripes";
import { setupTwins } from "../src/scripts/explain/twins";
import { SLICES, dialSvg } from "../src/lib/explain/day";
import { MEASURES } from "../src/lib/explain/children";
import { energySvg, type EnergyYear } from "../src/lib/explain/energy";
import { KINDS, figuresSvg, hundredSvg } from "../src/lib/explain/hundred";
import { basketHtml } from "../src/lib/explain/basket";
import { swarm } from "../src/lib/explain/twins";
import { pyramidHtml } from "../src/lib/explain/ages";

const choices = (name: string, ids: string[]) =>
  `<div data-choices="${name}">${ids.map((id, i) => `<button data-value="${id}" aria-pressed="${i === 0}"></button>`).join("")}</div>`;
function figure(inner: string, data: unknown, setup: (fig: HTMLElement) => void): HTMLElement {
  document.body.innerHTML = `<figure class="explain"><p class="finding"></p>${inner}<p class="readout">Help.</p><script type="application/json" class="explain-data">${JSON.stringify(data)}</script></figure>`;
  const fig = document.querySelector<HTMLElement>("figure")!;
  setup(fig);
  return fig;
}
const $ = <T extends Element = HTMLElement>(fig: Element, s: string) => fig.querySelector<T>(s)!;
const press = (fig: Element, name: string, id: string) => $(fig, `[data-choices="${name}"] [data-value="${id}"]`).click();
const fire = (el: Element, type: string, init: Record<string, unknown> = {}) => el.dispatchEvent(Object.assign(new Event(type, { bubbles: true, cancelable: true }), init));
afterEach(() => { document.body.innerHTML = ""; });

describe("100 people", () => {
  const all = [10, 10, 10, 10, 10, 50], other = [90, 0, 0, 0, 0, 10];
  const make = () => figure(
    `<select><option>All India</option><option>Goa</option></select>${choices("sector", ["all", "rural"])}${hundredSvg(all, "women")}${hundredSvg(all, "men")}
     <table class="key"><tbody>${KINDS.map((_, i) => `<tr><td><button data-kind="${i}" aria-pressed="false"></button></td><td></td><td></td></tr>`).join("")}</tbody></table>`,
    [{ name: "All India", counts: { all: [all, all], rural: [all, all] } }, { name: "Goa", counts: { all: [other, all], rural: null } }], setupHundred);
  it("changes the place, and says when there are no figures", () => {
    const fig = make(), select = $<HTMLSelectElement>(fig, "select");
    select.selectedIndex = 1;
    fire(select, "change");
    expect(fig.querySelectorAll("svg.who")[0].querySelectorAll(".k0")).toHaveLength(90);
    expect($(fig, "tbody tr").textContent).toBe("9010");
    expect($(fig, ".finding").textContent).toContain("Of 100 women in Goa, 10 neither work");
    expect(fig.querySelector(".who.empty")).toBeNull();
    press(fig, "sector", "rural");
    expect(fig.querySelectorAll(".who.empty")).toHaveLength(2);
    expect($(fig, ".finding").textContent).toBe("MoSPI publishes no figures for the villages of Goa.");
    expect($(fig, "tbody tr").textContent).toBe("––");
    expect(fig.querySelectorAll(".who .k5")).toHaveLength(200);
  });
  it("picks out one kind of work, and lets go of it", () => {
    const fig = make(), kind = $(fig, '[data-kind="3"]');
    kind.click();
    expect([fig.dataset.only, kind.getAttribute("aria-pressed")]).toEqual(["3", "true"]);
    kind.click();
    expect([fig.dataset.only, kind.getAttribute("aria-pressed")]).toEqual([undefined, "false"]);
  });
});

describe("own inflation", () => {
  const items = [{ name: "01", short: "Food", weight: 50, index: 110, change: 10 }, { name: "02", short: "Rent", weight: 50, index: 100, change: 0 }];
  const make = () => figure(
    `${choices("sector", ["all", "rural"])}<button class="reset"></button><strong class="rate"></strong><strong class="official"></strong><span class="place"></span>
     <div class="stage">${basketHtml(items, [1, 1], 5)}</div>${items.map((_, i) => `<label><output></output><input type="range" min="0" max="4" step="0.1" value="1" data-item="${i}"></label>`).join("")}`,
    { month: "Nov 2026", data: { all: { items, official: 5 }, rural: { items, official: 6 } } }, setupBasket);
  const slide = (fig: Element, i: number, v: string) => { const s = $<HTMLInputElement>(fig, `input[data-item="${i}"]`); s.value = v; fire(s, "input"); };
  it("follows the sliders and goes back to the average", () => {
    const fig = make();
    slide(fig, 0, "3");
    expect($(fig, ".rate").textContent).toBe("7.5%");
    expect($(fig, "output").textContent).toBe("₹75 of ₹100");
    press(fig, "sector", "rural");
    expect([$(fig, ".official").textContent, $(fig, ".place").textContent]).toEqual(["6.0%", "villages"]);
    $(fig, ".reset").click();
    expect($(fig, ".rate").textContent).toBe("5.0%");
    slide(fig, 0, "0");
    slide(fig, 1, "0"); // nothing bought at all: the average again
    expect($(fig, ".rate").textContent).toBe("5.0%");
  });
  it("reads a block out, until it is tapped again or no longer bought", () => {
    const fig = make();
    $(fig, '.block[data-item="01"]').click();
    expect($(fig, ".readout").textContent).toContain("Food: ₹50.0 of every ₹100 spent");
    expect($(fig, ".block.on").dataset.item).toBe("01");
    $(fig, '.block[data-item="01"]').click();
    expect($(fig, ".readout").textContent).toBe("Help.");
    $(fig, '.block[data-item="01"]').click();
    slide(fig, 0, "0");
    expect($(fig, ".readout").textContent).toBe("Help.");
  });
});

describe("the other charts", () => {
  it("changes the dials", () => {
    const day = (first: number) => [first, ...Array(7).fill((1440 - first) / 7)];
    const days = { "2024|15-59|all": [day(341), day(42)], "2019|15-59|all": [day(100), day(40)], "2019|60+|all": [day(200), day(50)] };
    const fig = figure(`${choices("age", ["15-59", "60+"])}${choices("sector", ["all"])}${choices("year", ["2024", "2019"])}
      <div class="dial-box">${dialSvg(day(341), "Women")}</div><div class="dial-box"></div>
      <table class="key"><tbody>${SLICES.map(() => "<tr><td></td><td></td><td></td></tr>").join("")}</tbody></table>`, { latest: "2024", days }, setupDay);
    press(fig, "year", "2019");
    press(fig, "age", "60+");
    expect($(fig, ".dial-box .big").textContent).toBe("3 h 20 min");
    expect($(fig, "tbody tr").textContent).toBe("3 h 20 min50 min");
    expect($(fig, ".finding").textContent).toContain("Women aged 60 and over did 3 h 20 min");
  });
  it("switches the side of the budget", () => {
    document.body.innerHTML = `<figure>${choices("side", ["to", "from"])}<div data-side="to"></div><div data-side="from" hidden></div></figure>`;
    const fig = $(document.body, "figure");
    setupCoins(fig);
    press(fig, "side", "from");
    expect([...fig.querySelectorAll<HTMLElement>("[data-side]")].map((e) => e.hidden)).toEqual([true, false]);
    expect($(fig, '[data-value="from"]').getAttribute("aria-pressed")).toBe("true");
  });
  it("follows the reader's age", () => {
    const groups = ["0-4", "5-9", "10-14", "80+"], ages = { groups, years: { "2016": { male: [5, 5, 5, 5], female: [5, 5, 5, 5] }, "2026": { male: [1, 2, 3, 4], female: [4, 3, 2, 10] } } };
    const fig = figure(`<output></output><input type="range" min="1930" max="2025" value="2014">${choices("year", ["2016", "2026"])}<ol class="pyramid">${pyramidHtml(ages, "2016", 2)}</ol>`,
      { ages, year: "2016", now: 2026 }, setupAges);
    press(fig, "year", "2026");
    const rows = [...fig.querySelectorAll<HTMLElement>(".pyramid li")];
    expect(rows.map((r) => r.className)).toEqual(["", "you", "younger", "younger"]);
    expect($(rows[0], ".f .bar-in").style.width).toBe("100%");
    const slider = $<HTMLInputElement>(fig, "input");
    slider.value = "1930";
    fire(slider, "input");
    expect($(fig, "output").textContent).toBe("1930");
    expect(rows[0].className).toBe("you");
  });
  it("reads a month out with the arrow keys", () => {
    const rows = [{ name: "All items", values: [1, 2], gap: "" }, { name: "Eggs", values: [-4, null], gap: "no match." }];
    const fig = figure(`<div class="grid"><div class="strip"></div><div class="strip"></div></div>`, { labels: ["Jan 2014", "Feb 2014"], rows, lastOld: 0 }, setupStripes);
    const key = (k: string) => fire($(fig, ".grid"), "keydown", { key: k });
    key("ArrowDown");
    expect($(fig, ".readout").textContent).toBe("Eggs, Feb 2014: no match.");
    key("ArrowLeft");
    key("ArrowLeft"); // stops at the first month
    expect($(fig, ".readout").textContent).toBe("Eggs, Jan 2014: prices were 4.0% lower than a year before. All items: 1.0%.");
    expect($(fig, ".strip:nth-child(2) .cursor").style.left).toBe("0%");
  });
  it("places the household as the reader types", () => {
    const classes = [{ from: 0, to: 50, average: 100 }, { from: 50, to: 100, average: 400 }];
    const fig = figure(`<input class="spend" value="₹800"><select class="size"><option>1</option><option selected>2</option></select><div data-place="rural"></div><div data-place="urban"></div>`,
      { places: [{ id: "rural", name: "Villages", classes }, { id: "urban", name: "Towns", classes }], top: 500 }, setupParade);
    const spend = $<HTMLInputElement>(fig, ".spend");
    spend.value = "400000";
    fire(spend, "input");
    fire(spend, "change");
    expect(spend.value).toBe("₹4,00,000");
    expect($(fig, ".finding").textContent).toContain("₹2,00,000 a month for each person. More than 75 in 100");
    expect(fig.querySelectorAll('[data-place="rural"] .column.less')).toHaveLength(20);
    spend.value = "";
    fire(spend, "input");
    expect($(fig, ".finding").textContent).toContain("Type what your household spends");
    expect(fig.querySelector(".mine")).toBeNull();
  });
  it("moves the states and reads one out", () => {
    const g = (i: number) => `<g class="state" data-i="${i}"><path class="land"></path><circle class="spot"></circle><text></text></g>`;
    const fig = figure(`${choices("view", ["people", "land"])}<svg>${g(0)}${g(1)}</svg>`,
      { text: ["**Goa** has people.", "Bihar"], finding: { land: "Land." }, spots: { land: [[1, 2, 3, 1], [4, 5, 6, 0]] } }, setupSizedMap);
    press(fig, "view", "land");
    expect(fig.dataset.view).toBe("land");
    expect($(fig, ".finding").textContent).toBe("Land.");
    expect([$(fig, "circle").getAttribute("r"), $(fig, "text").getAttribute("y")]).toEqual(["3", "6"]);
    fire(fig.querySelectorAll("g.state")[1], "click");
    fire(fig.querySelectorAll("g.state")[0], "click");
    expect($(fig, ".readout").innerHTML).toBe("<strong>Goa</strong> has people.");
    expect(fig.querySelectorAll("g.on")).toHaveLength(1);
  });
});

describe("where energy goes", () => {
  const year = (coal: number): EnergyYear => ({ provisional: false, supply: { production: { coal }, supply: { coal, hydro: 100 - coal } }, use: { industry: { coal: 10, electricity: 30 } } });
  const years = { "2020-21": year(60), "2021-22": year(80) };
  const make = () => figure(`<input type="range" min="0" max="1" value="1"><output></output><div class="flow">${energySvg(years["2021-22"])}</div>`, { years }, setupEnergy);
  it("changes the year", () => {
    const fig = make(), slider = $<HTMLInputElement>(fig, "input");
    slider.value = "0";
    fire(slider, "input");
    expect($(fig, "output").textContent).toBe("2020-21");
    expect($(fig, ".finding").textContent).toContain("during 2020-21, 60 never reached a user");
    expect(slider.getAttribute("aria-valuetext")).toBe("2020-21");
  });
  it("follows a bar by tap or key, keeps it through a change of year, and lets go", () => {
    const fig = make(), node = () => $(fig, '[data-node="industry"]');
    fire(node(), "click");
    expect($(fig, ".readout").textContent).toBe("Industry: 40 of every 100 units (electricity 30, coal 10).");
    expect(node().getAttribute("aria-pressed")).toBe("true");
    expect(document.activeElement).toBe(node());
    fire($(fig, "input"), "input");
    expect(node().getAttribute("aria-pressed")).toBe("true");
    fire(node(), "keydown", { key: "Enter" });
    expect($(fig, ".readout").textContent).toBe("Help.");
    expect(fig.querySelector(".band.off")).toBeNull();
  });
});

describe("100 children", () => {
  const rounds = ["2015-16", "2019-21"], india = { "2015-16|all": { stunted: 40, wasted: 20 }, "2019-21|all": { stunted: 30 } };
  const make = () => figure(
    `<select><option>All India</option><option>Goa</option></select>${choices("sector", ["all", "rural"])}
     ${rounds.map((r) => `<div>${figuresSvg([], r)}<p class="none" hidden></p></div>`).join("").replaceAll("</svg>", `${"<path/>".repeat(100)}</svg>`)}
     <table class="key"><tbody>${MEASURES.map((_, i) => `<tr><td><button data-measure="${i}" aria-pressed="${i === 0}"></button></td><td></td><td></td></tr>`).join("")}</tbody></table>`,
    { rounds, places: [{ name: "All India", rates: india }, { name: "Goa", rates: { "2019-21|all": { stunted: 25 } } }] }, setupChildren);
  it("changes the measure, and says where a survey has no figure", () => {
    const fig = make();
    $(fig, '[data-measure="1"]').click();
    expect([...fig.querySelectorAll("svg.who")].map((s) => s.querySelectorAll(".k0").length)).toEqual([20, 0]);
    expect([...fig.querySelectorAll<HTMLElement>(".none")].map((n) => n.hidden)).toEqual([true, false]);
    expect($(fig, ".finding").textContent).toContain("20 were too thin for their height in 2015-16");
    expect($(fig, ".readout").textContent).toContain("Wasted");
    expect($(fig, "tbody tr").textContent).toBe("4030");
  });
  it("changes the place and the area", () => {
    const fig = make(), select = $<HTMLSelectElement>(fig, "select");
    select.selectedIndex = 1;
    fire(select, "change");
    expect($(fig, ".finding").textContent).toBe("Of 100 children under five in Goa, 25 were too short for their age in 2019-21. No earlier survey has a figure to compare.");
    press(fig, "sector", "rural");
    expect(fig.querySelectorAll(".who.empty")).toHaveLength(2);
    expect($(fig, ".finding").textContent).toBe("The survey gives no figure for the villages of Goa.");
  });
});

describe("which country your state is like", () => {
  it("marks the state picked, says so for one without a figure, and goes back to India", () => {
    const places = [{ name: "Goa", gdp: 20000, twin: "High", text: "**Goa** text." }, { name: "Ladakh", gdp: null, twin: "", text: "No figure for Ladakh." }, { name: "India", gdp: 5000, twin: "Low", text: "India text." }];
    const spots = swarm([{ name: "Low", gdp: 4000, people: 10 }, { name: "High", gdp: 21000, people: 10 }]);
    const fig = figure(`<svg>${[0, 1].map((i) => `<g class="state" data-i="${i}"></g>`).join("")}</svg><div class="strip-box"></div><button class="back" disabled></button>`, { spots, places }, setupTwins);
    const [goa, ladakh] = fig.querySelectorAll<SVGGElement>("g.state"), back = $<HTMLButtonElement>(fig, ".back");
    fire(goa, "click");
    expect($(fig, ".readout").textContent).toBe("Goa text.");
    expect([$(fig, ".strip-box .who").textContent, fig.querySelectorAll(".strip-box circle.under").length, back.disabled]).toEqual(["Goa", 1, false]);
    fire(ladakh, "click");
    expect($(fig, ".readout").textContent).toBe("No figure for Ladakh.");
    expect([goa.classList.contains("on"), ladakh.classList.contains("on")]).toEqual([false, true]);
    expect(fig.querySelector(".strip-box svg")).toBeNull(); // nothing to mark
    back.click();
    expect([$(fig, ".strip-box .who").textContent, back.disabled, fig.querySelector("g.on")]).toEqual(["India", true, null]);
  });
});
