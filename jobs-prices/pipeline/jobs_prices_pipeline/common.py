"""What the readers of the downloaded files share: where the files are, the files themselves, and month names."""

import json
import logging
from collections import defaultdict
from pathlib import Path

from pipeline_common.download import MAX_DROP
from pipeline_common.numbers import number

from .sources import CUT_OFF, PLFS_BULLETIN, WITHDRAWN, queries

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "sources" / "manifest.json"
log = logging.getLogger(__name__)

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
MONTH_NO = {m: i + 1 for i, m in enumerate(MONTHS)}

FROM_EARLIER = "_from_earlier"  # set (True) on a row that load() took from an earlier download


def matches(row: dict, fields: dict) -> bool:
    """Whether the row has these values; a tuple stands for any of its values."""
    return all(row.get(k) in v if isinstance(v, tuple) else row.get(k) == v for k, v in fields.items())


def periods(rows: list[dict], fields: dict) -> dict[tuple, list[dict]]:
    """The rows with these values, by (year, quarter, month)."""
    out: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        if matches(r, fields):
            out[(r.get("year"), r.get("quarter"), r.get("month"))].append(r)
    return out


def lacks(now: list[dict], before: list[dict]) -> bool:
    """Whether a period's rows in one download are too few (by download.MAX_DROP) to stand in for another's."""
    return len(now) < len(before) * (1 - MAX_DROP)


def withdrawn_rows(key: str, entry: dict, rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """`rows` (the current download) with each month or quarter listed in sources.WITHDRAWN that it lacks, or has only
    in part, from the newest earlier download in the manifest entry's history that has it in full; and a {"file",
    "rows"} for each download used. MoSPI may bring them back a few at a time, so each is looked at by itself."""
    fields = WITHDRAWN.get(key)
    if not fields:
        return rows, []
    now = periods(rows, fields)
    earlier: dict[tuple, list[tuple[str, list[dict]]]] = defaultdict(list)  # period -> (file, its rows), newest first
    for old in reversed(entry.get("history", [])):
        for p, found in periods(json.loads((ROOT / old["file"]).read_text())["rows"], fields).items():
            earlier[p].append((old["file"], found))
    for field, value in fields.items():
        for v in value if isinstance(value, tuple) else (value,):
            if not any(r[field] == v for group in (now, {p: x[0][1] for p, x in earlier.items()}) for rs in group.values() for r in rs):
                raise RuntimeError(f"{key}: no download has the rows listed in sources.WITHDRAWN ({field} {v})")
    used: dict[str, int] = defaultdict(int)
    for p, versions in earlier.items():
        most = max((found for _, found in versions), key=len)
        file, found = next((f, x) for f, x in versions if not lacks(x, most))
        if lacks(now.get(p, []), found):
            rows = [r for r in rows if (r.get("year"), r.get("quarter"), r.get("month")) != p]
            rows += [{**r, FROM_EARLIER: True} for r in found]
            used[file] += len(found)
    if not used:
        log.info(f"{key}: the current download has the rows listed in WITHDRAWN ({fields}); none kept from earlier")
    return rows, [{"file": f, "rows": n} for f, n in used.items()]


def is_cut(value: str, full: str) -> bool:
    """Whether `value` is `full` with the decimals after the first left off ('12.3' for '12.38')."""
    whole, _, decimals = str(full).partition(".")
    return len(decimals) > 1 and str(value) == f"{whole}.{decimals[0]}"


def uncut(key: str, entry: dict, rows: list[dict]) -> tuple[list[dict], dict | None]:
    """`rows` with the full figure for each one MoSPI now cuts off to one decimal (sources.CUT_OFF), from the newest
    earlier download that has any with more, and {"file", "rows"} for it. A figure that is not the earlier one cut off
    is a revision, and stays as it is."""
    if key not in CUT_OFF:
        return rows, None

    def cell(r: dict) -> tuple:
        return tuple(sorted((k, str(v)) for k, v in r.items() if k != "value"))

    for old in reversed(entry.get("history", [])):
        full = {cell(r): r["value"] for r in json.loads((ROOT / old["file"]).read_text())["rows"]
                if len(str(r.get("value")).partition(".")[2]) > 1}
        if full:
            out = [{**r, "value": full[c]} if (c := cell(r)) in full and is_cut(r["value"], full[c]) else r for r in rows]
            n = sum(a is not b for a, b in zip(out, rows))
            return out, {"file": old["file"], "rows": n} if n else None
    return rows, None


def agrees_with_bulletin(rows: list[dict], figures: dict[tuple[str, str], float]) -> bool:
    """Whether one quarter's rows have MoSPI's bulletin figures (sources.PLFS_BULLETIN) for All India, 15 and over."""
    have = {(r["sector"], r["gender"]): number(r.get("value")) for r in rows
            if r["state"] == "All India" and r["AgeGroup"] == "15 years and above"}
    return all(have.get(cell) == v for cell, v in figures.items())


def relabelled(key: str, entry: dict, rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """`rows` with each quarter in sources.PLFS_BULLETIN read from the newest download that agrees with MoSPI's
    bulletin, and a {"file", "rows", "quarter"} for each quarter taken from an earlier one."""
    kept = []
    for (year, quarter), figures in PLFS_BULLETIN.get(key, {}).items():
        fields = {"year": year, "quarter": quarter}
        if agrees_with_bulletin([r for r in rows if matches(r, fields)], figures):
            log.info(f"{key}: {quarter} {year} agrees with MoSPI's bulletin again; its entry in PLFS_BULLETIN can go")
            continue
        for old in reversed(entry.get("history", [])):
            found = [r for r in json.loads((ROOT / old["file"]).read_text())["rows"] if matches(r, fields)]
            if agrees_with_bulletin(found, figures):
                break
        else:
            raise RuntimeError(f"{key}: no download agrees with MoSPI's bulletin for {quarter} {year} "
                               "(sources.PLFS_BULLETIN)")
        rows = [r for r in rows if not matches(r, fields)] + [{**r, FROM_EARLIER: True} for r in found]
        kept.append({"file": old["file"], "rows": len(found), "quarter": f"{quarter} {year}"})
    return rows, kept


def load(manifest: dict, prefix: str) -> list[tuple[str, dict, dict]]:
    """(key, manifest entry, file body) for every file downloaded from MoSPI's data service under a prefix. Rows
    MoSPI has withdrawn and the site keeps (sources.WITHDRAWN) are added to the body's rows, and listed in its
    "kept": [{"file", "rows"}]. Quarters it returns under the wrong labels (sources.PLFS_BULLETIN) are read from an
    earlier download instead, listed in the body's "relabelled". Rows from an earlier download have FROM_EARLIER.
    Figures it now cuts off to one decimal have the full figure (sources.CUT_OFF), counted in "uncut"."""
    out = []
    for key, _, _ in queries():
        if not key.startswith(prefix):
            continue
        entry = manifest.get(key)
        if not entry or entry.get("empty"):
            continue
        body = json.loads((ROOT / entry["file"]).read_text())
        body["rows"], corrected = relabelled(key, entry, body["rows"])
        if corrected:
            body["relabelled"] = corrected
        body["rows"], kept = withdrawn_rows(key, entry, body["rows"])
        if kept:
            body["kept"] = kept
        body["rows"], full = uncut(key, entry, body["rows"])
        if full:
            body["uncut"] = full
        out.append((key, entry, body))
    return out
