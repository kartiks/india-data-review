"""Which years of MoSPI's annual jobs figures the site shows.

MoSPI may publish a new survey year in stages, say participation before unemployment, or earnings last. The site's pages
are about the newest year, so a year goes on the site only once it has what the pages show and the year before has:
- the rates (participation, worker ratio, unemployment) by age, education, religion and social group;
- workers by type of work, industry and employer, together with earnings (the Work page);
- job conditions, by July-June year.
A year that is held back is in the CSV files. The validation report lists what it lacks (checks.jobs.check_years), and
the weekly refresh fails, after committing the data, once it has been held back for HELD_WEEKS (overdue).
"""

from collections import defaultdict
from datetime import date, datetime

from . import plfs
from .common import AGE15
from .plfs import DETAIL_BREAKDOWNS, STATE_BREAKDOWNS
from .sources import PLFS_DROPPED

GROUPS = {"rates": ("rates",), "workers and earnings": ("workers", "earnings"), "job conditions": ("conditions",)}
RATES = {"lfpr": "participation", "wpr": "worker ratio", "ur": "unemployment"}
AGES = {AGE15: "", "15-29 years": " (15-29 years)"}  # the ages the site shows
# What the pages need, even if it has gone from every year
NEEDED = {
    "rates": {f"{name}{by}" for name in RATES.values()
              for by in (*AGES.values(), " (education)", " (religion)", " (social group)")},
    "workers and earnings": {*(f"workers by {b}" for b in ("broad status employment", "broad industry work",
                                                          "industry section", "enterprise type")),
                             *(f"earnings ({kind})" for kind in ("regular", "casual", "self"))},
    "job conditions": set(),
}
STATES_SHARE = 0.93  # of the states' figures the year before: two of 37 were merged in 2020-21
HELD_WEEKS = 8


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


def _cells_of(table: str, r: dict) -> list[tuple]:
    """(part, state, sector, gender) for each figure of a row that the site shows, and for All India (part, "All India",
    name) with the name of a category, such as an industry. A rate left out for its value has been published; a zero for
    All India's unemployment, earnings or job conditions stands for no figure."""
    def there(v: float | None) -> bool:
        return v is not None and not (v == 0 and r["state"] == "All India")

    if table == "rates":
        dim = next((d for d in ("education", "religion", "social_group") if r[d] != "all"), None)
        if r["status"] != "PS+SS" or not dim and r["age"] not in AGES:  # the site shows usual status
            return []
        parts = [f"{name}{f' ({dim.replace("_", " ")})' if dim else AGES[r['age']]}" for field, name in RATES.items()
                 if there(r[field]) or r["left_out"] and r[field] != 0]
        name = r[dim] if dim else ""
    elif not (there(r["value"]) or table == "workers" and r["value"] == 0) \
            or r.get("breakdown") == "nco_division":  # occupation: in the CSV only
        return []
    else:
        parts = [f"earnings ({r['kind']})" if table == "earnings" else r["condition"] if table == "conditions"
                 else f"workers by {r['breakdown'].replace('_', ' ')}"]
        name = r["category"] if table == "workers" else ""
    out: list[tuple] = [(part, r["state"], r["sector"], r["gender"]) for part in parts]
    if r["state"] == "All India" or r.get("breakdown") == "broad_status_employment":  # shown for states only
        out += [(part, "All India", name) for part in parts]
    return out


def _cells(p: dict) -> dict[str, dict[str, set[tuple]]]:
    """group -> year -> what it has figures of (_cells_of). A year with rows and no figure has an empty set."""
    tables = {**site_tables(p), "rates": [r for r in p["rates"] if r["frequency"] == "annual"]}
    out: dict[str, dict[str, set[tuple]]] = {}
    for group, names in GROUPS.items():
        out[group] = defaultdict(set)
        for name in names:
            for r in tables[name]:
                out[group][r["year"]].update(_cells_of(name, r))
    return out


def _lacking(group: str, year: str, have: set[tuple], other: set[tuple]) -> set[tuple]:
    """What a year lacks of what another year has, but for what MoSPI has dropped (sources.PLFS_DROPPED): anything of
    All India's, and the states' figures of a part where more than a few are missing."""
    def dropped(c: tuple) -> bool:
        return any(year >= PLFS_DROPPED.get(x, "9999") for x in (*c[:2], _name(c)))

    states: dict[str, set[tuple]] = defaultdict(set)
    for c in other:
        if c[1] != "All India" and not dropped(c):
            states[c[0]].add(c)
    parts = {c[0] for c in have}
    lacks = {c for c in other - have if c[1] == "All India"} | {(part, "All India", "") for part in NEEDED[group] - parts}
    for cells in states.values():
        if len(cells & have) < STATES_SHARE * len(cells):
            lacks |= cells - have
    return {c for c in lacks if not dropped(c)}


