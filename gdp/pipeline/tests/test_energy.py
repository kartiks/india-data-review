"""The energy balance: how rows are read and arranged, the checks, and its download (no network)."""

import json

import pytest
from pipeline_common import download
from pipeline_common.report import Report

from gdp_pipeline import energy, energy_checks, fetch


def supply(flow, fuel, value, year="2023-24", unit="KToE"):
    return {"types_of_flow_of_energy": "Energy Supply", "financial_year": year, "types_of_flow": flow, "commodity": fuel, "value": value, "unit": unit}


def use(sector, sub, fuel, value, year="2023-24", unit="KToE"):
    return {"types_of_flow_of_energy": "Energy Consumption", "financial_year": year, "major_consuming_sector": sector, "sub_sector": sub,
            "commodity": fuel, "value": value, "unit": unit}


SUPPLY = [supply("Production", "Coal ", "900"), supply("Import ", "Coal ", "100"), supply("Production", "Total", "900"), supply("Import ", "Total", "100"),
          supply("Total primary supply", "Coal ", "1000"), supply("Total primary supply", "Total", "1000"),
          supply("International marine bunkers", "Coal ", None), supply("Production", "Coal ", "37.7", unit="PetaJoule")]
USE = [use("Industry     ", "Iron and steel  ", "Coal ", "600"), use("Industry     ", "Iron and steel  ", "Total", "600"), use("Industry     ", None, "Coal ", "600"),
       use("Industry     ", None, "Total", "600"), use("Final consumption", None, "Coal ", "600"), use("Final consumption", None, "Total", "600"),
       use("Electricity output in GWh", None, "Hydro Power", "5")]


@pytest.fixture
def area(tmp_path, monkeypatch):
    """An area of its own, whose two tables a test sets."""
    monkeypatch.setattr(energy, "ROOT", tmp_path)
    monkeypatch.setattr(energy, "DATA", tmp_path)
    monkeypatch.setattr(energy_checks, "DATA", tmp_path)

    def run(supply_rows, use_rows):
        for name, rows in (("supply", supply_rows), ("consumption", use_rows)):
            (tmp_path / f"{name}.json").write_text(json.dumps({"rows": rows}))
        ds = energy.build({f"energy/{n}": {"file": f"{n}.json"} for n in ("supply", "consumption")})
        report = Report("test")
        energy_checks.check(report)
        return ds, [f for s in report.sections for f in s.failures]
    return run


def test_figures_are_arranged_in_million_tonnes(area):
    ds, failures = area(SUPPLY, USE)
    assert failures == []
    assert ds["years"] == {"2023-24": {"provisional": False, "supply": {"production": {"coal": 0.9}, "imports": {"coal": 0.1}, "supply": {"coal": 1.0}},
                                       "use": {"industry": {"coal": 0.6}}}}


@pytest.mark.parametrize("i, changed, message", [
    (0, supply("Production", "Coal ", "950"), "the parts add up to"),
    (0, supply("Production", "Peat", "900"), "not understood"),
    (0, supply("Production", "Coal ", "9OO"), "is not a number"),
])
def test_a_wrong_supply_figure_fails(area, i, changed, message):
    _, failures = area([changed if k == i else r for k, r in enumerate(SUPPLY)], USE)
    assert any(message in f for f in failures)


def test_use_that_does_not_fit_supply_fails(area):
    _, failures = area(SUPPLY, [{**r, "value": "1100"} if r["value"] == "600" else r for r in USE])
    assert any("1.1 Mtoe of coal used, 1.0 supplied" in f for f in failures) and any("does not reach a user" in f for f in failures)


def test_a_gap_between_years_and_an_old_provisional_year_fail(area):
    older = [{**r, "financial_year": "2021-22(P)"} for r in SUPPLY]
    _, failures = area(SUPPLY + older, USE + [{**r, "financial_year": "2021-22(P)"} for r in USE])
    assert "2023-24: the year before it is missing" in failures and "2021-22: provisional, but not the latest year" in failures


def test_download_refuses_overlapping_pages_and_keeps_the_saved_file(tmp_path, monkeypatch):
    for name, path in (("ROOT", ""), ("RAW", "sources/raw"), ("SNAPSHOTS", "sources/snapshots"), ("MANIFEST", "sources/manifest.json")):
        monkeypatch.setattr(fetch, name, tmp_path / path)
    answers = {"energy/supply": SUPPLY, "energy/consumption": USE}
    monkeypatch.setattr(fetch, "fetch_pages", lambda url, what: answers[what])
    manifest: dict = {}
    fetch.fetch_energy(manifest, False)
    saved = (fetch.RAW / "energy/supply.json").read_bytes()
    assert json.loads(saved)["rows"] == SUPPLY and manifest["energy/supply"]["records"] == len(SUPPLY)
    answers["energy/supply"] = SUPPLY + SUPPLY[:1]
    fetch.fetch_energy(manifest, False)  # nothing is missing: nothing is asked for
    with pytest.raises(download.RecordsDropped):
        fetch.fetch_energy(manifest, True)
    answers["energy/supply"] = [{**r, "types_of_flow_of_energy": "Energy Indicators"} for r in SUPPLY]
    with pytest.raises(RuntimeError, match="asked for types_of_flow_of_energy"):
        fetch.fetch_energy(manifest, True)
    assert (fetch.RAW / "energy/supply.json").read_bytes() == saved
