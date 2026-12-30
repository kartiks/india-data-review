"""The checks pass on the committed sources, and each one fails when a figure it looks at is changed."""

import copy

import pytest
from pipeline_common.report import Report

from people_pipeline import build, checks


@pytest.fixture(scope="module")
def ds():
    return build.assemble()


def failures(check, ds) -> list[str]:
    report = Report("test")
    check(ds, report)
    return [f for s in report.sections for f in s.failures]


ALL = (checks.check_read, checks.check_day, checks.check_between, checks.check_release, checks.check_not_swapped,
       checks.check_states, checks.check_ages)


def test_the_committed_sources_pass(ds, tmp_path):
    for check in ALL:
        assert failures(check, ds) == [], check.__name__
    assert checks.main(ds, tmp_path) == 0
    assert (tmp_path / "validation_summary.json").exists()


def test_the_figures_the_pages_open_with(ds):
    site = build.site_json(ds)
    women, men = (site["time_use"]["minutes"][f"2024|15-59|all|{s}"] for s in ("female", "male"))
    assert (women["3"] + women["4"], men["3"] + men["4"], women["1"], men["1"]) == (341, 42, 86, 360)
    assert site["states"]["All India"]["2026"] == 1429511
    assert site["states"]["Dadra & Nagar Haveli & Daman & Diu"]["2024"] == 638 + 771
    assert len(site["states"]) == 37 and [len(v["male"]) for v in site["ages"]["years"].values()] == [17] * 6


def change_time(ds, by=0.0, **which):
    out = {**ds, "time": [dict(r) for r in ds["time"]]}
    row = next(r for r in out["time"] if all(r[k] == v for k, v in which.items()))
    row["minutes"] += by
    return out


def test_time_use_checks_notice_a_wrong_figure(ds):
    which = {"year": "2024", "age": "6+", "sector": "all", "sex": "female"}
    wrong = change_time(ds, 40, **which, code="9")
    assert any("the day adds up to" in f for f in failures(checks.check_day, wrong))
    assert any("major division 9 is" in f for f in failures(checks.check_day, wrong))
    assert failures(checks.check_release, wrong) and failures(checks.check_between, wrong)
    twice = {**ds, "time": ds["time"] + ds["time"][:1]}
    assert any("published 2 times" in f for f in failures(checks.check_day, twice))
    gone = {**ds, "time": [r for r in ds["time"] if r["year"] != "2019"]}
    assert len([f for f in failures(checks.check_day, gone) if "no figure for major division" in f]) == 27
    swapped = {**ds, "time": [{**r, "sex": {"male": "female", "female": "male"}.get(r["sex"], r["sex"])} for r in ds["time"]]}
    assert len(failures(checks.check_not_swapped, swapped)) == 36
    assert failures(checks.check_release, {**ds, "release": {}}) == ["nothing to compare"]


def test_population_checks_notice_a_wrong_figure(ds):
    wrong = copy.deepcopy(ds)
    row = next(r for r in wrong["population"]["states"] if r["printed"] == "KERALA" and r["year"] == "2020")
    row["persons"] *= 1.2
    found = failures(checks.check_states, wrong)
    assert any(f.startswith("KERALA, 2020: men and women") for f in found)
    assert any(f.startswith("2020: the states add up") for f in found) and any("KERALA: +" in f for f in found)
    groups = wrong["population"]["ages"]["2026"]
    groups["0-4"], groups["5-9"] = groups["5-9"], groups["0-4"]  # the total stays right: only Table 19 can tell
    assert any("Table 19 says" in f for f in failures(checks.check_ages, wrong))
    groups["Total"] = tuple(v * 1.02 for v in groups["Total"])
    found = failures(checks.check_ages, wrong)
    assert any("ages add up to" in f for f in found) and any("on 1 March" in f for f in found)
