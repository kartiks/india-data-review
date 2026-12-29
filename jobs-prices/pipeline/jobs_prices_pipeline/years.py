"""Which years of MoSPI's annual jobs figures the site shows.

MoSPI may publish a new survey year in stages, say participation before unemployment, or earnings last. The site's pages
are about the newest year, so a year goes on the site only once it has all that the year before has:
- the rates (participation, worker ratio, unemployment) by age, education, religion and social group;
- workers by type of work, industry, employer and occupation, together with earnings (the Work page);
- job conditions, by July-June year.
A year that is held back is in the CSV files, and the validation report lists what it lacks (checks.jobs.check_years).
"""

from collections import defaultdict

from . import plfs
from .common import AGE15
from .plfs import DETAIL_BREAKDOWNS, STATE_BREAKDOWNS

GROUPS = {"rates": ("rates",), "workers and earnings": ("workers", "earnings"), "job conditions": ("conditions",)}
STATES_SHARE = 0.9  # of the states and areas that had a figure the year before (MoSPI drops one or two small ones)


def site_tables(p: dict) -> dict[str, list[dict]]:
    """The annual rows the site reads, from what plfs.read returns, for every year."""
    return {
        "rates": [r for r in p["rates"] if r["frequency"] == "annual" and not r["left_out"]],
        # Usual status (PS+SS), except broad industry, which MoSPI publishes only in current weekly status (CWS).
        "workers": [r for r in p["distribution"] if r["frequency"] == "annual"
                    and (r["status"] == "PS+SS" or (r["breakdown"] == "broad_industry_work" and r["status"] == "CWS"))
                    and r["category"].lower() != "all" and r["breakdown"] not in DETAIL_BREAKDOWNS
                    and (r["breakdown"] in STATE_BREAKDOWNS or r["state"] == "All India")
                    # MoSPI's All-India shares by type of work do not add up (see the checks); states only
                    and not (r["breakdown"] == "broad_status_employment" and r["state"] == "All India")],
        # Annual figures by July-June year only: the site's keys have no period, so quarterly or monthly rows would merge
        # into them, and its chart runs by survey year (the calendar years from the distribution of workers are in the CSV).
        "conditions": [r for r in p["conditions"] if r["frequency"] == "annual" and r["year_type"] == "Agriculture Year"],
        "earnings": [r for r in p["earnings"] if r["frequency"] == "annual"],
    }


def _parts(table: str, r: dict) -> list[str]:
    """What a row has a figure of, in words."""
    if table == "rates":
        if r["status"] != "PS+SS":  # the site shows usual status
            return []
        by = next((d.replace("_", " ") for d in ("education", "religion", "social_group") if r[d] != "all"), r["age"])
        by = "" if by == AGE15 else f" ({by})"
        return [f"{name}{by}" for field, name in (("lfpr", "participation"), ("wpr", "worker ratio"), ("ur", "unemployment"))
                if r[field] is not None]
    if r["value"] is None:
        return []
    return [{"workers": lambda: f"workers by {r['breakdown'].replace('_', ' ')}", "earnings": lambda: f"earnings ({r['kind']})",
             "conditions": lambda: r["condition"]}[table]()]


def _cells(p: dict) -> dict[str, dict[str, set[tuple]]]:
    """group -> year -> (part, state, sector, gender) with a figure"""
    tables = site_tables(p)
    out: dict[str, dict[str, set[tuple]]] = {}
    for group, names in GROUPS.items():
        out[group] = defaultdict(set)
        for name in names:
            for r in tables[name]:
                out[group][r["year"]] |= {(part, r["state"], r["sector"], r["gender"]) for part in _parts(name, r)}
    return out


def _lacking(have: set[tuple], before: set[tuple]) -> set[tuple]:
    """The cells of the year before that a year needs and lacks: any of All India's, and those of the states where more
    than a few of a part's are missing."""
    states: dict[str, set[tuple]] = defaultdict(set)
    for c in before:
        if c[1] != "All India":
            states[c[0]].add(c)
    lacks = {c for c in before - have if c[1] == "All India"}
    for cells in states.values():
        if len(cells & have) < STATES_SHARE * len(cells):
            lacks |= cells - have
    return lacks


def incomplete(p: dict, manifest: dict) -> list[dict]:
    """{"group", "year", "lacks": [part], "held"} for each year that lacks figures the year before has. held: it is the
    newest, and no earlier download had what it lacks, so MoSPI has not published it yet."""
    out = []
    for group, years in _cells(p).items():
        ordered = sorted(years)
        for before, year in zip(ordered, ordered[1:]):
            lacks = _lacking(years[year], years[before])
            if lacks:
                held = year == ordered[-1] and not lacks & _had(manifest, group, year)
                out.append({"group": group, "year": year, "lacks": sorted({c[0] for c in lacks}), "held": held})
    return out


def _had(manifest: dict, group: str, year: str) -> set[tuple]:
    """The cells of a year in all earlier downloads of the annual files, read one by one like the current ones."""
    had: set[tuple] = set()
    for key, entry in manifest.items():
        if key.startswith("plfs/annual/"):
            for old in entry.get("history", []):
                had |= _cells(plfs.read({key: {**entry, "file": old["file"], "history": []}}, []))[group].get(year, set())
    return had


def shown(p: dict) -> dict[str, list[dict]]:
    """site_tables without the years held back."""
    held = {(name, x["year"]) for x in p.get("incomplete", []) if x["held"] for name in GROUPS[x["group"]]}
    return {name: [r for r in rows if (name, r["year"]) not in held] for name, rows in site_tables(p).items()}
