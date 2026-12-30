"""Which annual figures go on the site while MoSPI publishes a new survey year in stages."""

import json

import pytest
from conftest import failures_of, run_check

from jobs_prices_pipeline import common, years
from jobs_prices_pipeline.checks import jobs


def notes_of(check, ds) -> list[str]:
    return [n for s in run_check(check, ds).sections for n in s.notes]


def rates(year, ur=5.0, state="All India", **kw):
    return {"frequency": "annual", "year": year, "year_type": "Calendar Year", "period": "", "state": state, "sector": "urban",
            "gender": "person", "age": "15 years and above", "status": "PS+SS", "religion": "all", "social_group": "all",
            "education": "all", "lfpr": 50.0, "wpr": 47.5, "ur": ur, "left_out": "", **kw}


def value(year, state="All India", v=1.0, **kw):
    return {"frequency": "annual", "year": year, "year_type": "Calendar Year", "period": "", "state": state, "sector": "urban",
            "gender": "person", "status": "PS+SS", "value": v, **kw}


def plfs_of(rate_rows, workers=(), earnings=(), conditions=()):
    return {"rates": list(rate_rows), "distribution": [value(y, breakdown="industry_section", category="A") for y in workers],
            "earnings": [value(y, kind="regular") for y in earnings],
            "conditions": [value(y, condition="1.no contract", year_type="Agriculture Year") for y in conditions]}


@pytest.fixture(autouse=True)
def _needs(monkeypatch):
    """The made-up data has only the headline rates, one breakdown and one kind of earnings."""
    monkeypatch.setattr(years, "NEEDED", dict.fromkeys(years.GROUPS, set()))


def shown_years(p):
    return {name: sorted({r["year"] for r in rows}) for name, rows in years.shown(p).items() if rows}


def read(p, manifest=()):
    return {**p, "incomplete": years.incomplete(p, dict(manifest))}


def test_a_new_year_waits_until_it_is_complete():
    both = ["2024", "2025"]
    p = read(plfs_of([rates("2024"), rates("2025", ur=None, wpr=None)], both[:1], both[:1]))  # participation first
    assert p["incomplete"] == [
        {"group": "rates", "year": "2025", "lacks": ["unemployment", "worker ratio"], "held": True, "since": ""}]
    assert shown_years(p) == {"rates": ["2024"], "workers": ["2024"], "earnings": ["2024"]}
    assert failures_of(jobs.check_years, {"plfs": p}) == []
    assert notes_of(jobs.check_years, {"plfs": p}) == [
        "Not on the site yet: rates, 2025: some or all missing of unemployment; worker ratio"]

    p = read(plfs_of([rates("2024"), rates("2025")], both, both[:1]))  # the rates are complete, earnings to come
    assert shown_years(p) == {"rates": both, "workers": ["2024"], "earnings": ["2024"]}
    p = read(plfs_of([rates("2024"), rates("2025")], both, both, ["2022-23", "2023-24"]))
    assert p["incomplete"] == [] and shown_years(p) == {
        "rates": both, "workers": both, "earnings": both, "conditions": ["2022-23", "2023-24"]}

    # every figure of the new year blank, or only the weekly status, which the site does not show
    for row in (rates("2025", ur=None, wpr=None, lfpr=None), rates("2025", status="CWS")):
        assert shown_years(read(plfs_of([rates("2024"), row]))) == {"rates": ["2024"]}


def test_a_breakdown_or_many_states_to_come_hold_a_year_back_but_not_one_small_area():
    states = [f"State {i}" for i in range(20)]
    before = [rates("2024"), rates("2024", education="7.graduate"), *(rates("2024", state=s) for s in states)]

    def lacks(*new):
        return [x["lacks"] for x in years.incomplete(plfs_of([*before, *new]), {})]

    graduates = rates("2025", education="7.graduate")
    assert lacks(rates("2025"), graduates, *(rates("2025", state=s) for s in states[1:])) == []
    assert lacks(rates("2025"), graduates, *(rates("2025", state=s) for s in states[5:])) == [
        ["participation", "unemployment", "worker ratio"]]
    assert lacks(rates("2025"), *(rates("2025", state=s) for s in states)) == [
        ["participation (education)", "unemployment (education)", "worker ratio (education)"]]
    zero = plfs_of([], earnings=["2024", "2025"])
    zero["earnings"][1]["value"] = 0.0  # MoSPI's stand-in for no figure, not a pay of nothing
    assert [x["lacks"] for x in years.incomplete(zero, {})] == [["earnings (regular)"]]


