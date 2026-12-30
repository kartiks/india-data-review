// The script for components/explain/AgeFinder.astro.
import { ageFinding, groupOf, type AgeData } from "../../lib/explain/ages";
import { choices, packed, say } from "./controls";

export function setupAges(fig: HTMLElement) {
  const { ages, year: start, now } = packed<{ ages: AgeData; year: string; now: number }>(fig);
  const slider = fig.querySelector<HTMLInputElement>("input[type=range]")!, rows = [...fig.querySelectorAll(".pyramid li")].reverse(); // youngest first
  const max = Math.max(...Object.values(ages.years).flatMap((y) => [...y.male, ...y.female]));
  let year = start;
  const paint = () => {
    const born = Number(slider.value), age = Number(year) - born, mine = age < 0 ? -1 : groupOf(ages, age);
    rows.forEach((row, i) => { // the bars stay, so that they move from year to year
      row.className = i === mine ? "you" : i < mine ? "younger" : "";
      row.querySelector<HTMLElement>(".m .bar-in")!.style.width = `${(ages.years[year].male[i] / max) * 100}%`;
      row.querySelector<HTMLElement>(".f .bar-in")!.style.width = `${(ages.years[year].female[i] / max) * 100}%`;
    });
    fig.querySelector("output")!.textContent = String(born);
    say(fig.querySelector(".finding")!, ageFinding(ages, year, born, now));
  };
  slider.addEventListener("input", paint);
  choices(fig, "year", (v) => { year = v; paint(); });
  if (slider.value !== slider.defaultValue) paint(); // restored by the browser
}
