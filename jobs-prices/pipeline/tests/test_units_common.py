"""Reading the downloaded files: rows MoSPI withdrew are kept from the newest earlier download that has them."""

import json

import pytest

from jobs_prices_pipeline import common

KEY = "plfs/monthly/ind01"


@pytest.fixture
def area(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "ROOT", tmp_path)
    monkeypatch.setattr(common, "queries", lambda: [(KEY, "plfs/getData", {}), ("plfs/monthly/ind02", "plfs/getData", {})])
    monkeypatch.setattr(common, "WITHDRAWN", {KEY: {"year": "2026", "month": "March"}})
    return tmp_path


def write(root, path, rows):
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(json.dumps({"query": {}, "rows": rows}))
    return path


def row(month, v, year="2026"):
    return {"year": year, "month": month, "value": v}


def test_withdrawn_rows_come_from_the_newest_download_that_has_them(area):
    oldest = write(area, "sources/snapshots/a/x.json", [row("February", "1"), row("March", "old")])
    newer = write(area, "sources/snapshots/b/x.json", [row("February", "1"), row("March", "new")])
    no_march = write(area, "sources/snapshots/c/x.json", [row("February", "1")])
    current = write(area, "sources/raw/x.json", [row("February", "2")])
    manifest = {KEY: {"file": current, "history": [{"file": oldest}, {"file": newer}, {"file": no_march}]}}
    (_, _, body), = common.load(manifest, "plfs/")
    assert body["rows"] == [row("February", "2"), row("March", "new")]
    assert body["kept"] == [{"file": newer, "rows": 1}]


