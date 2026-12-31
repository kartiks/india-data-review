"""Reading MoSPI's Time Use Survey: the data service's answers and the press release's Table 3."""

import json
import re
from html import unescape
from pathlib import Path

from pipeline_common.numbers import number

SECTORS = {"Rural": "rural", "Urban": "urban", "Combined": "all"}
SEXES = {"Male": "male", "Female": "female", "Person": "person"}
# '(Major Division: 1) Employment and related activities', '(Division: 11) ...', '(111) ...' (a group of a division)
ACTIVITY = re.compile(r"\((?:(Major Division|Division): )?(\d+)\) (.+)")
LEVELS = {"Major Division": "major", "Division": "division", None: "group"}
MISSING = {"nan", "-", ""}  # as the data service writes a figure that was not published
# How the press release names the nine major divisions, in order
RELEASE_ACTIVITIES = (
    "Employment and related activities", "Production of goods for own final use",
    "Unpaid domestic services for household members", "Unpaid caregiving services for household members",
    "Unpaid volunteer, trainee and other unpaid work", "Learning",
    "Socializing and communication, community participation and religious practice",
    "Culture, leisure, mass-media and sports practices", "Self-care and maintenance",
)
RELEASE_COLUMNS = (("rural", "person"), ("urban", "person"), ("all", "person"), ("all", "male"), ("all", "female"), ("all", "person"))


def read_file(path: Path, year: str, age: str) -> tuple[list[dict], list[str]]:
    """The rows of one answer: {year, age, sector, sex, level, code, activity, minutes, minutes_as_printed}."""
    rows, problems = [], []
    for r in json.loads(path.read_text())["rows"]:
        m = ACTIVITY.fullmatch(r["icatus_activity"].strip())
        if not m or r["sector"] not in SECTORS or r["gender"] not in SEXES:
            problems.append(f"time use {year}, {age}: row not understood: {r['icatus_activity']!r}, {r['sector']}, {r['gender']}")
            continue
        printed = str(r["value"]).strip()
        minutes = number(printed)
        if minutes is None and printed not in MISSING:
            problems.append(f"time use {year}, {age}: {r['icatus_activity']!r} printed as {printed!r}")
        rows.append({"year": year, "age": age, "sector": SECTORS[r["sector"]], "sex": SEXES[r["gender"]], "level": LEVELS[m[1]],
                     "code": m[2], "activity": m[3], "minutes": minutes, "minutes_as_printed": "" if minutes is not None else printed})
    return rows, problems


def read_release(path: Path) -> tuple[dict[tuple[str, str], list[float]], list[str]]:
    """Table 3 of the press release: {(sector, sex): each major division's share of the day, in %}, ages 6 and over."""
    text = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", path.read_text())))
    table = text.partition("Table 3: Percentage share of total time in different activities in a day per person of age 6 years and above")[2]
    if not table:
        return {}, ["press release: Table 3 not found"]
    out: dict[tuple[str, str], list[float]] = {c: [] for c in RELEASE_COLUMNS}
    problems = []
    for name in RELEASE_ACTIVITIES:
        m = re.search(re.escape(name) + r"((?: \d+\.\d){6})(?= )", table)
        if not m:
            problems.append(f"press release, Table 3: no row {name!r}")
            continue
        for column, value in dict(zip(RELEASE_COLUMNS, m[1].split())).items():
            out[column].append(float(value))
    return out, problems
