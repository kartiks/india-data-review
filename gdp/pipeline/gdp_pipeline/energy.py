"""India's energy balance: how much of each fuel India produces, imports and exports, and who uses it, from MoSPI's energy
statistics (Energy Statistics India, through its data service), 2012-13 onward.

Outputs (in gdp/data/):
- energy.csv  : every figure of both tables, in thousand tonnes of oil equivalent (KToE).
- energy.json : the same arranged for the site, in million tonnes of oil equivalent (Mtoe): year -> supply (flow -> fuel)
                and use (user -> fuel).

What MoSPI publishes, and what is done with it:
- Every figure comes twice, in KToE and in petajoules. Only KToE is used: in the consumption table's petajoules, the row
  named natural gas holds all oil products together, while in KToE every row adds up to its total.
- The balance covers fuels that are bought and sold. Firewood, crop waste and dung, which many homes cook with, are not in it.
- Until 2014-15 nearly all diesel is under "non-specified (other)"; from 2015-16 it is where it is used, mostly on the roads. The
  site follows energy to its users only from 2015-16 (site/src/lib/gdp/energy.ts).
- The energy lost in power plants, wires and refineries is not published. The site works it out as supply less use.

The checks are in energy_checks.py.
"""

import csv
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

from pipeline_common.numbers import number
from pipeline_common.text import is_fy

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

UNIT, OTHER_UNIT = "KToE", "PetaJoule"
TOTAL = "Total"
# Names as printed (without the blanks at their ends) -> our ids
FLOWS = {"Production": "production", "Import": "imports", "Export": "exports", "Stock changes": "stocks",
         "International marine bunkers": "ships", "International aviation bunkers": "aircraft", "Total primary supply": "supply"}
FUELS = {
    "Coal": "coal", "Lignite": "coal", "Crude Oil": "crude", "Oil Products": "oil", "Natural Gas": "gas", "Nuclear Power": "nuclear",
    "Hydro Power": "hydro", "Solar Power, Wind Power, others": "solar_wind", "Electricity": "electricity",
    # the consumption table names each oil product
    "Liquified Petroleum Gas (LPG)": "oil", "Naphtha": "oil", "Kerosene": "oil", "Diesel (High-Speed Diesel + Light Diesel Oil)": "oil",
    "Fuel Oil": "oil", "Lubricants": "oil", "Bitumin": "oil", "Petrol/Motor Spirit": "oil", "Aviation Turbine Fuel": "oil",
    "Petroleum Coke": "oil", "Other Petroleum Products": "oil",
}
# (sector, sub-sector) -> the users the site shows; the sectors' own totals are used to check them
USERS = {
    ("Industry", ""): "industry", ("Transport", ""): "transport", ("Other", "Residential"): "homes",
    ("Other", "Commercial and public services"): "services", ("Other", "Agriculture/forestry"): "farming",
    ("Other", "Non-specified (other)"): "other", ("Non-energy use", ""): "materials",
}
FINAL = ("Final consumption", "")
# Every other row of the consumption table: parts of the sectors above. A name not listed here or above is reported, since what it
# uses would otherwise count as lost.
PARTS = {
    "Industry": {"Chemical and petrochemical", "Construction", "Food, beverages and tobacco", "Iron and steel", "Machinery", "Mining and quarrying",
                 "Non-ferrous metals", "Non-metallic minerals", "Non-specified (industry)", "Paper, pulp and print", "Textile and leather",
                 "Transport equipment", "Wood and wood products"},
    "Transport": {"Domestic aviation", "Domestic navigation", "Non-specified (transport)", "Pipeline transport", "Rail", "Road"},
    "Other": {""},
    "Non-energy use": {"Non-energy use in other", "Non-energy use in transport", "Non-energy use industry/transformation/energy"},
}
GENERATION = "Electricity output in GWh"  # not in KToE, whatever the unit column says: left out


def clean(value: str | None) -> str:
    return " ".join((value or "").split())


def known(sector: str, sub: str) -> bool:
    return (sector, sub) == FINAL or (sector, sub) in USERS or sub in PARTS.get(sector, ())


