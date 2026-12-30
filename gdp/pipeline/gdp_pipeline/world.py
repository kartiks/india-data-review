"""GDP per person and population of the world's countries, from the World Bank's World Development Indicators, 1990 onward.

Outputs (in gdp/data/):
- world.csv  : one row per country and year.
- world.json : the same arranged for the site: country code -> name, and year -> GDP per person and people.

GDP per person is in constant 2021 international dollars: adjusted for what the same things cost in each country (purchasing power
parity) and for inflation, so that countries and years can be compared. The World Bank files India's fiscal year under the calendar
year it starts in: its 2023 is India's 2023-24.

"Countries" are the World Bank's: they include some territories with accounts of their own, such as Hong Kong. Its groups of
countries (regions, income groups, the world) are left out; the world's own figures are used in the checks (world_checks.py).
"""

import csv
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

INDIA = "IND"
GROUP = "NA"  # the region the World Bank gives to its groups of countries
FULL = 180  # a year counts as published once this many countries have a GDP per person in it (190 to 198 do)
# The World Bank's names that readers would not use -> ours
NAMES = {
    "Bahamas, The": "The Bahamas", "Congo, Dem. Rep.": "DR Congo", "Congo, Rep.": "Congo Republic", "Cote d'Ivoire": "Côte d'Ivoire",
    "Egypt, Arab Rep.": "Egypt", "Gambia, The": "The Gambia", "Hong Kong SAR, China": "Hong Kong", "Iran, Islamic Rep.": "Iran",
    "Korea, Dem. People's Rep.": "North Korea", "Korea, Rep.": "South Korea", "Kyrgyz Republic": "Kyrgyzstan", "Lao PDR": "Laos",
    "Macao SAR, China": "Macao", "Micronesia, Fed. Sts.": "Micronesia", "Puerto Rico (US)": "Puerto Rico", "Russian Federation": "Russia",
    "Slovak Republic": "Slovakia", "Somalia, Fed. Rep.": "Somalia", "Syrian Arab Republic": "Syria", "Turkiye": "Türkiye",
    "Venezuela, RB": "Venezuela", "Viet Nam": "Vietnam", "Yemen, Rep.": "Yemen",
}


def read(manifest: dict, name: str) -> list[dict]:
    return json.loads((ROOT / manifest[f"world/{name}"]["file"]).read_text())["rows"]


def world_total(manifest: dict, name: str) -> dict[str, float]:
    """year -> the World Bank's own figure for the whole world."""
    return next(r["values"] for r in read(manifest, name) if r["name"] == "World")


def arrange(manifest: dict) -> tuple[dict, list[str]]:
    """code -> {"name", "gdp_per_person": {year: dollars}, "people": {year: number}}, and what could not be placed."""
    listed = {c["iso2Code"]: c for c in read(manifest, "countries")}
    out, problems = {}, []
    for name in ("gdp_per_person", "people"):
        for r in read(manifest, name):
            if not (c := listed.get(r["iso2Code"])):
                problems.append(f"{name}: {r['name']} ({r['iso2Code']}) is not in the list of countries")
            elif c["region"]["id"] != GROUP:
                country = out.setdefault(c["id"], {"name": NAMES.get(c["name"].strip(), c["name"].strip()), "gdp_per_person": {}, "people": {}})
                country[name] = {y: round(v) for y, v in r["values"].items()}
    return dict(sorted(out.items())), problems


def build(manifest: dict) -> dict:
    countries, problems = arrange(manifest)
    every = sorted({y for c in countries.values() for y in c["gdp_per_person"]})
    years = [y for y in every if sum(y in c["gdp_per_person"] for c in countries.values()) >= FULL and y in countries.get(INDIA, {}).get("gdp_per_person", {})]
    dataset = {
        "description": "GDP per person and population of the world's countries, from the World Bank's World Development Indicators.",
        "units": "constant 2021 international dollars; people",
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "years": years,
        "countries": countries,
        "source_problems": problems,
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
