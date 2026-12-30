"""Reading the National Family Health Survey's figures on children: MoSPI's data service, and the Health Ministry's press release."""

import json
import re
from html import unescape
from pathlib import Path

from pipeline_common.numbers import number

from .sources import CHILD_MEASURES, MERGED, NFHS_NEW_ROUND, NFHS_ROUNDS

SECTORS = {"Rural": "rural", "Urban": "urban", "Rural + Urban (Combined)": "all"}
MISSING = {"NA", "*"}  # not available, and based on fewer than 25 children
# (round, state, sector) not read, with the reason (also in people/README.md)
LEFT_OUT = {("2015-16", "Delhi", "rural"): "printed as 0.6% wasted and 1.3% underweight, against 16% and 27% in all Delhi: too few children"}
# States as the site names them, where the survey's name differs. Round 4 came before Dadra & Nagar Haveli and Daman & Diu were
# one territory, and rates cannot be added up without the number of children, so the site shows neither for that round.
STATE_NAMES = {"Andaman & N. Islands": "Andaman & Nicobar Islands", "Puduchery": "Puducherry", "Dadra & Nagar Haveli and Daman & Diu": MERGED}
RELEASE = re.compile(r"Stunting has declined from (\d+) per ?cent to (\d+) per ?cent, wasting from (\d+) per ?cent to (\d+) per ?cent "
                     r"and underweight from (\d+) per ?cent to (\d+) per ?cent")


# The 2023-24 release: the figure of 2019-21, then the new one
NEW_RELEASE = {
    "stunted": re.compile(r"Stunting \(low height for age\) among children under five years declined substantially from ([\d.]+)% to ([\d.]+)%"),
    "underweight": re.compile(r"underweight prevalence in under five children also registered a marginal decline from ([\d.]+)% to ([\d.]+)%"),
}


def text_of(path: Path) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", path.read_text())))


def read_file(path: Path, indicator: int) -> tuple[list[dict], list[str]]:
    """The rows on our measures: {round, state, sector, measure, percent, percent_as_printed}."""
    names = {name: m for m, (code, name) in CHILD_MEASURES.items() if code == indicator}
    rows, problems = [], []
    for r in json.loads(path.read_text())["rows"]:
        m = re.fullmatch(r"(.*?)[\d, ]* \(%\)", r["sub_indicator"].strip())
        measure = names.get(m[1].strip()) if m else None
        if measure is None:
            continue
        printed = str(r["value"]).strip()
        value = number(printed)
        if r["sector"] not in SECTORS or r["survey"] not in NFHS_ROUNDS or (value is None and printed not in MISSING):
            problems.append(f"children, {measure}: row not understood: {r['state']}, {r['sector']}, {r['survey']}, {printed!r}")
            continue
        if (NFHS_ROUNDS[r["survey"]], r["state"], SECTORS[r["sector"]]) in LEFT_OUT:
            value = None
        rows.append({"round": NFHS_ROUNDS[r["survey"]], "state": STATE_NAMES.get(r["state"], r["state"]), "sector": SECTORS[r["sector"]],
                     "measure": measure, "percent": value, "percent_as_printed": "" if value is not None else printed})
    return rows, problems


def read_release(path: Path) -> tuple[dict[tuple[str, str], int], list[str]]:
    """The press release's All India figures: {(round, measure): whole %}."""
    m = RELEASE.search(text_of(path))
    if not m:
        return {}, ["press release on the family health survey: the sentence on stunting was not found"]
    rounds, measures = list(NFHS_ROUNDS.values()), ("stunted", "wasted", "underweight")
    return {(rounds[i % 2], measures[i // 2]): int(v) for i, v in enumerate(m.groups())}, []


def read_new_release(path: Path) -> tuple[list[dict], dict[str, float], list[str]]:
    """The 2023-24 round's rows for All India, and the 2019-21 figures the release compares them with: {measure: %}."""
    rows, before, problems, text = [], {}, [], text_of(path)
    for measure, sentence in NEW_RELEASE.items():
        if not (m := sentence.search(text)):
            problems.append(f"press release on the {NFHS_NEW_ROUND} family health survey: the sentence on {measure} children was not found")
            continue
        before[measure] = float(m[1])
        rows.append({"round": NFHS_NEW_ROUND, "state": "All India", "sector": "all", "measure": measure, "percent": float(m[2]), "percent_as_printed": ""})
    return rows, before, problems
