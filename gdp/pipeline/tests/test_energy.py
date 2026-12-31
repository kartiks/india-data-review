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


def balance(year="2023-24") -> tuple[list[dict], list[dict]]:
    """A year of coal alone: 1,000 supplied and 700 used, 100 by each user."""
    supplied = [supply(flow, fuel, v, year) for flow, v in (("Production", "900"), ("Import ", "100"), ("Total primary supply", "1000")) for fuel in ("Coal ", "Total")]
    supplied += [supply("International marine bunkers", "Coal ", None, year), supply("Production", "Coal ", "37.7", year, unit="PetaJoule")]
    users = [("Industry     ", "Iron and steel  ", 100), ("Industry     ", None, 100), ("Transport     ", None, 100), ("Non-energy use     ", None, 100),
             *(("Other     ", sub, 100) for sub in ("Residential", "Commercial and public services", "Agriculture/forestry", "Non-specified (other)")), ("Other     ", None, 400),
             ("Final consumption", None, 700)]
    return supplied, [*(use(name, sub, fuel, str(v), year) for name, sub, v in users for fuel in ("Coal ", "Total")), use("Electricity output in GWh", None, "Hydro Power", "5", year)]


SUPPLY, USE = balance()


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
                                       "use": {u: {"coal": 0.1} for u in ("industry", "transport", "homes", "services", "farming", "other", "materials")}}}


@pytest.mark.parametrize("i, changed, message", [
    (0, supply("Production", "Coal ", "950"), "the parts add up to"),
    (0, supply("Production", "Peat", "900"), "not understood"),
    (0, supply("Production", "Coal ", "9OO"), "is not a number"),
])
def test_a_wrong_supply_figure_fails(area, i, changed, message):
    _, failures = area([changed if k == i else r for k, r in enumerate(SUPPLY)], USE)
    assert any(message in f for f in failures)


def test_use_that_does_not_fit_supply_fails(area):
    _, failures = area(SUPPLY, [{**r, "value": str(int(r["value"]) * 2)} for r in USE])
    assert any("1.4 Mtoe of coal used, 1.0 supplied" in f for f in failures) and any("does not reach a user" in f for f in failures)


@pytest.mark.parametrize("name", ["Residential", "Agriculture/forestry", "Iron and steel  "])
def test_a_user_with_a_new_name_is_reported(area, name):
    _, failures = area(SUPPLY, [{**r, "sub_sector": "New name"} if r["sub_sector"] == name else r for r in USE])
    assert any("New name" in f and "not understood" in f for f in failures)


def test_a_gap_between_years_and_an_old_provisional_year_fail(area):
    years = [balance(y) for y in ("2020-21(P)", "2022-23(P)", "2023-24(P)")]
    ds, failures = area(sum((s for s, _ in years), []), sum((u for _, u in years), []))
    assert failures == ["2022-23: the year before it is missing", "2020-21: provisional, but not one of the latest two years"]
    assert ds["waiting"] == []


def test_a_newest_year_published_in_part_waits(area):
    new_supply, new_use = balance("2024-25(P)")
    for part in ([], [r for r in new_use if r["major_consuming_sector"].strip() == "Industry"]):
        ds, failures = area(SUPPLY + new_supply, USE + part)
        assert failures == [] and list(ds["years"]) == ["2023-24"] and ds["waiting"] == ["2024-25"]


def test_an_older_year_without_a_user_fails(area):
    new_supply, new_use = balance("2024-25")
    _, failures = area(SUPPLY + new_supply, [r for r in USE if r["major_consuming_sector"].strip() != "Transport"] + new_use)
    assert "2023-24: a flow or a user is missing" in failures


def test_figures_repeated_from_another_year_are_listed(area, tmp_path):
    new_supply, new_use = balance("2024-25")
    area(SUPPLY + new_supply, USE + new_use)
    report = Report("test")
    energy_checks.check(report)
    assert "Transport, Coal: 100.00 KToE in 2023-24, 2024-25" in report.sections[-1].notes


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


def test_a_failed_refresh_keeps_both_files_and_does_not_stop_the_rest(tmp_path, monkeypatch, caplog):
    for name, path in (("ROOT", ""), ("RAW", "sources/raw"), ("SNAPSHOTS", "sources/snapshots"), ("MANIFEST", "sources/manifest.json")):
        monkeypatch.setattr(fetch, name, tmp_path / path)
    answers = {"energy/supply": SUPPLY, "energy/consumption": []}
    monkeypatch.setattr(fetch, "fetch_pages", lambda url, what: answers[what])
    manifest: dict = {}
    with pytest.raises(RuntimeError, match="no rows"):  # nothing saved yet: there is nothing to fall back on
        fetch.refresh("energy balance", fetch.fetch_energy, fetch.ENERGY_KEYS, manifest, False)
    assert manifest == {}
    answers["energy/consumption"] = USE
    fetch.refresh("energy balance", fetch.fetch_energy, fetch.ENERGY_KEYS, manifest, False)
    saved = (fetch.RAW / "energy/supply.json").read_bytes()
    answers |= {"energy/supply": SUPPLY + balance("2024-25")[0], "energy/consumption": []}
    fetch.refresh("energy balance", fetch.fetch_energy, fetch.ENERGY_KEYS, manifest, True)
    assert (fetch.RAW / "energy/supply.json").read_bytes() == saved and "the saved files are kept" in caplog.text
