"""Download every source file and record it in sources/manifest.json (laid out as pipeline_common.download says).

Run: uv run python -m people_pipeline.fetch [--refresh]   (downloads only; see __main__.py)
"""

import json
import logging
import time
import urllib.parse
from pathlib import Path

from pipeline_common import cli, download
from pipeline_common import log as pipeline_log
from pipeline_common.download import PAGE_PAUSE_S, check_answer, check_records, fetch_pages, file_kind, get

from .sources import NFHS_NEW_RELEASE, NFHS_RELEASE, PAGE_LIMIT, PRESS_RELEASE, PROJECTIONS, queries

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "sources" / "raw"
SNAPSHOTS = ROOT / "sources" / "snapshots"
MANIFEST = ROOT / "sources" / "manifest.json"
SOURCES = {"tus": "Ministry of Statistics and Programme Implementation (MoSPI), Time Use Survey, official data API",
           "nfhs": "National Family Health Survey, through the official data API of MoSPI"}
# What each press release says at its start, to be sure that the right text was cut from the page
RELEASES = ((PRESS_RELEASE, "TIME USE SURVEY (TUS)"), (NFHS_RELEASE, "NFHS-5"), (NFHS_NEW_RELEASE, "NFHS-6"))
log = logging.getLogger(__name__)


def save(manifest: dict, key: str, ext: str, content: bytes, url: str, extra: dict | None = None) -> None:
    changed = download.save(manifest, key, RAW / f"{key}.{ext}", content, url, extra, root=ROOT, raw=RAW, snapshots=SNAPSHOTS)
    download.write_manifest(MANIFEST, manifest)
    log.info(f"{key}: {len(content):,} bytes{' (new or changed)' if changed else ''}")


def fetch_rows(key: str, api: str, params: dict, expected: dict) -> dict:
    """Every row of one query, each of them once and about what was asked for."""
    query = {**params, "Format": "JSON"}
    what = f"{key} {params}"
    rows = fetch_pages(lambda page: f"{api}?{urllib.parse.urlencode({**query, 'limit': PAGE_LIMIT, 'page': page})}", what)
    if not rows:
        raise RuntimeError(f"{what}: no rows")
    twice = len(rows) - len({json.dumps(r, sort_keys=True) for r in rows})
    if twice:  # MoSPI's pages can overlap, and then as many rows are missing
        raise download.RecordsDropped(f"{what}: {twice} rows came twice, so as many may be missing")
    check_answer(rows, what, **expected)
    return {"source": SOURCES[key.split("/")[0]], "query": params, "url": f"{api}?{urllib.parse.urlencode(query)}", "total_records": len(rows), "rows": rows}


def encode(result: dict) -> bytes:
    """JSON with one row per line, so that a revision gives a readable diff."""
    head = json.dumps({k: v for k, v in result.items() if k != "rows"}, ensure_ascii=False, indent=1)[:-2]
    rows = ",\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in result["rows"])
    return f'{head},\n "rows": [\n{rows}\n ]\n}}\n'.encode()


def release_content(html: str, says: str) -> str:
    """The press release itself, cut from the PIB page: the page around it changes on every visit."""
    start = html.find('<h1 id="Titleh2">')
    end = html.find("***", start)
    if start < 0 or end < 0 or says not in html[start:end]:
        raise RuntimeError(f"press release: its title, its end or {says!r} was not found")
    return "<div>" + html[start:end].strip() + "</div>\n"


def main(force: bool = False) -> None:
    """force: download everything again, not only what is missing."""
    manifest = download.load_manifest(MANIFEST)
    for key, api, params, expected in queries():
        if key in manifest and not force:
            continue
        result = fetch_rows(key, api, params, expected)
        check_records(manifest, key, result["total_records"])
        save(manifest, key, "json", encode(result), result["url"], {"records": result["total_records"]})
        time.sleep(PAGE_PAUSE_S)
    for release, says in RELEASES:
        if force or release["key"] not in manifest:
            html = get(release["url"]).decode("utf-8", "ignore")
            save(manifest, release["key"], "html", release_content(html, says).encode(), release["url"], {"title": release["title"]})
    if force or PROJECTIONS["key"] not in manifest:
        pdf = get(PROJECTIONS["url"])
        if file_kind(pdf) != "pdf":
            raise RuntimeError(f"{PROJECTIONS['url']} is not a PDF")
        save(manifest, PROJECTIONS["key"], "pdf", pdf, PROJECTIONS["url"], {"title": PROJECTIONS["title"]})


if __name__ == "__main__":
    pipeline_log.setup(__package__)
    main(force=cli.parser(__doc__, fetch=False).parse_args().refresh)
