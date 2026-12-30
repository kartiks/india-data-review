"""Checks of the World Bank's figures for the world's countries (world.json, built by world.py), added to
gdp/data/validation_report.md by check():

1. Every country is in the World Bank's own list, every year since 1990 is there for nearly all of them, and India has every year.
2. The countries' people add up to the World Bank's figure for the world, and their GDP per person, weighted by people, comes to
   its figure for the world.
3. India's growth in the World Bank's figures is the growth in MoSPI's national accounts.
4. For review, not failures: years in which a country's GDP per person moved very far. Wars and oil do that; so would a mistake.
"""

import json

from pipeline_common.report import Report

from .fetch import load_manifest
from .world import DATA, INDIA, world_total

PEOPLE_TOL = 0.01  # the list leaves out a few small places the world's total holds: 0.3% of its people
GDP_TOL = 0.02  # countries without a figure (North Korea, Venezuela, Yemen, ...) are in the world's: up to 1% so far
GROWTH_NOTE, GROWTH_FAIL = 0.5, 5.0  # percentage points: later estimates differ a little; more than 5 is not India's GDP
MOVED = 1.4  # times, up or down


def check_years(world: dict, report: Report) -> None:
    years, india, failures = world["years"], world["countries"].get(INDIA, {}), list(world["source_problems"])
    if not years or years != [str(y) for y in range(1990, 1990 + len(years))]:
        failures.append(f"the years are not 1990 onward without a gap: {', '.join(years) or 'none'}")
    for y in years:
        if not india.get("people", {}).get(y):
            failures.append(f"India: no population in {y}")
    for code, c in world["countries"].items():
        failures += [f"{c['name']} ({code}), {y}: {name} is {v}" for name in ("gdp_per_person", "people") for y, v in c[name].items() if v <= 0]
    report.add("World: every country is known, and no year is missing", len(years) * len(world["countries"]), failures)


def check_world(world: dict, total_people: dict, total_gdp: dict, report: Report) -> None:
    failures, countries = [], world["countries"].values()
    for y in world["years"]:
        people = sum(c["people"].get(y, 0) for c in countries)
        both = [c for c in countries if y in c["gdp_per_person"] and y in c["people"]]
        average = sum(c["gdp_per_person"][y] * c["people"][y] for c in both) / (sum(c["people"][y] for c in both) or 1)
        for what, ours, theirs, tol in (("people", people, total_people.get(y), PEOPLE_TOL), ("GDP per person", average, total_gdp.get(y), GDP_TOL)):
            if not theirs or abs(ours / theirs - 1) > tol:
                failures.append(f"{y}: {what} of all countries comes to {ours:,.0f}, the World Bank's figure for the world is {theirs or 0:,.0f}")
    report.add("World: countries add up to the World Bank's world", len(world["years"]) * 2, failures)


def check_india(world: dict, long_run: list[dict], report: Report) -> None:
    failures, notes, checked, india = [], [], 0, world["countries"].get(INDIA, {"gdp_per_person": {}, "people": {}})
    gdp = {int(y): v * india["people"].get(y, 0) for y, v in india["gdp_per_person"].items()}
    for r in long_run:
        year, ours = int(r["year"][:4]), r.get("growth", {}).get("real")
        if ours is None or not gdp.get(year) or not gdp.get(year - 1):
            continue
        checked += 1
        theirs = (gdp[year] / gdp[year - 1] - 1) * 100
        if abs(theirs - ours) > GROWTH_FAIL:
            failures.append(f"{r['year']}: GDP grew {theirs:.1f}% in the World Bank's figures, {ours:.1f}% in MoSPI's")
        elif abs(theirs - ours) > GROWTH_NOTE:
            notes.append(f"{r['year']}: GDP grew {theirs:.1f}% in the World Bank's figures, {ours:.1f}% in MoSPI's {r['series']} series")
    if not checked:
        failures.append("no year to compare")
    report.add("World: India's growth is that of MoSPI's national accounts (small differences, from a newer series or estimate, are listed for review)",
               checked, failures, notes)


def check_jumps(world: dict, report: Report) -> None:
    notes = []
    for c in world["countries"].values():
        g = c["gdp_per_person"]
        for a, b in zip(world["years"], world["years"][1:]):
            if a in g and b in g and not 1 / MOVED < g[b] / g[a] < MOVED:
                notes.append(f"{c['name']}: from {g[a]:,} dollars a person in {a} to {g[b]:,} in {b}")
    report.add(f"World: GDP per person more than {MOVED} times higher or lower in a year (for review, not failures)", 0, [], notes)


def check(ds: dict, report: Report) -> None:
    world, manifest = json.loads((DATA / "world.json").read_text()), load_manifest()
    check_years(world, report)
    check_world(world, world_total(manifest, "people"), world_total(manifest, "gdp_per_person"), report)
    check_india(world, ds["long_run"], report)
    check_jumps(world, report)
