"""Turn the downloaded files into the site's datasets.

Outputs (in people/data/):
- time_use.csv            minutes a day an average person spends on each activity, at every level MoSPI publishes
- population_ages.csv     India's projected population by age and sex, every fifth year, 2011 to 2036
- population_states.csv   projected population of India and its states by sex, every year, 2011 to 2036
- child_health.csv        children too short, too thin or too light for their age, and anaemic, by state, 2015-16 and 2019-21,
                          and two measures for All India in 2023-24
- sources.csv             every downloaded file: key, URL, SHA-256, date
- people.json             what the site uses, in compact form

Nothing here changes a published number, except that Dadra & Nagar Haveli and Daman & Diu, one territory since 2020, are
added up in people.json.

Run: uv run python -m people_pipeline.build
"""

import csv
import json
import logging
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from pipeline_common import download
from pipeline_common import log as pipeline_log

from . import children, projections, timeuse
from .sources import AGES, NFHS_INDICATORS, NFHS_NEW_RELEASE, NFHS_NEW_ROUND, NFHS_RELEASE, NFHS_ROUNDS, PRESS_RELEASE, PROJECTIONS, SURVEYS

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
MANIFEST = ROOT / "sources" / "manifest.json"
log = logging.getLogger(__name__)


def path_of(manifest: dict, key: str) -> Path | None:
    entry = manifest.get(key)
    return ROOT / entry["file"] if entry and (ROOT / entry["file"]).exists() else None


def assemble() -> dict:
    """Everything read from sources/, as rows. Used by the checks."""
    manifest = download.load_manifest(MANIFEST)
    problems: list[str] = []
    time: list[dict] = []
    for year in SURVEYS:
        for age in AGES:
            key = f"tus/{year}/{age.replace('+', '-and-over')}"
            if not (path := path_of(manifest, key)):
                problems.append(f"{key}: not downloaded")
                continue
            rows, found = timeuse.read_file(path, year, age)
            time += rows
            problems += found
    release: dict = {}
    if path := path_of(manifest, PRESS_RELEASE["key"]):
        release, found = timeuse.read_release(path)
        problems += found
    else:
        problems.append(f"{PRESS_RELEASE['key']}: not downloaded")
    child: list[dict] = []
    for code in NFHS_INDICATORS:
        if not (path := path_of(manifest, f"nfhs/indicator-{code}")):
            problems.append(f"nfhs/indicator-{code}: not downloaded")
            continue
        rows, found = children.read_file(path, code)
        child += rows
        problems += found
    child_release: dict = {}
    if path := path_of(manifest, NFHS_RELEASE["key"]):
        child_release, found = children.read_release(path)
        problems += found
    else:
        problems.append(f"{NFHS_RELEASE['key']}: not downloaded")
    child_before: dict = {}
    if path := path_of(manifest, NFHS_NEW_RELEASE["key"]):
        rows, child_before, found = children.read_new_release(path)
        child += rows
        problems += found
    else:
        problems.append(f"{NFHS_NEW_RELEASE['key']}: not downloaded")
    population = projections.read(path_of(manifest, PROJECTIONS["key"]))
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "sources": {k: {"url": v["url"], "sha256": v["sha256"], "fetched_at": v["fetched_at"], "records": v.get("records")}
                    for k, v in sorted(manifest.items())},
        "time": time, "release": release, "children": child, "child_release": child_release, "child_before": child_before,
        "population": population, "problems": problems + population["problems"],
    }


def whole(v: float | None) -> int | None:
    """Every figure here is published as a whole number, of minutes or of thousands of people."""
    return None if v is None else int(v)


def site_json(ds: dict) -> dict:
    activities: dict[str, str] = {}  # code -> name: the nine major divisions ('1') and their divisions ('11')
    time: dict = defaultdict(dict)  # "2024|15-59|all|female" -> code -> minutes
    for r in ds["time"]:
        if r["level"] == "group":
            continue
        activities[r["code"]] = r["activity"]
        time["|".join((r["year"], r["age"], r["sector"], r["sex"]))][r["code"]] = whole(r["minutes"])
    states: dict = defaultdict(dict)  # state -> year -> thousands
    for r in ds["population"]["states"]:
        states[r["state"]][r["year"]] = states[r["state"]].get(r["year"], 0) + whole(r["persons"])
    child: dict = defaultdict(lambda: defaultdict(dict))  # state -> "2019-21|all" -> measure -> %
    for r in ds["children"]:
        if r["percent"] is not None:
            child[r["state"]][f"{r['round']}|{r['sector']}"][r["measure"]] = r["percent"]
    return {
        "description": "How Indians spend their day (MoSPI's Time Use Survey), India's population by age and state (official "
                       "projections for 2011 to 2036, based on the 2011 Census) and young children's growth and anaemia (National "
                       "Family Health Survey).",
        "generated_at": ds["generated_at"],
        "sources": ds["sources"],
        "time_use": {"surveys": list(SURVEYS), "ages": list(AGES), "activities": dict(sorted(activities.items())),
                     "minutes": {k: dict(sorted(v.items())) for k, v in sorted(time.items())}},
        "ages": {"groups": projections.AGE_GROUPS,
                 "years": {y: {sex: [whole(g[a][i]) for a in projections.AGE_GROUPS] for i, sex in ((1, "male"), (2, "female"))}
                           for y, g in ds["population"]["ages"].items() if not set(projections.AGE_GROUPS) - set(g)}},
        "states": dict(sorted(states.items())),
        "children": {"rounds": [*NFHS_ROUNDS.values(), NFHS_NEW_ROUND], "states": {s: dict(sorted(v.items())) for s, v in sorted(child.items())}},
    }


def write_csv(name: str, fields: list[str], rows: list[dict]) -> None:
    with open(DATA / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: whole(v) if isinstance(v, float) else v for k, v in r.items()} for r in rows)
    log.info(f"{name}: {len(rows)} rows")


def main() -> dict:
    ds = assemble()
    DATA.mkdir(parents=True, exist_ok=True)
    write_csv("time_use.csv", ["year", "age", "sector", "sex", "level", "code", "activity", "minutes", "minutes_as_printed"], ds["time"])
    write_csv("population_ages.csv", ["year", "age", "persons_000", "male_000", "female_000"],
              [{"year": y, "age": a, "persons_000": v[0], "male_000": v[1], "female_000": v[2]}
               for y, groups in ds["population"]["ages"].items() for a, v in groups.items()])
    write_csv("population_states.csv", ["state_as_printed", "year", "persons_000", "male_000", "female_000"],
              [{"state_as_printed": r["printed"], "year": r["year"], **{f"{k}_000": r[k] for k in ("persons", "male", "female")}}
               for r in ds["population"]["states"]])
    with open(DATA / "child_health.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["round", "state", "sector", "measure", "percent", "percent_as_printed"])
        w.writeheader()
        w.writerows(sorted(ds["children"], key=lambda r: (r["measure"], r["round"], r["state"], r["sector"])))
    log.info(f"child_health.csv: {len(ds['children'])} rows")
    write_csv("sources.csv", ["key", "url", "sha256", "fetched_at", "records"], [{"key": k, **v} for k, v in ds["sources"].items()])
    (DATA / "people.json").write_text(json.dumps(site_json(ds), ensure_ascii=False, separators=(",", ":")) + "\n")
    log.info(f"people.json written; {len(ds['problems'])} problems")
    return ds


if __name__ == "__main__":
    pipeline_log.setup(__package__)
    main()
