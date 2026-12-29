"""The refresh logic in fetch.py, with MoSPI's API and the document downloads replaced by stubs (no network)."""

import json

import pytest
from pipeline_common import download

from jobs_prices_pipeline import fetch

KEY1 = "plfs/annual/ind01"
KEY2 = "plfs/annual/ind02"


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "ROOT", tmp_path)
    monkeypatch.setattr(fetch, "RAW", tmp_path / "sources" / "raw")
    monkeypatch.setattr(fetch, "SNAPSHOTS", tmp_path / "sources" / "snapshots")
    monkeypatch.setattr(fetch, "MANIFEST", tmp_path / "sources" / "manifest.json")
    monkeypatch.setattr(fetch, "queries", lambda: [(KEY1, "plfs/getData", {"i": 1}), (KEY2, "plfs/getData", {"i": 2})])
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    docs = []
    monkeypatch.setattr(fetch, "fetch_cpi2024", lambda m, force: docs.append(("cpi2024", force)))
    monkeypatch.setattr(fetch, "fetch_hces_tables", lambda m, force: docs.append(("hces", force)))
    monkeypatch.setattr(fetch, "fetch_rbi", lambda m, force: docs.append(("rbi", force)))
    return docs


def use_api(monkeypatch, rows_by_key):
    calls = []

    def fetch_query(path, params, months=None):
        key = KEY1 if params["i"] == 1 else KEY2
        calls.append(key)
        rows = rows_by_key[key]
        return {"source": "test", "query": params, "url": f"https://example.test/{key}",
                "total_records": len(rows), "rows": rows}

    monkeypatch.setattr(fetch, "fetch_query", fetch_query)
    return calls


def saved_rows(key):
    return json.loads((fetch.RAW / f"{key}.json").read_text())["rows"]


def test_refresh_api_re_downloads_api_and_rbi_only(sandbox, monkeypatch):
    use_api(monkeypatch, {KEY1: [{"v": 1}], KEY2: [{"v": 2}]})
    fetch.main()
    sandbox.clear()

    calls = use_api(monkeypatch, {KEY1: [{"v": 1}], KEY2: [{"v": 2}]})
    fetch.main(force_api=True)
    assert calls == [KEY1, KEY2]
    # Press releases and report tables: only if missing. RBI tables: re-downloaded.
    assert sandbox == [("cpi2024", False), ("hces", False), ("rbi", True)]


def test_without_flags_saved_queries_are_not_fetched(sandbox, monkeypatch):
    use_api(monkeypatch, {KEY1: [{"v": 1}], KEY2: [{"v": 2}]})
    fetch.main()
    calls = use_api(monkeypatch, {KEY1: [{"v": 1}], KEY2: [{"v": 2}]})
    fetch.main()
    assert calls == []


def test_revision_is_snapshotted(sandbox, monkeypatch):
    use_api(monkeypatch, {KEY1: [{"v": 1}], KEY2: [{"v": 2}]})
    fetch.main()
    first = download.snapshot_name(json.loads(fetch.MANIFEST.read_text())[KEY1]["fetched_at"])

    use_api(monkeypatch, {KEY1: [{"v": 10}], KEY2: [{"v": 2}]})
    fetch.main(force_api=True)
    assert saved_rows(KEY1) == [{"v": 10}]
    assert json.loads((fetch.SNAPSHOTS / first / f"{KEY1}.json").read_text())["rows"] == [{"v": 1}]
    assert not (fetch.SNAPSHOTS / first / f"{KEY2}.json").exists()


def test_vanished_query_keeps_the_saved_file_and_fails(sandbox, monkeypatch):
    use_api(monkeypatch, {KEY1: [{"v": 1}], KEY2: [{"v": 2}]})
    fetch.main()
    sha = json.loads(fetch.MANIFEST.read_text())[KEY1]["sha256"]
    sandbox.clear()

    calls = use_api(monkeypatch, {KEY1: [], KEY2: [{"v": 20}]})
    with pytest.raises(RuntimeError, match=KEY1):
        fetch.main(force_api=True)

    assert calls == [KEY1, KEY2]  # carried on past the empty one
    assert [name for name, _ in sandbox] == ["cpi2024", "hces", "rbi"]  # and the documents
    manifest = json.loads(fetch.MANIFEST.read_text())  # written even though it failed
    assert manifest[KEY1]["sha256"] == sha
    assert saved_rows(KEY1) == [{"v": 1}]
    assert saved_rows(KEY2) == [{"v": 20}]


