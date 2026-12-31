"""Download every source file and record it in sources/manifest.json.

National accounts: one file per (base year, series, frequency, indicator), with
every page of the API response combined, saved as
sources/raw/nas/<base>/<series>/<frequency>/ind<NN>.json. Rows are sorted so an
unchanged dataset gives an identical file (and SHA-256).

MoSPI's API keeps only the latest estimate for the new 2022-23 series and for
quarters. So when a re-download differs from the saved file, the old file is
kept under sources/snapshots/<time it was fetched>/ (UTC, e.g. 2026-11-06T093000Z;
see pipeline_common.download.snapshot_name) before being replaced: run
after every release and the revision history builds up.

Run: uv run python -m gdp_pipeline.fetch [--refresh | --refresh-api]   (downloads only; see __main__.py)
"""

import hashlib
import json
import logging
import time
import urllib.error
import urllib.parse
from collections.abc import Callable, Iterable
from pathlib import Path

from pipeline_common import cli, download
from pipeline_common import log as pipeline_log
from pipeline_common.download import PAGE_PAUSE_S, POLITE_PAUSE_S, check_answer, fetch_pages, file_kind, get, now
from pipeline_common.text import fy

from . import forecasts, population_read, world
from .sources import (BUDGETS, ENERGY_API, ENERGY_FLOWS, FREQUENCIES, NAS_API, NAS_INDICATORS, NAS_PAGE_LIMIT, NAS_SERIES, STATE_INDICATORS,
                      STATE_SERIES, WORLD_BANK_API, WORLD_INDICATORS, WORLD_YEARS, budget_glance_urls)

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "sources" / "raw"
SNAPSHOTS = ROOT / "sources" / "snapshots"
MANIFEST = ROOT / "sources" / "manifest.json"
ENERGY_SOURCE = "Ministry of Statistics and Programme Implementation (MoSPI), Energy Statistics API"
ENERGY_KEYS = [f"energy/{name}" for name in ENERGY_FLOWS]
WORLD_SOURCE = "World Bank, World Development Indicators (CC BY 4.0)"
WORLD_KEYS = ["world/countries", *(f"world/{name}" for name in WORLD_INDICATORS)]

log = logging.getLogger(__name__)


def save(manifest: dict, key: str, dest: Path, content: bytes, url: str, extra: dict | None = None) -> bool:
    """Write the file and its manifest entry, keeping the previous version as a snapshot if it changed (see
    pipeline_common.download.save), then the manifest: a run cut short keeps what it downloaded. Returns True if
    new/changed."""
    changed = download.save(manifest, key, dest, content, url, extra, root=ROOT, raw=RAW, snapshots=SNAPSHOTS)
    write_manifest(manifest)
    return changed


def load_manifest() -> dict:
    return download.load_manifest(MANIFEST)


def write_manifest(manifest: dict) -> None:
    download.write_manifest(MANIFEST, manifest)


def nas_query(base: str, series: str, freq: str, code: int) -> dict:
    return {"base_year": base, "series": series, "frequency_code": freq, "indicator_code": code}


def nas_url(base: str, series: str, freq: str, code: int, **extra) -> str:
    """The address a query is asked at (FREQUENCIES)."""
    query = {**nas_query(base, series, freq, code), "frequency_code": FREQUENCIES[freq][0]}
    return f"{NAS_API}?{urllib.parse.urlencode({**query, **extra})}"


def fetch_nas(base: str, series: str, freq: str, code: int) -> dict:
    """Every row for one indicator, across all pages. "query" and "url" name the query as MoSPI documents it, as in the
    files saved before it had to be asked by number (nas_url), so that an unchanged table is not a new version."""
    query = nas_query(base, series, freq, code)
    rows = fetch_pages(lambda page: nas_url(base, series, freq, code, limit=NAS_PAGE_LIMIT, page=page), str(query))
    check_answer(rows, str(query), base_year=base, series=series, frequency=FREQUENCIES[freq][1])
    return {
        "source": "Ministry of Statistics and Programme Implementation (MoSPI), National Accounts Statistics API",
        "query": query,
        "url": f"{NAS_API}?{urllib.parse.urlencode(query)}",
        "total_records": len(rows),
        "rows": rows,
    }


