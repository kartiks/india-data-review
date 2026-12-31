"""Checks on what build.py read. A failure stops the site from building (data/validation_summary.json).

Time use:
- every figure is understood, and every survey, age, area and sex has the nine major divisions;
- a day adds up to 1,440 minutes, and each activity to its parts, at every level (figures are whole minutes, so each may be
  off by its rounding);
- a figure for all persons lies between men's and women's, and one for all India between villages' and towns';
- the 2024 figures for ages 6 and over agree with Table 3 of MoSPI's press release;
- women's unpaid housework is far above men's, and men's paid work above women's: the data service has swapped the two
  before (jobs-prices).
Population:
- every page of the three tables is laid out as expected and read in full;
- men and women add up to persons, ages to the printed total, and states to India;
- the states change smoothly from year to year; the shares in Table 19 follow from Table 18; and India on 1 March, by age,
  lies between the 1 October before and after.
Children (National Family Health Survey):
- both rounds have every measure for All India, and no figure is published twice or out of all proportion;
- a figure for villages and towns together lies between the two;
- the All India figures agree with the Health Ministry's press release, and the 2019-21 figures that its release on the 2023-24
  round compares with are the ones we have.
"""

import logging
from collections import defaultdict
from pathlib import Path

from pipeline_common.data_text import check_data_text
from pipeline_common.report import Report

from .build import DATA
from .projections import AGE_GROUPS
from .sources import AGES, CHILD_MEASURES, NFHS_ROUNDS, PRESS_RELEASE, SURVEYS

log = logging.getLogger(__name__)
INTRO = ("How Indians spend their day (MoSPI's Time Use Survey), India's population by age and state (official projections) and young "
         "children's growth and anaemia (National Family Health Survey). "
         "Every check is described in people/pipeline/people_pipeline/checks.py.")
DAY = 1440
HALF = 0.5  # a figure rounded to a whole number is off by at most this
MAX_YEARLY_CHANGE = 0.03  # Delhi grows fastest of the larger states, by about 2% a year
MAX_SMALL_CHANGE = 0.15  # states that had under ten lakh people in 2011: Daman & Diu is projected to grow by up to 13.5% a year
MAJOR = [str(i) for i in range(1, 10)]


def cell(k: tuple) -> str:
    return ", ".join(k)


def by_cell(ds: dict) -> dict[tuple, dict[str, float | None]]:
    """(year, age, sector, sex) -> activity code -> minutes. Codes of the three levels never clash (1, 11, 110)."""
    out: dict[tuple, dict[str, float | None]] = defaultdict(dict)
    for r in ds["time"]:
        out[(r["year"], r["age"], r["sector"], r["sex"])][r["code"]] = r["minutes"]
    return out


def check_read(ds: dict, report: Report) -> None:
    rows = len(ds["time"]) + len(ds["population"]["states"]) + sum(len(g) for g in ds["population"]["ages"].values())
    report.add("Every source is read in full", rows, ds["problems"])


def check_day(ds: dict, report: Report) -> None:
    cells, failures, checked = by_cell(ds), [], 0
    seen: dict[tuple, int] = defaultdict(int)
    for r in ds["time"]:
        seen[(r["year"], r["age"], r["sector"], r["sex"], r["code"])] += 1
    failures += [f"{cell(k)}: published {n} times" for k, n in seen.items() if n > 1]
    for year in SURVEYS:
        for age in AGES:
            for sector in ("rural", "urban", "all"):
                for sex in ("male", "female", "person"):
                    k, checked = (year, age, sector, sex), checked + 1
                    c = cells.get(k, {})
                    if missing := [m for m in MAJOR if c.get(m) is None]:
                        failures.append(f"{cell(k)}: no figure for major division {', '.join(missing)}")
                        continue
                    if abs((total := sum(c[m] for m in MAJOR)) - DAY) > HALF * len(MAJOR):
                        failures.append(f"{cell(k)}: the day adds up to {total:g} minutes")
                    for code, v in c.items():
                        parts = [x for part, x in c.items() if len(part) == len(code) + 1 and part.startswith(code) and x is not None]
                        if v is None or not (parts or len(code) == 1):
                            continue
                        checked += 1
                        if abs(sum(parts) - v) > HALF * (len(parts) + 1):
                            failures.append(f"{cell(k)}: activity {code} is {v:g} minutes, its parts {sum(parts):g}")
    report.add("Time use: a day adds up to 24 hours", checked, failures)


