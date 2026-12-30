"""Checks of the energy balance (energy.csv, read by energy.py), added to gdp/data/validation_report.md by check():

1. Every row is understood, every year has all its users, and the years run without a gap, only the last two at most being
   provisional. A newest year published in part is left off the site, and listed for review.
2. Supply: what is produced, imported, exported, taken from stocks and sold to ships and aircraft going abroad adds up to
   the supply of each fuel, and the fuels to each total.
3. Use: sub-sectors add up to sectors, sectors to final consumption, and fuels to every total.
4. The users the site shows add up to MoSPI's final consumption of each fuel; no fuel is used more than supplied; and between a
   fifth and a half of all energy is lost or used on the way to its users, as in every year so far.
5. For review, not failures: figures identical to the last decimal in two years, which are probably copies.
"""

import csv
import json
from collections import defaultdict

from pipeline_common.report import Report
from pipeline_common.text import prev_fy

from .energy import DATA, FINAL, FUELS, TOTAL, complete

TOL = 1.0  # KToE: figures are printed to 0.01, and up to 17 of them are added up
SUPPLY = "Total primary supply"
LOST = (0.2, 0.5)
REPEAT_FROM = 50  # KToE: smaller figures can be the same by chance


def compare(parts: float, total: float, what: str) -> list[str]:
    return [f"{what}: the parts add up to {parts:,.1f} KToE, the total is {total:,.1f}"] if abs(parts - total) > TOL else []


def check_years(en: dict, report: Report) -> None:
    years, failures = list(en["years"]), list(en["source_problems"])
    failures += [f"{b}: the year before it is missing" for a, b in zip(years, years[1:]) if prev_fy(b) != a]
    failures += [f"{y}: provisional, but not one of the latest two years" for y in years[:-2] if en["years"][y]["provisional"]]
    failures += [f"{y}: a flow or a user is missing" for y in years if not complete(en["years"][y])]
    if not years:
        failures.append("no years")
    report.add("Energy: every row is read, and no year is missing", len(years) * 3, failures,
               [f"{y}: published in part so far, so left off the site" for y in en["waiting"]])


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


def check_losses(en: dict, rows: list[dict], report: Report) -> None:
    failures, checked, final = [], 0, defaultdict(float)  # (year, fuel) -> Mtoe
    for r in rows:
        if (r["name"], r["sub_sector"]) == FINAL and r["fuel"] != TOTAL:
            final[(r["year"], FUELS[r["fuel"]])] += float(r["ktoe"]) / 1000
    for year, y in en["years"].items():
        supply, use = y["supply"].get("supply", {}), defaultdict(float)
        for part in y["use"].values():
            for fuel, v in part.items():
                use[fuel] += v
        for fuel in sorted(set(use) | {f for t, f in final if t == year}):
            checked += 1
            if abs(use[fuel] - final[(year, fuel)]) > 0.01:
                failures.append(f"{year}: the users shown take {use[fuel]:.2f} Mtoe of {fuel}, final consumption is {final[(year, fuel)]:.2f}")
        abroad = sum(sum(y["supply"].get(k, {}).values()) for k in ("ships", "aircraft"))
        for fuel, used, had in (("coal", use["coal"], supply.get("coal", 0)), ("gas", use["gas"], supply.get("gas", 0)),
                                ("oil", use["crude"] + use["oil"] + abroad, supply.get("crude", 0) + supply.get("oil", 0))):
            checked += 1
            if used > had:
                failures.append(f"{year}: {used:.1f} Mtoe of {fuel} used, {had:.1f} supplied")
        checked += 1
        lost = 1 - sum(use.values()) / (sum(supply.values()) or 1)
        if not LOST[0] <= lost <= LOST[1]:
            failures.append(f"{year}: {lost:.0%} of the energy supplied does not reach a user")
    report.add("Energy: use and losses are in proportion to supply", checked, failures)


def check_repeats(rows: list[dict], report: Report) -> None:
    same: dict[tuple, list[str]] = defaultdict(list)
    for r in rows:
        if abs(float(r["ktoe"])) >= REPEAT_FROM and r["fuel"] != TOTAL and (r["name"], r["sub_sector"]) != FINAL:
            same[(r["name"], r["sub_sector"], r["fuel"], r["ktoe"])].append(r["year"])
    notes = [f"{name}{f' ({sub})' if sub else ''}, {fuel}: {float(v):,.2f} KToE in {', '.join(years)}"
             for (name, sub, fuel, v), years in same.items() if len(years) > 1]
    report.add("Energy: figures identical in two years, probably copied by MoSPI's data service (for review, not failures)", 0, [], notes)


def check(report: Report) -> None:
    en = json.loads((DATA / "energy.json").read_text())
    with open(DATA / "energy.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    check_years(en, report)
    check_sums(rows, report)
    check_losses(en, rows, report)
    check_repeats(rows, report)