def nas_queries():
    """(base, series, frequency, indicator code) for every national and state query."""
    for base, series, freq in NAS_SERIES:
        for code in NAS_INDICATORS:
            yield base, series, freq, code
    for base, series, freq in STATE_SERIES:
        for code in STATE_INDICATORS:
            yield base, series, freq, code


def fetch_all_nas(manifest: dict, force: bool) -> None:
    vanished = []
    for base, series, freq, code in nas_queries():
        key = f"nas/{base}/{series}/{freq}/ind{code:02d}"
        if key in manifest and not force:
            continue
        result, url = fetch_nas(base, series, freq, code), nas_url(base, series, freq, code)
        if not result["rows"]:
            if manifest.get(key, {}).get("sha256"):
                # Data MoSPI served before has gone: most likely a fault on their side, not a revision.
                # Keep the saved file, fetch the rest, and fail at the end.
                log.warning(f"{key}: NO ROWS, but it had data before; keeping the saved file")
                vanished.append(key)
                continue
            manifest[key] = {"url": url, "empty": True, "checked_at": now()}
            log.info(f"{key}: no data")
            continue
        try:  # far fewer rows than before: kept, like a vanished indicator
            download.check_records(manifest, key, result["total_records"])
        except download.RecordsDropped as e:
            log.warning(str(e))
            vanished.append(key)
            continue
        content = (json.dumps(result, ensure_ascii=False, indent=1) + "\n").encode()
        changed = save(manifest, key, RAW / f"{key}.json", content, url, {"records": result["total_records"]})
        log.info(f"{key}: {result['total_records']} rows{' (changed)' if changed else ''}")
        time.sleep(PAGE_PAUSE_S)
    if vanished:
        raise RuntimeError(f"MoSPI returned no rows, or far fewer than before, for indicators that had data: {', '.join(vanished)}")


def fetch_energy(manifest: dict, force: bool) -> None:
    """MoSPI's energy balance, one file per table, with one row per line. Both are saved or neither, so that they stay of one release."""
    found = []
    for name, (code, printed) in ENERGY_FLOWS.items():
        key = f"energy/{name}"
        if key in manifest and not force:
            continue
        url = f"{ENERGY_API}?{urllib.parse.urlencode({'types_of_flow_of_energy_code': code})}"
        rows = fetch_pages(lambda page, url=url: f"{url}&limit={NAS_PAGE_LIMIT}&page={page}", key)
        if not rows:
            raise RuntimeError(f"{key}: no rows")
        lines = [json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows]
        if twice := len(lines) - len(set(lines)):  # MoSPI's pages can overlap, and then as many rows are missing
            raise download.RecordsDropped(f"{key}: {twice} rows came twice, so as many may be missing")
        check_answer(rows, key, types_of_flow_of_energy=printed)
        download.check_records(manifest, key, len(rows))
        head = json.dumps({"source": ENERGY_SOURCE, "url": url, "total_records": len(rows)}, indent=1)[:-2]
        body = ",\n".join(lines)
        found.append((key, f'{head},\n "rows": [\n{body}\n ]\n}}\n'.encode(), url, len(rows)))
    for key, content, url, n in found:
        changed = save(manifest, key, RAW / f"{key}.json", content, url, {"records": n})
        log.info(f"{key}: {n} rows{' (changed)' if changed else ''}")


def world_bank(path: str, what: str) -> list[dict]:
    """An answer of the World Bank's data service: [{page, pages, ...}, [rows]], or one object with a message when it is refused."""
    answer = json.loads(get(f"{WORLD_BANK_API}{path}"))
    if len(answer) != 2 or not answer[1]:
        raise RuntimeError(f"{what}: no rows: {str(answer)[:200]}")
    if answer[0]["pages"] != 1 or answer[0]["total"] != len(answer[1]):
        raise download.RecordsDropped(f"{what}: {len(answer[1])} rows of {answer[0]['total']} came")
    return answer[1]