def check_between(ds: dict, report: Report) -> None:
    cells, failures, checked = by_cell(ds), [], 0
    for (year, age, sector, sex), c in cells.items():
        pairs = []
        if sex == "person":
            pairs.append(((year, age, sector, "male"), (year, age, sector, "female")))
        if sector == "all":
            pairs.append(((year, age, "rural", sex), (year, age, "urban", sex)))
        for a, b in pairs:
            for code, v in c.items():
                x, y = cells.get(a, {}).get(code), cells.get(b, {}).get(code)
                if None in (v, x, y):
                    continue
                checked += 1
                if not min(x, y) - 1 <= v <= max(x, y) + 1:
                    failures.append(f"{cell((year, age, sector, sex))}, activity {code}: {v:g} is outside {x:g} ({cell(a[2:])}) and {y:g} ({cell(b[2:])})")
    report.add("Time use: totals lie between their parts", checked, failures)


def check_release(ds: dict, report: Report) -> None:
    cells, failures, checked = by_cell(ds), [], 0
    for (sector, sex), shares in ds["release"].items():
        c = cells.get((PRESS_RELEASE["year"], "6+", sector, sex), {})
        for code, share in zip(MAJOR, shares):
            checked += 1
            ours = (c.get(code) or 0) / DAY * 100
            if abs(ours - share) > 0.05 + HALF / DAY * 100 + 1e-9:  # the share is rounded to 0.1, our minutes to 1
                failures.append(f"{sector}, {sex}, major division {code}: {ours:.2f}% of the day, press release {share}%")
    if not checked:
        failures.append("nothing to compare")
    report.add("Time use: agrees with MoSPI's press release", checked, failures)


def check_not_swapped(ds: dict, report: Report) -> None:
    cells, failures, checked = by_cell(ds), [], 0
    for year in SURVEYS:
        for age in AGES:
            for sector in ("rural", "urban", "all"):
                men, women = cells.get((year, age, sector, "male"), {}), cells.get((year, age, sector, "female"), {})
                checked += 2
                if not (women.get("3") or 0) > 3 * (men.get("3") or 0):
                    failures.append(f"{year}, {age}, {sector}: unpaid housework, women {women.get('3')}, men {men.get('3')} minutes")
                if not (men.get("1") or 0) > 1.5 * (women.get("1") or 0):
                    failures.append(f"{year}, {age}, {sector}: paid work, men {men.get('1')}, women {women.get('1')} minutes")
    report.add("Time use: men and women are not swapped", checked, failures)


def check_states(ds: dict, report: Report) -> None:
    failures, checked = [], 0
    series: dict[str, dict[str, dict]] = defaultdict(dict)
    for r in ds["population"]["states"]:
        checked += 1
        series[r["printed"]][r["year"]] = r
        if abs(r["male"] + r["female"] - r["persons"]) > 2:
            failures.append(f"{r['printed']}, {r['year']}: men and women add up to {r['male'] + r['female']:,.0f}, persons {r['persons']:,.0f}")
    india = series.pop("INDIA", {})
    for year, total in india.items():
        checked += 1
        parts = sum(s[year]["persons"] for s in series.values() if year in s)
        if abs(parts - total["persons"]) > 2 * len(series):  # the report rounds each state after the split
            failures.append(f"{year}: the states add up to {parts:,.0f} thousand, India is {total['persons']:,.0f}")
    for name, years in series.items():
        ordered = sorted(years)
        for a, b in zip(ordered, ordered[1:]):
            checked += 1
            change = years[b]["persons"] / years[a]["persons"] - 1
            limit = MAX_YEARLY_CHANGE if min(y["persons"] for y in years.values()) >= 1000 else MAX_SMALL_CHANGE
            if not -MAX_YEARLY_CHANGE <= change <= limit:
                failures.append(f"{name}: {change:+.1%} from {a} to {b}")
    report.add("Population: states add up to India and change smoothly", checked, failures)