def complete(year: dict) -> bool:
    """Whether MoSPI has published both tables of a year in full: production, imports, the supply, and every user."""
    return all(year["supply"].get(k) for k in ("production", "imports", "supply")) and all(year["use"].get(u) for u in USERS.values())


def load(manifest: dict) -> tuple[list[dict], list[str]]:
    """Every figure in KToE, and what could not be read."""
    rows, problems = [], []
    for table, fields in (("supply", ("types_of_flow", None)), ("consumption", ("major_consuming_sector", "sub_sector"))):
        entry = manifest.get(f"energy/{table}")
        if not entry or not (path := ROOT / entry["file"]).exists():
            problems.append(f"energy/{table}: not downloaded")
            continue
        for r in json.loads(path.read_text())["rows"]:
            name, sub, fuel = clean(r[fields[0]]), clean(r[fields[1]]) if fields[1] else "", clean(r["commodity"])
            if r["unit"] == OTHER_UNIT or name == GENERATION:
                continue
            year, provisional = clean(r["financial_year"]).removesuffix("(P)").strip(), "(P)" in r["financial_year"]
            what = f"energy/{table}: {year}, {name}{f' ({sub})' if sub else ''}, {fuel}"
            value = number(r["value"])
            if not clean(r["value"]):
                continue  # MoSPI leaves some cells blank for nothing (coal sold to aircraft): the totals agree without them
            if not is_fy(year) or r["unit"] != UNIT or (fuel != TOTAL and fuel not in FUELS) or (name not in FLOWS if table == "supply" else not known(name, sub)):
                problems.append(f"{what}: not understood (unit {r['unit']!r})")
            elif value is None:
                problems.append(f"{what}: {r['value']!r} is not a number")
            else:
                rows.append({"table": table, "year": year, "provisional": provisional, "name": name, "sub_sector": sub, "fuel": fuel, "ktoe": value})
    rows.sort(key=lambda r: (r["table"] != "supply", r["year"], r["name"], r["sub_sector"], r["fuel"]))
    return rows, problems


def arrange(rows: list[dict]) -> dict:
    """year -> {"provisional", "supply": {flow: {fuel: Mtoe}}, "use": {user: {fuel: Mtoe}}}; zeros are left out."""
    years: dict = {}
    for r in rows:
        if r["fuel"] == TOTAL:
            continue
        y = years.setdefault(r["year"], {"provisional": False, "supply": {}, "use": {}})
        y["provisional"] |= r["provisional"]
        if r["table"] == "supply":
            part = y["supply"].setdefault(FLOWS[r["name"]], {})
        elif user := USERS.get((r["name"], r["sub_sector"])):
            part = y["use"].setdefault(user, {})
        else:
            continue
        fuel = FUELS[r["fuel"]]
        part[fuel] = part.get(fuel, 0) + r["ktoe"] / 1000
    for y in years.values():
        for side in ("supply", "use"):
            y[side] = {k: {f: round(v, 3) for f, v in part.items() if round(v, 3)} for k, part in y[side].items()}
    return dict(sorted(years.items()))


def build(manifest: dict) -> dict:
    rows, problems = load(manifest)
    years, waiting = arrange(rows), []
    if years and not complete(years[newest := max(years)]):  # published in stages: left off the site until it is all there
        years.pop(newest)
        waiting, rows = [newest], [r for r in rows if r["year"] != newest]
    dataset = {
        "description": "India's energy balance from MoSPI: production, imports and exports of each fuel, and who uses it.",
        "units": "million tonnes of oil equivalent (Mtoe)",
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "years": years,
        "waiting": waiting,
        "source_problems": problems,
    }
    with open(DATA / "energy.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["table", "year", "provisional", "name", "sub_sector", "fuel", "ktoe"])
        w.writeheader()
        w.writerows(rows)
    (DATA / "energy.json").write_text(json.dumps(dataset, indent=1, ensure_ascii=False) + "\n")
    log.info(f"energy.csv: {len(rows)} rows; energy.json written; {len(problems)} problems")
    return dataset