def fetch_world(manifest: dict, force: bool) -> None:
    """The World Bank's list of countries, and its figures for each with one line per country. All are saved or none, and none if
    they do not agree with each other."""
    if all(key in manifest for key in WORLD_KEYS) and not force:
        return
    path = "?format=json&per_page=1000"
    listed = [{k: c[k] for k in ("id", "iso2Code", "name", "region")} for c in world_bank(path, "world/countries")]
    found = [("world/countries", listed, f"{WORLD_BANK_API}{path}")]
    for name, code in WORLD_INDICATORS.items():
        key, path = f"world/{name}", f"/all/indicator/{code}?format=json&date={WORLD_YEARS}&per_page=20000"
        lines: dict[str, dict] = {}
        for r in world_bank(path, key):
            if r["indicator"]["id"] != code:
                raise RuntimeError(f"{key}: asked for {code}, got {r['indicator']['id']}")
            if r["value"] is not None:
                line = lines.setdefault(r["country"]["id"], {"iso2Code": r["country"]["id"], "name": r["country"]["value"], "values": {}})
                line["values"][r["date"]] = r["value"]
        for line in lines.values():
            line["values"] = dict(sorted(line["values"].items()))
        download.check_records(manifest, key, sum(len(line["values"]) for line in lines.values()))
        found.append((key, list(lines.values()), f"{WORLD_BANK_API}{path}"))
    tables = {key.removeprefix("world/"): rows for key, rows, _ in found}
    if wrong := world.faults(tables):
        raise RuntimeError(f"{len(wrong)} problems in the figures: {'; '.join(wrong[:5])}")
    if all(key in manifest for key in WORLD_KEYS) and world.latest(tables) < (had := world.latest(world.read(manifest))):
        raise download.RecordsDropped(f"the latest full year is {world.latest(tables)}, the saved files have {had}")
    for key, rows, url in found:
        body = ",\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows)
        head = json.dumps({"source": WORLD_SOURCE, "url": url}, indent=1)[:-2]
        records = sum(len(r.get("values", " ")) for r in rows)  # figures, or countries
        changed = save(manifest, key, RAW / f"{key}.json", f'{head},\n "rows": [\n{body}\n ]\n}}\n'.encode(), url, {"records": records})
        log.info(f"{key}: {records} records{' (changed)' if changed else ''}")


def refresh(what: str, fetch: Callable[[dict, bool], None], keys: Iterable[str], manifest: dict, force: bool) -> None:
    """Run `fetch`, but keep the saved files when it fails: pages about energy or other countries must not hold back the national
    accounts. gdp_pipeline.due says when the figures have fallen behind."""
    try:
        fetch(manifest, force)
    except Exception as e:
        if any(key not in manifest for key in keys):
            raise
        log.error(f"{what} not refreshed, the saved files are kept: {type(e).__name__}: {e}")


def fetch_budgets(manifest: dict, force: bool) -> None:
    for start in BUDGETS:
        key = f"budget/{fy(start)}/bag1"
        if key in manifest and not force:
            continue
        for url in budget_glance_urls(start):
            try:
                content = get(url)
            except urllib.error.HTTPError as exc:
                exc.close()
                log.info(f"{key}: {url} -> {exc.code}")
                continue
            if file_kind(content) != "pdf":  # a web page or an error under the address: try the next one
                log.info(f"{key}: {url} is not a PDF")
                continue
            save(manifest, key, RAW / f"{key}.pdf", content, url)
            log.info(f"{key}: saved ({len(content):,} bytes)")
            break
        else:
            log.warning(f"{key}: NO SOURCE FOUND")
        time.sleep(POLITE_PAUSE_S)


