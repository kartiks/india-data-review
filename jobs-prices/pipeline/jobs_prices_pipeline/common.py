"""What the readers of the downloaded files share: where the files are, the files themselves, and month names."""

import json
import logging
from collections import defaultdict
from pathlib import Path

from pipeline_common.numbers import number

from .sources import CUT_OFF, PLFS_BULLETIN, PLFS_QUARTERS_MIXED_UP, PLFS_STATES_MIXED_UP, WITHDRAWN, queries

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "sources" / "manifest.json"
log = logging.getLogger(__name__)

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
MONTH_NO = {m: i + 1 for i, m in enumerate(MONTHS)}

AGE15 = "15 years and above"
PERIOD = ("year", "quarter", "month")  # the fields that name a row's period
MIXED_UP = "_mixed_up"  # set (True) on a row that has another state's figure (mark_mixed_up)
# The quarterly distribution of workers names the broad industry in broad_industry_work, in nic_group or in both.
BROAD_INDUSTRY = {
    "all": "all", "primary sector (Div. 01-03 of NIC 2008)": "01-03 (agriculture)",
    "secondary sector (Div. 05-43 of NIC 2008)": "05-43 (secondary)",
    "tertiary sector (Div. 45-99 of NIC 2008)": "45-99 (tertiary)",
}
BULLETIN_TOL = 0.2  # points: a revision of a bulletin figure, not another group's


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
        file, found = max(versions, key=lambda v: len(v[1]))  # the newest of those with the most rows
        if len(now.get(p, [])) < len(found):
            rows = [r for r in rows if (r.get("year"), r.get("quarter"), r.get("month")) != p]
            rows += found
            used[file] += len(found)
    if not used:
        log.info(f"{key}: the current download has the rows listed in WITHDRAWN ({fields}); none kept from earlier")
    return rows, [{"file": f, "rows": n} for f, n in used.items()]


def broad_industry(r: dict) -> str | None:
    """The industry of a row of the quarterly distribution of workers, under its nic_group name."""
    return r.get("nic_group") or BROAD_INDUSTRY.get(r.get("broad_industry_work") or "")


def mark_mixed_up(key: str, entry: dict, rows: list[dict]) -> list[dict]:
    """`rows` with MIXED_UP on those of the 14 states of sources.PLFS_STATES_MIXED_UP in each quarter whose figures are
    the wrong ones. The oldest download that has the quarter has them wrong, so a quarter's figures are wrong wherever
    they are mostly the same as there (to 0.1, as MoSPI prints one decimal or two): in rows kept from an earlier download,
    or if MoSPI serves the old ones again."""
    quarters = PLFS_QUARTERS_MIXED_UP.get(key)
    if not quarters:
        return rows

    def figures(rows: list[dict]) -> dict[tuple, dict[tuple, float | None]]:
        out: dict[tuple, dict[tuple, float | None]] = defaultdict(dict)
        for r in rows:
            industry = broad_industry(r)
            if (r["year"], r["quarter"]) in quarters and r["state"] in PLFS_STATES_MIXED_UP and industry != "all":  # 100%
                out[(r["year"], r["quarter"])][(r["state"], r["sector"], r["gender"], r.get("AgeGroup"), industry)] \
                    = number(r["value"])
        return out

    def same(a: float | None, b: float | None) -> bool:
        return a is not None and b is not None and abs(a - b) < 0.101

    wrong: dict[tuple, dict[tuple, float | None]] = {}
    for old in entry.get("history", []):
        for q, cells in figures(json.loads((ROOT / old["file"]).read_text())["rows"]).items():
            wrong.setdefault(q, cells)
    bad = {q for q, cells in figures(rows).items()
           if sum(same(wrong.get(q, {}).get(c), v) for c, v in cells.items()) > len(cells) / 2}
    return [{**r, MIXED_UP: True} if (r["year"], r["quarter"]) in bad and r["state"] in PLFS_STATES_MIXED_UP else r
            for r in rows]


def is_cut(value: str, full: str) -> bool:
    """Whether `value` is `full` with the decimals after the first left off ('12.3' for '12.38')."""
    whole, _, decimals = str(full).partition(".")
    return len(decimals) > 1 and str(value) == f"{whole}.{decimals[0]}"