def test_a_year_that_loses_figures_or_is_followed_by_another_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "ROOT", tmp_path)
    gap = [rates("2023"), rates("2024", ur=None), rates("2025")]
    p = read(plfs_of(gap))
    assert [(x["year"], x["held"]) for x in p["incomplete"]] == [("2024", False)]
    assert len(failures_of(jobs.check_years, {"plfs": p})) == 1
    assert shown_years(p) == {"rates": ["2023", "2024", "2025"]}  # nothing is published: the check fails

    def manifest(value):  # an earlier download of the unemployment rates
        row = {"year": "2025", "year_type": "Calendar Year", "state": "All India", "sector": "urban", "gender": "person",
               "AgeGroup": "15 years and above", "weekly_status": "PS+SS", "religion": "all", "socialGroup": "all",
               "General_Education": "all", "indicator": "UR", "unit": "%", "value": value}
        (tmp_path / "old.json").write_text(json.dumps({"query": {"indicator_code": 3}, "rows": [row]}))
        return {"plfs/annual/ind03": {"file": "x.json", "fetched_at": "2026-03-09T01:00:00+00:00",
                                      "history": [{"file": "old.json", "fetched_at": "2026-03-02T01:00:00+00:00"}]}}

    lost = plfs_of([rates("2024"), rates("2025", ur=None, source="plfs/annual/ind01 plfs/annual/ind03")])
    assert [x["held"] for x in years.incomplete(lost, manifest("5"))] == [False]
    (blank,) = years.incomplete(lost, manifest("NaN"))  # it had none either
    assert blank["held"] and blank["since"] == "2026-03-02"
    old = manifest("NaN")
    del old["plfs/annual/ind03"]["history"]
    assert years.incomplete(lost, old)[0]["since"] == "2026-03-09"  # new in the current download
    old["plfs/annual/ind01"] = {"file": "y.json", "fetched_at": "2026-02-02T01:00:00+00:00"}  # the first file with the year
    old["plfs/annual/ind04"] = {"file": "z.json", "fetched_at": "2026-01-01T01:00:00+00:00"}  # one that is not about rates
    assert years.incomplete(lost, old)[0]["since"] == "2026-02-02"
    # listing the file in WITHDRAWN does not stop the build here
    monkeypatch.setattr(common, "WITHDRAWN", {"plfs/annual/ind03": {"year": "2024"}})
    assert years.incomplete(lost, manifest("NaN"))[0]["held"]


def test_a_missing_category_or_a_dropped_one(monkeypatch):
    def work(**categories):
        return {**plfs_of([]), "distribution": [value(y, breakdown="industry_section", category=c)
                                                for y, cs in categories.items() for c in cs]}

    p = read(work(**{"2024": "AB", "2025": "B"}))
    assert p["incomplete"][0]["lacks"] == ["workers by industry section: A"] and shown_years(p) == {"workers": ["2024"]}
    monkeypatch.setattr(years, "PLFS_DROPPED", {"workers by industry section: A": "2025"})
    assert shown_years(read(work(**{"2024": "AB", "2025": "B"}))) == {"workers": ["2024", "2025"]}
    assert len(read(work(**{"2023": "AB", "2024": "B", "2025": "B"}))["incomplete"]) == 1  # 2024: before it was dropped


def test_what_no_page_shows_does_not_hold_a_year_back():
    p = plfs_of([rates("2024"), rates("2024", age="All ages"), rates("2025")], ["2024", "2025"])
    p["distribution"].append(value("2024", breakdown="nco_division", category="Clerks"))
    assert years.incomplete(p, {}) == []
    # a rate left out for its value has been published, but not a zero in the place of one
    assert years.incomplete(plfs_of([rates("2024"), rates("2025", left_out="inconsistent")]), {}) == []
    zero = plfs_of([rates("2024"), rates("2025", ur=0.0, left_out="inconsistent")])
    assert [x["lacks"] for x in years.incomplete(zero, {})] == [["unemployment"]]


def test_a_part_no_year_has_any_more_and_the_first_year(monkeypatch):
    monkeypatch.setattr(years, "NEEDED", {**dict.fromkeys(years.GROUPS, set()), "rates": {"unemployment (religion)"}})
    p = plfs_of([rates("2024"), rates("2025")])
    assert [(x["year"], x["lacks"], x["held"]) for x in years.incomplete(p, {})] == [
        ("2024", ["unemployment (religion)"], False), ("2025", ["unemployment (religion)"], True)]
    monkeypatch.setattr(years, "NEEDED", dict.fromkeys(years.GROUPS, set()))
    assert [(x["year"], x["held"]) for x in years.incomplete(plfs_of([rates("2024", lfpr=None), rates("2025")]), {})] == [
        ("2024", False)]


def test_a_state_that_has_gone_is_named():
    before = [rates("2024"), *(rates("2024", state=f"State {i}") for i in range(20))]
    p = read(plfs_of([*before, rates("2025"), *(rates("2025", state=f"State {i}") for i in range(1, 20))]))
    assert p["incomplete"] == []
    assert years.states_gone(p) == ["rates, 2025: State 0 has no participation, unemployment, worker ratio"]