def fetch_forecasts(manifest: dict, force: bool) -> None:
    """Every document a forecast is quoted from (forecasts.py)."""
    for name in forecasts.SOURCES:
        for r in forecasts.load(name):
            for url in forecasts.urls(r):
                key = forecasts.doc_key(url)
                if key in manifest and not force:
                    continue
                try:
                    content = get(url)
                except Exception as exc:  # noqa: BLE001 - report and carry on; the check will fail
                    log.warning(f"{key}: {url} -> {exc}")
                    continue
                ext = "pdf" if file_kind(content) == "pdf" else "html"  # forecasts are quoted from PDFs or web pages
                save(manifest, key, RAW / f"{key}.{ext}", content, url, {"document": f"{name} {r['fiscal_year']}"})
                log.info(f"{key}: saved {url} ({len(content):,} bytes)")
                time.sleep(POLITE_PAUSE_S)


def fetch_population(manifest: dict, force: bool) -> None:
    """The documents population is read from (population_read.py). NAS statements are added by hand (add_by_hand)."""
    for n in population_read.NAS_STATEMENTS:  # downloaded by hand: never fetched, only reported if missing
        if n["key"] not in manifest:
            log.warning(f"{n['key']}: not added. Download it from {n['url']} and run "
                  "`uv run python -m gdp_pipeline.population --add <file>` (gdp/README.md).")

    for key, url, ext in population_read.documents():
        if key in manifest and not force:
            continue
        try:
            content = get(url)
        except Exception as exc:  # noqa: BLE001 - report and carry on; the checks will fail
            log.warning(f"{key}: {url} -> {exc}")
            continue
        if file_kind(content) != ext:  # skipped, not saved: the checks report it missing
            log.warning(f"{key}: {url} is not a {ext} file (a web page or an error); not saved")
            continue
        save(manifest, key, RAW / f"{key}.{ext}", content, url)
        log.info(f"{key}: saved {url} ({len(content):,} bytes)")


def add_by_hand(source: Path, key: str, replace: bool = False) -> None:
    """Copy a hand-downloaded NAS statement into sources/ and record it in the manifest. Refuses to put a different
    file under an edition that already has one (add the new edition to NAS_STATEMENTS first), unless replace."""
    n = next(x for x in population_read.NAS_STATEMENTS if x["key"] == key)
    if not source.is_file():
        raise SystemExit(f"{source}: no such file")
    content = source.read_bytes()
    if file_kind(content) != "xlsx":
        raise SystemExit(f"{source} is not an xlsx file")
    manifest = load_manifest()
    old = manifest.get(key)
    if old and old.get("sha256") != hashlib.sha256(content).hexdigest() and not replace:
        raise SystemExit(f"{key} already holds another file ({old.get('file_name') or old['file']}). For a new edition, "
                         "add its entry to NAS_STATEMENTS in population_read.py first; to replace this one, pass "
                         "--replace.")
    changed = save(manifest, key, RAW / f"{key}.xlsx", content, n["url"],
                   {"downloaded_by_hand": f"from {n['url']} (the publication page needs a browser)",
                    "file_name": source.name})
    write_manifest(manifest)
    log.info(f"{key}: {'added' if changed else 'unchanged'} {source} ({len(content):,} bytes)")


def main(force: bool = False, force_api: bool = False) -> None:
    """force: re-download everything. force_api: re-download only the files from MoSPI's API and the World Bank's (they are the ones that
    change in place; budget, forecast and population documents are fixed), and anything else that is
    missing."""
    manifest = load_manifest()
    try:
        fetch_all_nas(manifest, force or force_api)
        refresh("energy balance", fetch_energy, ENERGY_KEYS, manifest, force or force_api)
        refresh("World Bank figures", fetch_world, WORLD_KEYS, manifest, force or force_api)
        fetch_budgets(manifest, force)
        fetch_forecasts(manifest, force)
        fetch_population(manifest, force)
    finally:
        write_manifest(manifest)


if __name__ == "__main__":
    pipeline_log.setup(__package__)
    args = cli.parser(__doc__, fetch=False, refresh_api="download again only MoSPI's API files and the World Bank's").parse_args()
    main(force=args.refresh, force_api=args.refresh_api)