def test_nothing_is_kept_when_the_current_download_has_the_rows(area):
    old = write(area, "sources/snapshots/a/x.json", [row("March", "old")])
    current = write(area, "sources/raw/x.json", [row("March", "back")])
    (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": old}]}}, "plfs/")
    assert body["rows"] == [row("March", "back")] and "kept" not in body


def test_other_files_are_read_as_they_are(area):
    current = write(area, "sources/raw/y.json", [row("February", "2")])
    (key, _, body), = common.load({"plfs/monthly/ind02": {"file": current}}, "plfs/")
    assert key == "plfs/monthly/ind02" and body["rows"] == [row("February", "2")] and "kept" not in body


def test_withdrawn_rows_in_no_download_stop_the_build(area):
    current = write(area, "sources/raw/x.json", [row("February", "2")])
    with pytest.raises(RuntimeError, match="no download has the rows"):
        common.load({KEY: {"file": current}}, "plfs/")


def test_withdrawn_rows_of_several_years(area, monkeypatch):
    monkeypatch.setattr(common, "WITHDRAWN", {KEY: {"year": ("2018", "2019")}})
    old = write(area, "sources/snapshots/a/x.json", [row("May", "1", y) for y in ("2018", "2019", "2020")])
    current = write(area, "sources/raw/x.json", [row("May", "2", "2020")])
    (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": old}]}}, "plfs/")
    assert [(r["year"], r["value"]) for r in body["rows"]] == [("2020", "2"), ("2018", "1"), ("2019", "1")]


def test_a_period_mospi_brings_back_does_not_drop_the_others(area, monkeypatch):
    monkeypatch.setattr(common, "WITHDRAWN", {KEY: {"year": ("2023", "2024")}})
    full = [row(m, "old", y) for y in ("2023", "2024") for m in ("May", "June")]
    a = write(area, "sources/snapshots/a/x.json", full)
    b = write(area, "sources/snapshots/b/x.json", [row("June", "back", "2024")])  # brought back, then dropped again
    current = write(area, "sources/raw/x.json", [row("May", "back", "2024")])
    (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": a}, {"file": b}]}}, "plfs/")
    assert sorted((r["year"], r["month"], r["value"]) for r in body["rows"]) == [
        ("2023", "June", "old"), ("2023", "May", "old"), ("2024", "June", "back"), ("2024", "May", "back")]
    assert sorted((k["file"], k["rows"]) for k in body["kept"]) == [(a, 2), (b, 1)]


def test_a_period_mospi_brings_back_in_part_is_read_whole_from_the_earlier_download(area):
    march = [{**row("March", "old"), "state": s} for s in ("Bihar", "Goa", "Kerala")]
    old = write(area, "sources/snapshots/a/x.json", march)
    part = write(area, "sources/snapshots/b/x.json", march[:1])
    current = write(area, "sources/raw/x.json", [{**march[0], "value": "back"}, row("April", "1")])
    (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": old}, {"file": part}]}}, "plfs/")
    assert [(r["month"], r["value"]) for r in body["rows"]] == [("April", "1")] + [("March", "old")] * 3
    assert body["kept"] == [{"file": old, "rows": 3}]


def test_a_state_with_another_states_figures_is_marked_wherever_they_come_from(area, monkeypatch):
    monkeypatch.setattr(common, "WITHDRAWN", {})
    monkeypatch.setattr(common, "PLFS_QUARTERS_MIXED_UP", {KEY: {("2024", "Oct-Dec")}})

    def states(quarter, kerala, bihar="9"):
        return [{"year": "2024", "quarter": quarter, "state": s, "sector": "urban", "gender": g, "AgeGroup": "15+", "value": v}
                for s, vs in (("Kerala", kerala), ("Bihar", (bihar,) * 3)) for g, v in zip(("person", "male", "female"), vs)]

    def marked(rows, history=("1", "2", "3")):
        old = write(area, "sources/snapshots/a/x.json", states("Oct-Dec", history) + states("Jul-Sep", history))
        right = write(area, "sources/snapshots/b/x.json", states("Oct-Dec", ("5", "6", "3")))  # corrected since
        current = write(area, "sources/raw/x.json", rows)
        (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": old}, {"file": right}]}}, "plfs/")
        return {(r["state"], r["quarter"]) for r in body["rows"] if r.get(common.MIXED_UP)}

    assert marked(states("Oct-Dec", ("5", "6", "3"))) == set()  # corrected: one figure the same by chance
    # the wrong ones, served again; Bihar and the other quarter were always right
    assert marked(states("Oct-Dec", ("1", "2", "3")) + states("Jul-Sep", ("1", "2", "3"))) == {("Kerala", "Oct-Dec")}


def test_the_quarterly_distribution_of_workers_names_the_industry_in_either_field(area, monkeypatch):
    monkeypatch.setattr(common, "WITHDRAWN", {})
    monkeypatch.setattr(common, "PLFS_QUARTERS_MIXED_UP", {KEY: {("2024", "Oct-Dec")}})
    names = list(common.BROAD_INDUSTRY.items())

    def shares(values, both):
        return [{"year": "2024", "quarter": "Oct-Dec", "state": "Kerala", "sector": "urban", "gender": "person", "value": v,
                 "nic_group": nic, "broad_industry_work": broad if both else None} for (broad, nic), v in zip(names, values)]

    def marked(rows):
        old = write(area, "sources/snapshots/a/x.json", shares(("100", "20.1", "30.2", "49.7"), both=False))
        current = write(area, "sources/raw/x.json", rows)
        (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": old}]}}, "plfs/")
        return any(r.get(common.MIXED_UP) for r in body["rows"])

    assert marked(shares(("100.0", "20.13", "30.19", "49.68"), both=True))  # the wrong ones, in the new form
    assert not marked(shares(("100", "5.5", "35.5", "59"), both=False))  # corrected; all states' total is 100


def test_the_periods_an_earlier_download_had(area):
    towns = {"state": "All India", "sector": "urban", "gender": "male", "AgeGroup": "15 years and above"}
    a = write(area, "sources/snapshots/a/x.json", [
        {**row("May", "1"), **towns}, {**row("June", "-"), **towns}, {**row("July", "1"), **towns, "sector": "rural"},
        {**row("August", "1"), **towns, "state": "Goa"}, {**row("October", "1"), **towns, "AgeGroup": "15-29 years"}])
    assert [r["month"] for r in common.had_before({"history": [{"file": a}]})] == ["May", "July"]
    assert common.had_before({}) == []


def test_a_figure_mospi_cuts_off_is_read_in_full_from_the_earlier_download(area, monkeypatch):
    monkeypatch.setattr(common, "WITHDRAWN", {})
    monkeypatch.setattr(common, "CUT_OFF", (KEY,))
    old = write(area, "sources/snapshots/a/x.json", [row("May", "12.38"), row("June", "0.07"), row("July", "5"), row("August", "7.25")])
    cut = write(area, "sources/snapshots/b/x.json", [row("May", "12.3"), row("June", "0.0"), row("July", "5.0"), row("August", "7.2")])
    # August revised (7.4 is not 7.25 cut off), September new
    current = write(area, "sources/raw/x.json",
                    [row("May", "12.3"), row("June", "0.0"), row("July", "5.0"), row("August", "7.4"), row("September", "1.1")])
    (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": old}, {"file": cut}]}}, "plfs/")
    assert [r["value"] for r in body["rows"]] == ["12.38", "0.07", "5.0", "7.4", "1.1"]
    assert body["uncut"] == {"rows": 2}

    # a later download with one figure in full does not hide the older one; the unit's wording may change
    one = write(area, "sources/snapshots/c/x.json", [row("May", "12.3"), row("August", "7.4"), row("October", "3.33")])
    write(area, "sources/raw/x.json", [{**row(m, v), "unit": "per cent"} for m, v in (("May", "12.3"), ("June", "0.0"), ("October", "3.3"))])
    history = [{"file": f} for f in (old, cut, one)]
    (_, _, body), = common.load({KEY: {"file": current, "history": history}}, "plfs/")
    assert [r["value"] for r in body["rows"]] == ["12.38", "0.07", "3.33"]

    # an even older download with other names, and a row gone since: not a renaming
    write(area, "sources/raw/x.json", [row("May", "12.3"), row("June", "0.0")])
    other = write(area, "sources/snapshots/0/x.json", [row(m, "1.11") for m in ("may", "june", "august")])
    (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": other}, *history]}}, "plfs/")
    assert [r["value"] for r in body["rows"]] == ["12.38", "0.07"]

    # renamed: the full figures would be lost without a word
    write(area, "sources/raw/x.json", [row(m, "1.1") for m in ("MAY", "JUNE", "AUGUST")])
    with pytest.raises(RuntimeError, match="has MoSPI renamed something"):
        common.load({KEY: {"file": current, "history": history}}, "plfs/")


def test_a_renamed_label_does_not_hide_the_full_figures(area, monkeypatch):
    monkeypatch.setattr(common, "WITHDRAWN", {})
    monkeypatch.setattr(common, "CUT_OFF", (KEY,))
    jobs = ["Managers", "Clerks", "Farmers"]

    def rows(names, value):
        return [{**row(m, value), "nco": n} for n in names for m in ("May", "June")]

    old = write(area, "sources/snapshots/a/x.json", rows(jobs, "12.38"))

    def values(now):
        current = write(area, "sources/raw/x.json", now)
        (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": old}]}}, "plfs/")
        return [r["value"] for r in body["rows"]]

    assert values(rows(jobs, "12.3")[1:]) == ["12.38"] * 5  # a row gone
    with pytest.raises(RuntimeError, match="no nco 'Clerks'; has MoSPI renamed something"):  # one of three names
        values(rows(["Managers", "Clerical workers", "Farmers"], "12.3"))
    assert values(rows(["Managers", "Farmers"], "12.3")) == ["12.38"] * 4  # dropped, not renamed
    assert values(rows([*jobs, "Pilots"], "12.3")) == ["12.38"] * 6 + ["12.3"] * 2  # one more


def quarter(rural, urban, quarter="Apr-Jun"):
    return [{"year": "2025", "quarter": quarter, "state": "All India", "AgeGroup": "15 years and above",
             "sector": s, "gender": "person", "value": v} for s, v in (("rural", rural), ("urban", urban))]


@pytest.fixture
def bulletin(area, monkeypatch):
    monkeypatch.setattr(common, "WITHDRAWN", {})
    monkeypatch.setattr(common, "PLFS_BULLETIN",
                        {KEY: {("2025", "Apr-Jun"): {("rural", "person"): 57.1, ("urban", "person"): 50.6}}})
    return area


def test_a_mislabelled_quarter_is_read_from_the_newest_download_that_agrees_with_the_bulletin(bulletin):
    good = write(bulletin, "sources/snapshots/a/x.json", quarter("57.1", "50.6") + quarter("1", "2", "Jul-Sep"))
    also_bad = write(bulletin, "sources/snapshots/b/x.json", quarter("77.3", "33.4"))
    current = write(bulletin, "sources/raw/x.json", quarter("77.3", "33.4") + quarter("3", "4", "Jul-Sep"))
    (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": good}, {"file": also_bad}]}}, "plfs/")
    # only the listed quarter is replaced
    assert [(r["quarter"], r["value"]) for r in body["rows"]] == [
        ("Jul-Sep", "3"), ("Jul-Sep", "4"), ("Apr-Jun", "57.1"), ("Apr-Jun", "50.6")]
    assert body["relabelled"] == [{"file": good, "rows": 2, "quarter": "Apr-Jun 2025"}]


def test_a_mislabelled_distribution_of_workers_is_read_from_an_earlier_download(bulletin, monkeypatch):
    monkeypatch.setattr(common, "PLFS_BULLETIN", {KEY: {("2025", "Apr-Jun"): {("urban", "male", "05-43 (secondary)"): 34.0}}})

    def shares(male, female):
        return [{"year": "2025", "quarter": "Apr-Jun", "state": "All India", "sector": "urban", "gender": g, "value": v,
                 "broad_industry_work": "secondary sector (Div. 05-43 of NIC 2008)", "nic_group": None}
                for g, v in (("male", male), ("female", female))]

    good = write(bulletin, "sources/snapshots/a/x.json", shares("34.0", "23.9"))
    current = write(bulletin, "sources/raw/x.json", shares("23.9", "34.0"))
    (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": good}]}}, "plfs/")
    assert [r["value"] for r in body["rows"]] == ["34.0", "23.9"]


def test_a_quarter_mospi_has_corrected_is_read_from_the_current_download(bulletin):
    old = write(bulletin, "sources/snapshots/a/x.json", quarter("57.1", "50.6"))
    current = write(bulletin, "sources/raw/x.json", quarter("57.10", "50.7"))  # corrected, and one figure revised
    (_, _, body), = common.load({KEY: {"file": current, "history": [{"file": old}]}}, "plfs/")
    assert body["rows"] == quarter("57.10", "50.7") and "relabelled" not in body


def test_a_quarter_no_download_has_right_stops_the_build(bulletin):
    current = write(bulletin, "sources/raw/x.json", quarter("77.3", "33.4"))
    with pytest.raises(RuntimeError, match="no download agrees with MoSPI's bulletin for Apr-Jun 2025"):
        common.load({KEY: {"file": current}}, "plfs/")