def test_much_shorter_download_keeps_the_saved_file_and_fails(sandbox, monkeypatch):
    use_api(monkeypatch, {KEY1: [{"v": i} for i in range(100)], KEY2: [{"v": 2}]})
    fetch.main()
    sha = json.loads(fetch.MANIFEST.read_text())[KEY1]["sha256"]

    # 94 rows where there were 100: more than 5% fewer
    calls = use_api(monkeypatch, {KEY1: [{"v": i} for i in range(94)], KEY2: [{"v": 20}]})
    with pytest.raises(RuntimeError, match=rf"{KEY1}: 94 records, 100 before"):
        fetch.main(force_api=True)
    assert calls == [KEY1, KEY2]  # carried on past it
    manifest = json.loads(fetch.MANIFEST.read_text())
    assert manifest[KEY1]["sha256"] == sha and manifest[KEY1]["records"] == 100
    assert len(saved_rows(KEY1)) == 100
    assert saved_rows(KEY2) == [{"v": 20}]

    # 95 rows: within 5%, accepted as a revision
    use_api(monkeypatch, {KEY1: [{"v": i} for i in range(95)], KEY2: [{"v": 20}]})
    fetch.main(force_api=True)
    assert len(saved_rows(KEY1)) == 95


def test_rows_mospi_withdrew_do_not_count_as_missing(sandbox, monkeypatch):
    monkeypatch.setattr(fetch, "WITHDRAWN", {KEY1: {"month": "March"}})
    months = [{"month": m, "v": i} for m in ("February", "March", "April") for i in range(10)]
    use_api(monkeypatch, {KEY1: months, KEY2: [{"v": 2}]})
    fetch.main()

    # March gone: 20 rows where there were 30, but the 10 withdrawn rows do not count
    without_march = [r for r in months if r["month"] != "March"]
    use_api(monkeypatch, {KEY1: without_march, KEY2: [{"v": 2}]})
    fetch.main(force_api=True)
    manifest = json.loads(fetch.MANIFEST.read_text())
    assert saved_rows(KEY1) == without_march and manifest[KEY1]["records"] == 20
    old = manifest[KEY1]["history"][-1]["file"]  # the download with March, kept for the build
    assert len(json.loads((fetch.ROOT / old).read_text())["rows"]) == 30

    # the next run compares with the 20 saved rows
    use_api(monkeypatch, {KEY1: without_march, KEY2: [{"v": 2}]})
    fetch.main(force_api=True)


def test_a_download_without_a_month_the_saved_file_has_is_refused(sandbox, monkeypatch):
    months = [{"year": "2026", "month": m, "v": i} for m in range(1, 31) for i in range(10)]
    use_api(monkeypatch, {KEY1: months, KEY2: [{"v": 2}]})
    fetch.main()
    # the newest of 30 months gone: only 3% of the rows
    use_api(monkeypatch, {KEY1: months[:-10], KEY2: [{"v": 2}]})
    with pytest.raises(RuntimeError, match=rf"{KEY1}: no rows for 2026 30, which the saved file has"):
        fetch.main(force_api=True)
    assert saved_rows(KEY1) == months
    # listed as withdrawn, it is accepted: the build keeps the month
    monkeypatch.setattr(fetch, "WITHDRAWN", {KEY1: {"month": 30}})
    fetch.main(force_api=True)
    assert len(saved_rows(KEY1)) == 290


def test_a_period_brought_back_does_not_count_the_others_as_missing(sandbox, monkeypatch):
    monkeypatch.setattr(fetch, "WITHDRAWN", {KEY1: {"month": ("March", "April")}})
    months = [{"month": m, "v": i} for m in ("February", "March", "April") for i in range(10)]
    use_api(monkeypatch, {KEY1: months, KEY2: [{"v": 2}]})
    fetch.main()
    use_api(monkeypatch, {KEY1: months[:20], KEY2: [{"v": 2}]})  # April gone, March there
    fetch.main(force_api=True)
    assert saved_rows(KEY1) == sorted(months[:20], key=lambda r: (r["month"], r["v"]))


def test_withdrawn_rows_do_not_excuse_other_missing_rows(sandbox, monkeypatch):
    monkeypatch.setattr(fetch, "WITHDRAWN", {KEY1: {"month": "March"}})
    months = [{"month": m, "v": i} for m in ("February", "March", "April") for i in range(10)]
    use_api(monkeypatch, {KEY1: months, KEY2: [{"v": 2}]})
    fetch.main()

    # March gone and 5 April rows too: 15 + 10 withdrawn = 25 of 30, more than 5% fewer
    use_api(monkeypatch, {KEY1: months[:10] + months[20:25], KEY2: [{"v": 2}]})
    with pytest.raises(RuntimeError, match=rf"{KEY1}: 25 records, 30 before"):
        fetch.main(force_api=True)
    assert saved_rows(KEY1) == months
