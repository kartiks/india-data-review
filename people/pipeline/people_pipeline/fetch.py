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

from .sources import API, PAGE_LIMIT, PRESS_RELEASE, PROJECTIONS, queries

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "sources" / "raw"
SNAPSHOTS = ROOT / "sources" / "snapshots"
MANIFEST = ROOT / "sources" / "manifest.json"
SOURCE = "Ministry of Statistics and Programme Implementation (MoSPI), Time Use Survey, official data API"
log = logging.getLogger(__name__)


def save(manifest: dict, key: str, ext: str, content: bytes, url: str, extra: dict | None = None) -> None:
    changed = download.save(manifest, key, RAW / f"{key}.{ext}", content, url, extra, root=ROOT, raw=RAW, snapshots=SNAPSHOTS)
    download.write_manifest(MANIFEST, manifest)
    log.info(f"{key}: {len(content):,} bytes{' (new or changed)' if changed else ''}")


def fetch_time_use(params: dict, expected: dict) -> dict:
    """Every row of one query, each of them once and about what was asked for."""
    query = {**params, "Format": "JSON"}
    what = f"time use {params}"
    rows = fetch_pages(lambda page: f"{API}?{urllib.parse.urlencode({**query, 'limit': PAGE_LIMIT, 'page': page})}", what)
    if not rows:
        raise RuntimeError(f"{what}: no rows")
    twice = len(rows) - len({json.dumps(r, sort_keys=True) for r in rows})
    if twice:  # MoSPI's pages can overlap, and then as many rows are missing
        raise download.RecordsDropped(f"{what}: {twice} rows came twice, so as many may be missing")
    check_answer(rows, what, **expected)
    return {"source": SOURCE, "query": params, "url": f"{API}?{urllib.parse.urlencode(query)}", "total_records": len(rows), "rows": rows}


def encode(result: dict) -> bytes:
    """JSON with one row per line, so that a revision gives a readable diff."""
    head = json.dumps({k: v for k, v in result.items() if k != "rows"}, ensure_ascii=False, indent=1)[:-2]
    rows = ",\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in result["rows"])
    return f'{head},\n "rows": [\n{rows}\n ]\n}}\n'.encode()


def release_content(html: str) -> str:
    """The press release itself, cut from the PIB page: the page around it changes on every visit."""
    start = html.find('<h1 id="Titleh2">')
    end = html.find("*******", start)
    if start < 0 or end < 0 or "TIME USE SURVEY (TUS)" not in html[start:end]:
        raise RuntimeError("time use press release: its title or its end was not found")
    return "<div>" + html[start:end].strip() + "</div>\n"


def main(force: bool = False) -> None:
    """force: download everything again, not only what is missing."""
    manifest = download.load_manifest(MANIFEST)
    for key, params, expected in queries():
        if key in manifest and not force:
            continue
        result = fetch_time_use(params, expected)
        check_records(manifest, key, result["total_records"])
        save(manifest, key, "json", encode(result), result["url"], {"records": result["total_records"]})
        time.sleep(PAGE_PAUSE_S)
    if force or PRESS_RELEASE["key"] not in manifest:
        html = get(PRESS_RELEASE["url"]).decode("utf-8", "ignore")
        save(manifest, PRESS_RELEASE["key"], "html", release_content(html).encode(), PRESS_RELEASE["url"], {"title": PRESS_RELEASE["title"]})
    if force or PROJECTIONS["key"] not in manifest:
        pdf = get(PROJECTIONS["url"])
        if file_kind(pdf) != "pdf":
            raise RuntimeError(f"{PROJECTIONS['url']} is not a PDF")
        save(manifest, PROJECTIONS["key"], "pdf", pdf, PROJECTIONS["url"], {"title": PROJECTIONS["title"]})


if __name__ == "__main__":
    pipeline_log.setup(__package__)
    main(force=cli.parser(__doc__, fetch=False).parse_args().refresh)
