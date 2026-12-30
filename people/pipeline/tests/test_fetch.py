"""Downloading, with MoSPI's data service replaced by a stub (no network)."""

import json

import pytest
from pipeline_common import download

from people_pipeline import fetch, sources

EXPECTED = {"year": "2024"}


def rows(n, year="2024"):
    return [{"year": year, "icatus_activity": f"({i})", "value": "1"} for i in range(n)]


@pytest.fixture
def answer(monkeypatch):
    def use(found):
        monkeypatch.setattr(fetch, "fetch_pages", lambda url, what: found)
    return use


def test_a_query_is_saved_one_row_per_line(answer):
    answer(rows(3))
    result = fetch.fetch_rows("tus/2024", sources.API, {"indicator_code": 8, "year": "2024"}, EXPECTED)
    text = fetch.encode(result)
    assert json.loads(text) == result and result["total_records"] == 3
    assert text.count(b'"icatus_activity"') == 3 and text.endswith(b"\n ]\n}\n")
    assert "indicator_code=8&year=2024" in result["url"] and "page" not in result["url"]


@pytest.mark.parametrize("found, message", [
    ([], "no rows"),
    (rows(3) + rows(1), "1 rows came twice"),
    (rows(3, year="2019"), "asked for year '2024'"),
])
def test_an_answer_that_is_not_what_was_asked_for_is_refused(answer, found, message):
    answer(found)
    with pytest.raises(RuntimeError, match=message):
        fetch.fetch_rows("tus/2024", sources.API, {"year": "2024"}, EXPECTED)


def test_only_the_press_release_is_kept_of_its_page():
    page = '<html><p>visits: 12</p><h1 id="Titleh2">TIME USE SURVEY (TUS)</h1><p>Text</p>*******<p>more</p></html>'
    assert fetch.release_content(page, "TIME USE SURVEY") == '<div><h1 id="Titleh2">TIME USE SURVEY (TUS)</h1><p>Text</p></div>\n'
    with pytest.raises(RuntimeError):
        fetch.release_content("<html>Access denied</html>", "TIME USE SURVEY")
    with pytest.raises(RuntimeError):
        fetch.release_content(page, "NFHS-5")


def test_a_much_shorter_download_keeps_the_saved_file(answer, tmp_path, monkeypatch):
    for name, path in (("ROOT", ""), ("RAW", "sources/raw"), ("SNAPSHOTS", "sources/snapshots"), ("MANIFEST", "sources/manifest.json")):
        monkeypatch.setattr(fetch, name, tmp_path / path)
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    monkeypatch.setattr(fetch, "queries", lambda: sources.queries()[:1])
    monkeypatch.setattr(fetch, "check_answer", lambda *a, **k: None)
    monkeypatch.setattr(fetch, "get", lambda url: b"%PDF" if url.endswith("pdf") else b'<h1 id="Titleh2">TIME USE SURVEY (TUS), NFHS-5, NFHS-6 x *******')
    answer(rows(100))
    fetch.main()
    key = sources.queries()[0][0]
    saved = (fetch.RAW / f"{key}.json").read_bytes()
    assert len(download.load_manifest(fetch.MANIFEST)) == 5
    answer(rows(50))
    fetch.main()  # nothing is missing: nothing is asked for
    with pytest.raises(download.RecordsDropped):
        fetch.main(force=True)
    assert (fetch.RAW / f"{key}.json").read_bytes() == saved
