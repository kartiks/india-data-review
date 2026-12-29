"""What the readers of the downloaded files share: where the files are, the files themselves, and month names."""

import json
import logging
from pathlib import Path

from pipeline_common.numbers import number

from .sources import PLFS_BULLETIN, WITHDRAWN, queries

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


def withdrawn_rows(key: str, entry: dict, rows: list[dict]) -> tuple[list[dict], str | None]:
    """The rows of `key` listed in sources.WITHDRAWN that `rows` (the current download) lacks, from the newest
    earlier download in the manifest entry's history that has them, and that file. Nothing if the current download
    has them."""
    fields = WITHDRAWN.get(key)
    if not fields:
        return [], None
    if any(matches(r, fields) for r in rows):
        log.info(f"{key}: the current download has the rows listed in WITHDRAWN ({fields}); none kept from earlier")
        return [], None
    for old in reversed(entry.get("history", [])):
        kept = [r for r in json.loads((ROOT / old["file"]).read_text())["rows"] if matches(r, fields)]
        if kept:
            return kept, old["file"]
    raise RuntimeError(f"{key}: no download has the rows listed in sources.WITHDRAWN ({fields})")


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
    "kept": {"file", "rows"}. Quarters it returns under the wrong labels (sources.PLFS_BULLETIN) are read from an
    earlier download instead, listed in the body's "relabelled". Rows from an earlier download have FROM_EARLIER."""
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
        kept, file = withdrawn_rows(key, entry, body["rows"])
        if kept:
            body["rows"] = body["rows"] + [{**r, FROM_EARLIER: True} for r in kept]
            body["kept"] = {"file": file, "rows": len(kept)}
        out.append((key, entry, body))
    return out