def uncut(key: str, entry: dict, rows: list[dict]) -> tuple[list[dict], dict | None]:
    """`rows` with the full figure for each one MoSPI now cuts off to one decimal (sources.CUT_OFF), from the newest
    earlier download that has it in full, and {"rows"}: how many. A figure that is not the earlier one cut off is a
    revision, and stays as it is."""
    if key not in CUT_OFF:
        return rows, None

    def cell(r: dict) -> tuple:  # what the figure is of; not its unit and title, whose wording may change
        return tuple(sorted((k, str(v)) for k, v in r.items()
                            if k not in ("value", "unit", "indicator") and v not in (None, "", "None")))

    def labels(cells) -> dict[str, set[str]]:
        out: dict[str, set[str]] = defaultdict(set)
        for c in cells:
            for k, v in c:
                out[k].add(v)
        return out

    cells = [cell(r) for r in rows]
    full: dict[tuple, str] = {}
    best: tuple[dict, list] = ({}, [])  # the full figures and all rows of the earlier download that has most of this one's
    most = found = 0  # the most full figures in one earlier download, and the most of one's that this one has too
    for old in reversed(entry.get("history", [])):
        before = json.loads((ROOT / old["file"]).read_text())["rows"]
        one = {cell(r): r["value"] for r in before if len(str(r.get("value")).partition(".")[2]) > 1}
        for c, v in one.items():
            full.setdefault(c, v)
        n = len(one.keys() & set(cells))
        best = (one, before) if n > found or not best[0] else best
        most, found = max(most, len(one)), max(found, n)
    # A name that has gone while a new one came in the same field: renamed. One that has only gone was dropped.
    now, before, full_ones = labels(cells), labels(cell(r) for r in best[1]), labels(best[0])
    gone = {k: sorted(v - now[k]) for k, v in full_ones.items() if k not in PERIOD and v - now[k]}
    renamed = [f"{k} {v!r}" for k, vs in sorted(gone.items()) if now[k] - before[k] for v in vs]
    if gone:
        log.info(f"{key}: names an earlier download has and this one lacks: {gone}")
    if found < most / 2 or renamed:
        raise RuntimeError(f"{key}: figures an earlier download has in full are not in this one under the same labels"
                           f"{': no ' + ', '.join(renamed[:5]) if renamed else ''}; has MoSPI renamed something? If so, read "
                           "both names as one in common.uncut")
    out = [{**r, "value": full[c]} if c in full and is_cut(r["value"], full[c]) else r for c, r in zip(cells, rows)]
    n = sum(a is not b for a, b in zip(out, rows))
    return out, {"rows": n} if n else None


def agrees_with_bulletin(rows: list[dict], figures: dict[tuple[str, ...], float]) -> bool:
    """Whether one quarter's rows have MoSPI's bulletin figures (sources.PLFS_BULLETIN) for All India, 15 and over; in
    the distribution of workers, which has no ages, by industry too."""
    have = {(r["sector"], r["gender"], *([i] if (i := broad_industry(r)) else [])): number(r.get("value")) for r in rows
            if r["state"] == "All India" and r.get("AgeGroup") in (None, "", AGE15)}
    return all(have.get(cell) is not None and abs(have[cell] - v) <= BULLETIN_TOL for cell, v in figures.items())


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
        rows = [r for r in rows if not matches(r, fields)] + found
        kept.append({"file": old["file"], "rows": len(found), "quarter": f"{quarter} {year}"})
    return rows, kept


# How MoSPI marks "no figure": NaN, a dash, or ** (too few people in the sample to publish)
MISSING = ("NaN", "nan", "-", "**", None, "")


def had_before(entry: dict) -> list[dict]:
    """The rows of every earlier download with a figure for All India, aged 15 and over (what check_periods tests)."""
    return [r for old in entry.get("history", []) for r in json.loads((ROOT / old["file"]).read_text())["rows"]
            if r.get("state") == "All India" and r.get("AgeGroup") == AGE15
            and r.get("value") not in MISSING]


def load(manifest: dict, prefix: str, corrected: bool = True) -> list[tuple[str, dict, dict]]:
    """(key, manifest entry, file body) for every file downloaded from MoSPI's data service under a prefix. Rows
    MoSPI has withdrawn and the site keeps (sources.WITHDRAWN) are added to the body's rows, and listed in its
    "kept": [{"file", "rows"}]. Quarters it returns under the wrong labels (sources.PLFS_BULLETIN) are read from an
    earlier download instead, listed in the body's "relabelled". Rows with another state's figure have MIXED_UP.
    Figures it now cuts off to one decimal have the full figure (sources.CUT_OFF), counted in "uncut". corrected=False: the
    files as MoSPI gave them."""
    out = []
    for key, _, _ in queries():
        if not key.startswith(prefix):
            continue
        entry = manifest.get(key)
        if not entry or entry.get("empty"):
            continue
        body = json.loads((ROOT / entry["file"]).read_text())
        if not corrected:
            out.append((key, entry, body))
            continue
        body["rows"], quarters = relabelled(key, entry, body["rows"])
        if quarters:
            body["relabelled"] = quarters
        body["rows"], kept = withdrawn_rows(key, entry, body["rows"])
        if kept:
            body["kept"] = kept
        body["rows"] = mark_mixed_up(key, entry, body["rows"])
        body["rows"], full = uncut(key, entry, body["rows"])
        if full:
            body["uncut"] = full
        out.append((key, entry, body))
    return out
