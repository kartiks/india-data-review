"""The World Bank's figures: how they are downloaded, arranged and checked (no network)."""

import json
import re

import pytest
from pipeline_common import download
from pipeline_common.report import Report

from gdp_pipeline import fetch, world, world_checks

YEARS = [str(y) for y in range(1990, 1994)]
LISTED = [{"id": "IND", "iso2Code": "IN", "name": "India", "region": {"id": "SAS", "value": "South Asia"}, "capitalCity": "New Delhi"},
          {"id": "VNM", "iso2Code": "VN", "name": "Viet Nam", "region": {"id": "EAS", "value": "East Asia"}, "capitalCity": "Hanoi"},
          {"id": "WLD", "iso2Code": "1W", "name": "World", "region": {"id": "NA", "value": "Aggregates"}, "capitalCity": ""}]
GDP = {"IN": [100, 110, 121, 133.1], "VN": [200, 200, 200, 200], "1W": [150, 155, 160.5, 166.55]}
PEOPLE = {"IN": [10] * 4, "VN": [10] * 4, "1W": [20] * 4}
LONG_RUN = [{"year": f"{y}-{(int(y) + 1) % 100}", "series": "2011-12", "growth": {"real": 10.0}} for y in YEARS]


def answer(rows, pages=1, total=None):
    return json.dumps([{"page": 1, "pages": pages, "total": len(rows) if total is None else total}, rows]).encode()


def figures(code, values):
    names = {c["iso2Code"]: c["name"] for c in LISTED}
    return [{"indicator": {"id": code, "value": ""}, "country": {"id": c, "value": names.get(c, c)}, "date": y, "value": v}
            for c, vs in values.items() for y, v in [*zip(YEARS, vs), ("1994", None)]]


@pytest.fixture
def bank(tmp_path, monkeypatch):
    """A World Bank whose answers a test can change, and an area of its own to save them in."""
    for name, path in (("ROOT", ""), ("RAW", "sources/raw"), ("SNAPSHOTS", "sources/snapshots"), ("MANIFEST", "sources/manifest.json")):
        monkeypatch.setattr(fetch, name, tmp_path / path)
    monkeypatch.setattr(world, "ROOT", tmp_path)
    monkeypatch.setattr(world, "DATA", tmp_path)
    monkeypatch.setattr(world, "FULL", 2)
    monkeypatch.setattr(world_checks, "DATA", tmp_path)
    answers = {"countries": answer(LISTED), "NY.GDP.PCAP.PP.KD": answer(figures("NY.GDP.PCAP.PP.KD", GDP)), "SP.POP.TOTL": answer(figures("SP.POP.TOTL", PEOPLE))}

    def get(url):
        code = re.search(r"indicator/([\w.]+)", url)
        return answers[code[1] if code else "countries"]
    monkeypatch.setattr(fetch, "get", get)
    return answers


def checked(long_run=LONG_RUN):
    report = Report("test")
    world_checks.check({"long_run": long_run}, report)
    return [f for s in report.sections for f in s.failures], [n for s in report.sections for n in s.notes]


def test_countries_are_arranged_without_groups(bank):
    manifest: dict = {}
    fetch.fetch_world(manifest, False)
    fetch.write_manifest(manifest)
    ds = world.build(manifest)
    assert ds["years"] == YEARS and ds["source_problems"] == []
    assert {code: c["name"] for code, c in ds["countries"].items()} == {"IND": "India", "VNM": "Vietnam"}
    assert ds["countries"]["IND"]["gdp_per_person"] == {"1990": 100, "1991": 110, "1992": 121, "1993": 133}
    assert (world.DATA / "world.csv").read_text().splitlines()[:2] == ["code,country,year,gdp_per_person,people", "IND,India,1990,100,10"]
    assert checked() == ([], [])


@pytest.mark.parametrize("code, wrong, message", [
    ("SP.POP.TOTL", PEOPLE | {"IN": [10, 10, 10, 1]}, "1993: people of all countries comes to 11"),
    ("NY.GDP.PCAP.PP.KD", GDP | {"VN": [200, 200, 200, 2]}, "1993: GDP per person of all countries comes to"),
    ("NY.GDP.PCAP.PP.KD", GDP | {"IN": [100, 110, 121, 121]}, "1993-94: GDP grew 0.0% in the World Bank's figures, 10.0% in MoSPI's"),
    ("NY.GDP.PCAP.PP.KD", GDP | {"XX": [1, 1, 1, 1]}, "XX (XX) is not in the list of countries"),
])
def test_wrong_figures_fail(bank, code, wrong, message):
    bank[code] = answer(figures(code, wrong))
    manifest: dict = {}
    fetch.fetch_world(manifest, False)
    fetch.write_manifest(manifest)
    world.build(manifest)
    assert any(message in f for f in checked()[0])


def test_a_small_difference_from_mospi_is_listed(bank):
    manifest: dict = {}
    fetch.fetch_world(manifest, False)
    fetch.write_manifest(manifest)
    world.build(manifest)
    failures, notes = checked([{**r, "growth": {"real": 11.0}} for r in LONG_RUN])
    assert failures == [] and notes[0] == "1991-92: GDP grew 10.0% in the World Bank's figures, 11.0% in MoSPI's 2011-12 series"


@pytest.mark.parametrize("bad, error", [
    (answer(figures("SP.POP.TOTL", PEOPLE), pages=2), download.RecordsDropped),
    (answer(figures("SP.POP.TOTL", PEOPLE), total=99), download.RecordsDropped),
    (answer(figures("SP.POP.TOTL", {"IN": [10] * 4})), download.RecordsDropped),
    (answer(figures("SP.DYN.LE00.IN", PEOPLE)), RuntimeError),
    (json.dumps([{"message": [{"id": "120", "value": "Invalid indicator"}]}]).encode(), RuntimeError),
])
def test_a_bad_answer_keeps_every_saved_file(bank, bad, error, caplog):
    manifest: dict = {}
    fetch.fetch_world(manifest, False)
    saved = {key: (fetch.ROOT / manifest[key]["file"]).read_bytes() for key in fetch.WORLD_KEYS}
    bank["NY.GDP.PCAP.PP.KD"] = answer(figures("NY.GDP.PCAP.PP.KD", GDP | {"IN": [1, 2, 3, 4]}))  # a good answer to one question alone is not saved
    bank["SP.POP.TOTL"] = bad
    with pytest.raises(error):
        fetch.fetch_world(manifest, True)
    fetch.refresh("World Bank figures", fetch.fetch_world, fetch.WORLD_KEYS, manifest, True)
    assert "World Bank figures not refreshed, the saved files are kept" in caplog.text
    assert saved == {key: (fetch.ROOT / manifest[key]["file"]).read_bytes() for key in fetch.WORLD_KEYS}
