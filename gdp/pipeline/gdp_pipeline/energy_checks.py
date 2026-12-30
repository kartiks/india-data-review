"""Checks of the energy balance (energy.csv, read by energy.py), added to gdp/data/validation_report.md by check():

1. Every row is understood, and the years run without a gap, only the latest being provisional.
2. Supply: what is produced, imported, exported, taken from stocks and sold to ships and aircraft going abroad adds up to
   the supply of each fuel, and the fuels to each total.
3. Use: sub-sectors add up to sectors, sectors to final consumption, and fuels to every total.
4. No fuel that is burnt as it is (coal, gas) is used more than supplied, and between a fifth and a half of all energy is
   lost or used on the way to its users, as in every year so far.
"""

import csv
import json
from collections import defaultdict

from pipeline_common.report import Report
from pipeline_common.text import prev_fy

from .energy import DATA, FINAL, TOTAL

TOL = 1.0  # KToE: figures are printed to 0.01, and up to 17 of them are added up
SUPPLY = "Total primary supply"
LOST = (0.2, 0.5)


def compare(parts: float, total: float, what: str) -> list[str]:
    return [f"{what}: the parts add up to {parts:,.1f} KToE, the total is {total:,.1f}"] if abs(parts - total) > TOL else []


def check_years(en: dict, report: Report) -> None:
    years, failures = list(en["years"]), list(en["source_problems"])
    failures += [f"{b}: the year before it is missing" for a, b in zip(years, years[1:]) if prev_fy(b) != a]
    failures += [f"{y}: provisional, but not the latest year" for y in years[:-1] if en["years"][y]["provisional"]]
    if not years:
        failures.append("no years")
    report.add("Energy: every row is read, and no year is missing", len(years) * 2, failures)


def check_sums(rows: list[dict], report: Report) -> None:
    cells: dict[tuple, dict] = defaultdict(dict)  # (table, year) -> (name, sub-sector, fuel) -> KToE
    failures, checked = [], 0
    for r in rows:
        cell, k = cells[(r["table"], r["year"])], (r["name"], r["sub_sector"], r["fuel"])
        if k in cell:
            failures.append(f"{r['year']}, {k}: published twice")
        cell[k] = float(r["ktoe"])
    for (table, year), c in cells.items():
        fuels = {f for *_, f in c}
        for name, sub in sorted({k[:2] for k in c}):
            checked += 1
            failures += compare(sum(v for (n, s, f), v in c.items() if (n, s) == (name, sub) and f != TOTAL), c.get((name, sub, TOTAL), 0),
                                f"{year}, {name}{f' ({sub})' if sub else ''}, all fuels")
        whole = SUPPLY if table == "supply" else FINAL[0]
        for fuel in sorted(fuels):
            checked += 1
            failures += compare(sum(v for (n, s, f), v in c.items() if n != whole and not s and f == fuel), c.get((whole, "", fuel), 0), f"{year}, {whole}, {fuel}")
            for name in sorted({n for n, s, _ in c if s}):
                checked += 1
                failures += compare(sum(v for (n, s, f), v in c.items() if n == name and s and f == fuel), c.get((name, "", fuel), 0), f"{year}, {name}, {fuel}")
    if not checked:
        failures.append("nothing to add up")
    report.add("Energy: fuels, flows and sectors add up", checked, failures)


def check_losses(en: dict, report: Report) -> None:
    failures, checked = [], 0
    for year, y in en["years"].items():
        supply, use = y["supply"].get("supply", {}), defaultdict(float)
        for part in y["use"].values():
            for fuel, v in part.items():
                use[fuel] += v
        for fuel in ("coal", "gas"):
            checked += 1
            if use[fuel] > supply.get(fuel, 0):
                failures.append(f"{year}: {use[fuel]:.1f} Mtoe of {fuel} used, {supply.get(fuel, 0):.1f} supplied")
        checked += 1
        lost = 1 - sum(use.values()) / (sum(supply.values()) or 1)
        if not LOST[0] <= lost <= LOST[1]:
            failures.append(f"{year}: {lost:.0%} of the energy supplied does not reach a user")
    report.add("Energy: use and losses are in proportion to supply", checked, failures)


def check(report: Report) -> None:
    en = json.loads((DATA / "energy.json").read_text())
    with open(DATA / "energy.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    check_years(en, report)
    check_sums(rows, report)
    check_losses(en, report)
