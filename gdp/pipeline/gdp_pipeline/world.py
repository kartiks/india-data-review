"""GDP per person and population of the world's countries, from the World Bank's World Development Indicators, 1990 onward.

Outputs (in gdp/data/):
- world.csv  : one row per country and year.
- world.json : the same arranged for the site: country code -> name, and year -> GDP per person and people.

GDP per person is in constant 2021 international dollars: adjusted for what the same things cost in each country (purchasing power
parity) and for inflation, so that countries and years can be compared. The World Bank files India's fiscal year under the calendar
year it starts in: its 2023 is India's 2023-24.

"Countries" are the World Bank's: they include some territories with accounts of their own, such as Hong Kong. Its groups of
countries (regions, income groups, the world) are left out; the world's own figures are used to check the rest.

A new year comes out country by country: until its countries come to the World Bank's figure for the world, it is left off the site.
"""

import csv
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

INDIA, FIRST = "IND", 1990  # 1990 is the first year with incomes at comparable prices
GROUP, WORLD = "NA", "1W"  # the region the World Bank gives to its groups of countries; its code for the whole world
FULL = 180  # a year counts as published once this many countries have a GDP per person in it (190 to 198 do)
TABLES = ("gdp_per_person", "people")
# How far all countries together may be from the World Bank's own figure for the world
PEOPLE_TOL = 0.01  # Taiwan, which the World Bank has no figures for, is most of the 0.3% missing
GDP_TOL = 0.02  # countries without a figure (North Korea, Venezuela, Yemen, ...) are in the world's: up to 1% so far
# The World Bank's names that readers would not use -> ours
NAMES = {
    "Bahamas, The": "The Bahamas", "Congo, Dem. Rep.": "DR Congo", "Congo, Rep.": "Congo Republic", "Cote d'Ivoire": "Côte d'Ivoire",
    "Egypt, Arab Rep.": "Egypt", "Gambia, The": "The Gambia", "Hong Kong SAR, China": "Hong Kong", "Iran, Islamic Rep.": "Iran",
    "Korea, Dem. People's Rep.": "North Korea", "Korea, Rep.": "South Korea", "Kyrgyz Republic": "Kyrgyzstan", "Lao PDR": "Laos",
    "Macao SAR, China": "Macao", "Micronesia, Fed. Sts.": "Micronesia", "Puerto Rico (US)": "Puerto Rico", "Russian Federation": "Russia",
    "Slovak Republic": "Slovakia", "Somalia, Fed. Rep.": "Somalia", "Syrian Arab Republic": "Syria", "Turkiye": "Türkiye",
    "Venezuela, RB": "Venezuela", "Viet Nam": "Vietnam", "Yemen, Rep.": "Yemen",
}


def read(manifest: dict) -> dict[str, list[dict]]:
    """The saved files' rows: the list of countries, and one row per country (or group) for each table."""
    return {name: json.loads((ROOT / manifest[f"world/{name}"]["file"]).read_text())["rows"] for name in ("countries", *TABLES)}


def arrange(tables: dict[str, list[dict]]) -> tuple[dict, list[str]]:
    """code -> {"name", "gdp_per_person": {year: dollars}, "people": {year: number}}, and what could not be placed."""
    listed = {c["iso2Code"]: c for c in tables["countries"]}
    out, problems = {}, []
    for name in TABLES:
        for r in tables[name]:
            if not (c := listed.get(r["iso2Code"])):
                problems.append(f"{name}: {r['name']} ({r['iso2Code']}) is not in the list of countries")
            elif c["region"]["id"] != GROUP:
                country = out.setdefault(c["id"], {"name": NAMES.get(c["name"].strip(), c["name"].strip()), "gdp_per_person": {}, "people": {}})
                country[name] = {y: round(v) for y, v in r["values"].items()}
    return dict(sorted(out.items())), problems


def against_world(countries: dict, tables: dict[str, list[dict]], y: str) -> list[str]:
    """How a year's countries differ from the World Bank's own figures for the whole world: their people added up, and their GDP per person
    averaged by people."""
    total = {name: next((r["values"].get(y) for r in tables[name] if r["iso2Code"] == WORLD), None) for name in TABLES}
    both = [c for c in countries.values() if y in c["gdp_per_person"] and y in c["people"]]
    ours = {"people": sum(c["people"].get(y, 0) for c in countries.values()),
            "gdp_per_person": sum(c["gdp_per_person"][y] * c["people"][y] for c in both) / (sum(c["people"][y] for c in both) or 1)}
    return [f"{y}: {what} of all countries comes to {ours[name]:,.0f}, the World Bank's figure for the world is {total[name] or 0:,.0f}"
            for name, what, tol in (("people", "people", PEOPLE_TOL), ("gdp_per_person", "GDP per person", GDP_TOL))
            if not total[name] or abs(ours[name] / total[name] - 1) > tol]


def published(countries: dict, tables: dict[str, list[dict]]) -> tuple[list[str], list[str]]:
    """The years to show, and those after them that are out only in part: too few countries, none for India, or a large one missing."""
    years, waiting = sorted({y for c in countries.values() for y in c["gdp_per_person"]}), []
    india = countries.get(INDIA, {"gdp_per_person": {}, "people": {}})
    while years and (y := years[-1]) and (sum(y in c["gdp_per_person"] for c in countries.values()) < FULL or y not in india["gdp_per_person"]
                                          or y not in india["people"] or against_world(countries, tables, y)):
        waiting.insert(0, years.pop())
    return years, waiting


def latest(tables: dict[str, list[dict]]) -> str:
    return max(published(arrange(tables)[0], tables)[0], default="")


def faults(tables: dict[str, list[dict]]) -> list[str]:
    """What is wrong with the figures. A new download with a fault is not saved (fetch.py), and saved ones with a fault fail the checks."""
    countries, problems = arrange(tables)
    years, _ = published(countries, tables)
    if len(years) < 2 or years != [str(y) for y in range(FIRST, FIRST + len(years))]:
        problems.append(f"the years are not {FIRST} onward without a gap: {', '.join(years) or 'none'}")
    problems += [f"India: no figure in {y}" for y in years if not all(countries[INDIA][name].get(y) for name in TABLES)]
    problems += [f"{c['name']} ({code}), {y}: {name} is {v}" for code, c in countries.items() for name in TABLES for y, v in c[name].items() if v <= 0]
    return problems + [p for y in years for p in against_world(countries, tables, y)]


def build(manifest: dict) -> dict:
    tables = read(manifest)
    countries, _ = arrange(tables)
    years, waiting = published(countries, tables)
    for c in countries.values():
        for name in TABLES:
            c[name] = {y: v for y, v in c[name].items() if y in years}
    dataset = {
        "description": "GDP per person and population of the world's countries, from the World Bank's World Development Indicators.",
        "units": "constant 2021 international dollars; people",
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "years": years,
        "waiting": waiting,
        "countries": countries,
    }
    rows = [(code, c["name"], y, c["gdp_per_person"].get(y, ""), c["people"].get(y, ""))
            for code, c in countries.items() for y in sorted(c["gdp_per_person"].keys() | c["people"].keys())]
    with open(DATA / "world.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["code", "country", "year", "gdp_per_person", "people"])
        w.writerows(rows)
    (DATA / "world.json").write_text(json.dumps(dataset, ensure_ascii=False, separators=(",", ":")) + "\n")
    log.info(f"world.csv: {len(rows)} rows; world.json written: {len(countries)} countries, {years[0] if years else 'none'} to {years[-1] if years else 'none'}")
    return dataset