def _name(c: tuple) -> str:
    """How the report names a cell: its part, and the category if it is one's."""
    return f"{c[0]}: {c[2]}" if len(c) == 3 and c[2] else c[0]


def _names(lacks: set[tuple]) -> list[str]:
    """The parts a year lacks figures of; if all it lacks of a part is some categories, those."""
    categories = {c for c in lacks if len(c) == 3 and c[2]}
    whole = {c[0] for c in lacks - categories}
    return sorted({c[0] if c[0] in whole else _name(c) for c in lacks})


def incomplete(p: dict, manifest: dict) -> list[dict]:
    """{"group", "year", "lacks": [part], "held", "since"} for each year that lacks figures the year before has (the
    first year: the year after). held: it is the newest, and no earlier download had what it lacks, so MoSPI has not
    published it yet. since: the day of the first download with anything of a held year."""
    out = []
    earlier = None  # read only if a year is incomplete
    for group, years in _cells(p).items():
        ordered = sorted(years)
        for i, year in enumerate(ordered):
            other = years[ordered[i - 1 if i else min(1, len(ordered) - 1)]]
            lacks = _lacking(group, year, years[year], other)
            if not lacks:
                continue
            earlier = _earlier(manifest) if earlier is None else earlier
            had = [(day, cells[group][year]) for day, cells in earlier if year in cells[group]]
            held = i > 0 and year == ordered[-1] and not any(lacks & cells for _, cells in had)
            days = {day for day, _ in had} | {manifest[k]["fetched_at"][:10] for k in _files(p, group, year) if k in manifest}
            out.append({"group": group, "year": year, "lacks": _names(lacks), "held": held,
                        "since": min(days, default="") if held else ""})
    return out


def _files(p: dict, group: str, year: str) -> set[str]:
    """The manifest keys of the current downloads with rows of a year."""
    rows = {"rates": p["rates"], "workers": p["distribution"], "conditions": p["conditions"], "earnings": p["earnings"]}
    return {key for table in GROUPS[group] for r in rows[table] if r["frequency"] == "annual" and r["year"] == year
            for key in r.get("source", "").split()}


def _earlier(manifest: dict) -> list[tuple[str, dict]]:
    """(day, _cells) of each earlier download of an annual file, as MoSPI gave it."""
    return [(old.get("fetched_at", "")[:10], _cells(plfs.read({key: {"file": old["file"]}}, [], corrected=False)))
            for key, entry in manifest.items() if key.startswith("plfs/annual/") for old in entry.get("history", [])]


def held(p: dict, table: str) -> set[str]:
    """The years of one of site_tables' tables that are not on the site yet."""
    return {x["year"] for x in p.get("incomplete", []) if x["held"] and table in GROUPS[x["group"]]}


def shown(p: dict) -> dict[str, list[dict]]:
    """site_tables without the years held back."""
    return {name: [r for r in rows if r["year"] not in held(p, name)] for name, rows in site_tables(p).items()}


def states_gone(p: dict) -> list[str]:
    """The states without any figure of a part that they had the year before, in the years on the site."""
    out = []
    for group, years in _cells(p).items():
        ordered = [y for y in sorted(years) if y not in held(p, GROUPS[group][0])]
        for before, year in zip(ordered, ordered[1:]):
            now = {c[:2] for c in years[year]}
            gone = defaultdict(list)
            for part, state in sorted({c[:2] for c in years[before]} - now):
                gone[state].append(part)
            out += [f"{group}, {year}: {state} has no {', '.join(parts)}" for state, parts in gone.items()]
    return out


def overdue(p: dict, today: date) -> str | None:
    """What has been held back for more than HELD_WEEKS, or None. Run only by the weekly refresh, like
    sources.cpi2024_overdue, so that the committed data keeps passing however much time has passed."""
    late = [x for x in p.get("incomplete", []) if x["held"] and x["since"]
            and (today - datetime.fromisoformat(x["since"]).date()).days > 7 * HELD_WEEKS]
    if not late:
        return None
    return "; ".join(f"{x['group']} for {x['year']} have been kept off the site since {x['since']}, for lack of {'; '.join(x['lacks'])}"
                     for x in late) + (". If MoSPI has dropped or renamed something for good, see 'A new survey year' in "
                                       "jobs-prices/README.md")