def check_ages(ds: dict, report: Report) -> None:
    failures, checked = [], 0
    p = ds["population"]
    india = {r["year"]: r["persons"] for r in p["states"] if r["printed"] == "INDIA"}
    for year, groups in p["ages"].items():
        if set(AGE_GROUPS) - set(groups) or "Total" not in groups:
            continue  # reported by check_read
        total = groups["Total"]
        for i, sex in enumerate(("persons", "male", "female")):
            checked += 1
            if abs((parts := sum(groups[a][i] for a in AGE_GROUPS)) - total[i]) > HALF * (len(AGE_GROUPS) + 1):
                failures.append(f"{year}, {sex}: ages add up to {parts:,.0f} thousand, the total is {total[i]:,.0f}")
        for a, (persons, male, female) in groups.items():
            checked += 1
            if abs(male + female - persons) > 2:
                failures.append(f"{year}, {a}: men and women add up to {male + female:,.0f}, persons {persons:,.0f}")
        for a in AGE_GROUPS:
            for i, share in enumerate(p["shares"].get(year, {}).get(a, ())):
                checked += 1
                if abs(groups[a][i] / total[i] * 100 - share) > 0.051:
                    failures.append(f"{year}, {a}: {groups[a][i] / total[i]:.2%} of the total, Table 19 says {share}%")
        # 1 March of `year` falls between two figures of Table 14, which are for 1 October
        before, after = india.get(str(int(year) - 1)), india.get(year)
        if after is not None:
            checked += 1
            if not (before or 0) < total[0] < after:
                failures.append(f"{year}: {total[0]:,.0f} thousand on 1 March, {after:,.0f} on 1 October")
    report.add("Population: ages add up, and agree with the report's other tables", checked, failures)


def whole(v: float) -> int:
    """A share as the Health Ministry rounds it: to one decimal in its factsheets, then to a whole number (35.47 -> 35.5 -> 36)."""
    return int(round(v + 1e-9, 1) + 0.5)


def check_children(ds: dict, report: Report) -> None:
    failures, checked = [], 0
    d: dict[tuple, float | None] = {}
    for r in ds["children"]:
        k, v = (r["round"], r["state"], r["sector"], r["measure"]), r["percent"]
        checked += 1
        if k in d:
            failures.append(f"{cell(k)}: published twice")
        if v is not None and not 3 <= v <= 97:
            failures.append(f"{cell(k)}: {v}%")
        d[k] = v
    for (year, state, sector, measure), v in d.items():
        rural, urban = (d.get((year, state, s, measure)) for s in ("rural", "urban"))
        if sector == "all" and None not in (v, rural, urban):
            checked += 1
            if not min(rural, urban) - 0.1 <= v <= max(rural, urban) + 0.1:
                failures.append(f"{year}, {state}, {measure}: {v}% is outside {rural}% (rural) and {urban}% (urban)")
    for year in NFHS_ROUNDS.values():
        for measure in CHILD_MEASURES:
            checked += 1
            if d.get((year, "All India", "all", measure)) is None:
                failures.append(f"{year}, All India: no figure for {measure}")
    for (year, measure), published in ds["child_release"].items():
        checked += 1
        ours = d.get((year, "All India", "all", measure))
        if ours is None or whole(ours) != published:
            failures.append(f"{year}, All India, {measure}: {ours}%, press release {published}%")
    for measure, published in ds["child_before"].items():
        checked += 1
        ours = d.get(("2019-21", "All India", "all", measure))
        if ours is None or abs(round(ours + 1e-9, 1) - published) > 0.001:
            failures.append(f"2019-21, All India, {measure}: {ours}%, the release on 2023-24 says {published}%")
    if not ds["child_before"]:
        failures.append("no 2023-24 press release to compare with")
    if not ds["child_release"]:
        failures.append("no press release to compare with")
    report.add("Children: figures are in proportion, and agree with the Health Ministry's press release", checked, failures)


def main(ds: dict, out: Path | None = None) -> int:
    """Run every check on what build.assemble() returned, and write the report to out (default: people/data/)."""
    out = out or DATA
    report = Report(INTRO)
    for check in (check_read, check_day, check_between, check_release, check_not_swapped, check_states, check_ages, check_children):
        check(ds, report)
    check_data_text(out, report)
    return report.write(out)
