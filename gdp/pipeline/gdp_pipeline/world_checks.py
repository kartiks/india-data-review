"""Checks of the World Bank's figures for the world's countries (world.json, built by world.py), added to
gdp/data/validation_report.md by check():

1. Every country is in the World Bank's own list, the years since 1990 are there without a gap, and in each of them the countries' people add
   up to the World Bank's figure for the world and their GDP per person, averaged by people, comes to its figure for the world
   (world.faults). fetch.py runs the same check on a new download and keeps the saved files if it fails, so that these figures do
   not hold back the national accounts. A newest year published in part is left off the site, and listed for review.
2. India's growth in the World Bank's figures is the growth in MoSPI's national accounts.
3. For review, not failures: years in which a country's GDP per person moved very far. Wars and oil do that; so would a mistake.
"""

import json

from pipeline_common.report import Report

from .fetch import load_manifest
from .world import DATA, INDIA, faults, read

GROWTH_NOTE, GROWTH_FAIL = 0.5, 5.0  # percentage points: later estimates differ a little; more than 5 is not India's GDP
MOVED = 1.4  # times, up or down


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
    world, tables = json.loads((DATA / "world.json").read_text()), read(load_manifest())
    report.add("World: every year is there, and its countries come to the World Bank's figures for the world", len(world["years"]) * (len(world["countries"]) + 2),
               faults(tables), [f"{y}: published in part so far, so left off the site" for y in world["waiting"]])
    check_india(world, ds["long_run"], report)
    check_jumps(world, report)
