"""Jobs (PLFS): the three rates tied by their identity, totals between their parts, shares adding up to 100%."""

from collections import defaultdict

from pipeline_common.report import Allowed, Report

from .. import years
from ..common import BROAD_INDUSTRY, MISSING
from ..plfs import DETAIL_BREAKDOWNS, RATE_DIMS, SMALL_GAP, STATES_MIXED_UP, identity_gap
from .values import BAD_VALUE, cell


# Shares of workers are rounded to one decimal or two, so each is off by up to SHARE_ROUNDING points.
SHARE_ROUNDING = 0.05
# Since December 2026 MoSPI cuts the annual ones by industry and occupation off to one decimal (12.38 is now 12.3, never
# 12.4). The build has the full figures of the years saved before (sources.CUT_OFF); a later year has only cut ones. That
# only lowers a sum: by 0.05 a share on average and up to 0.065 in MoSPI's figures for 2022 to 2025.
SHARE_CUT = 0.08
CUT_BREAKDOWNS = ("industry_section", "nco_", "nic_")  # what their names start with
SUBTOTAL_TOL = 0.15  # points: 'all self-employed' against its two parts (three rounded shares)
SHARE_SUM_TOL = 0.25  # points: a breakdown's shares against 100% (or SHARE_ROUNDING per share, if more)

LEFT_OUT = (
    "MoSPI's PLFS figures in its data service carry transcription errors, mostly in the quarterly series: letters "
    "for digits ('l0.8', 'IN.4', '20J') and figures that cannot all be right (participation, worker ratio and "
    "unemployment must satisfy worker ratio = participation × (1 − unemployment rate); a total must lie between "
    "its two parts). Apr–Jun 2019, for example, shows urban unemployment of 21.6% where MoSPI's bulletin says 8.9%. "
    "Each combination below is left out of the site whole, since which of its figures is wrong cannot be told; "
    "plfs_rates.csv keeps it with the reason."
)
ALL_INDIA_STATUS = (
    "MoSPI's data service returns All-India shares of workers by type of work (self-employed, regular, casual) that "
    "do not add up to 100% (for example 0.3%, 0.4%, 0.6% and 0.6% for women in 2022), while every state's shares do. "
    "The All-India figures are not used; the site shows this breakdown by state."
)
NO_SAMPLE = (
    "Chandigarh has almost no rural population. MoSPI publishes its rural figures as 'NaN' or as zeros in every "
    "category; they are treated as not published."
)
MISSING_CATEGORY = (
    "MoSPI's data service has no figure for one or more of this breakdown's categories here (named in each case), "
    "so the shares it has add up to less than 100%."
)


CWS_STATUS_2025 = (
    "For 2025 in current weekly status (CWS), MoSPI's 'all self-employed' share is not the sum of its two parts "
    "(own-account workers and helpers) in most states, and the shares add up to less than 100%. The site uses the "
    "usual status (PS+SS) figures, where they add up."
)


STATES_LEFT_OUT = (
    "Until December 2026, MoSPI's data service gave 14 states (Jammu & Kashmir to West Bengal, in alphabetical order) "
    "each other's quarterly figures from October-December 2020 to April-June 2025, and each other's participation in "
    "July-September 2025 (January-March 2025 was not published): MoSPI's bulletins have, for example, Jharkhand's "
    "participation where the service had Jammu & Kashmir's. It now serves participation with the right states, but no longer the worker ratio and unemployment to "
    "2024, which are kept from the earlier download for All India and the other states. These states' combinations are "
    "left out; the site does not show quarterly figures by state."
)
QUARTER_TOL = 1.0  # points: a quarter against the mean of its months (at most 0.7 apart in 2025 and 2026)


def check_rates(ds: dict, report: Report) -> None:
    failures, allowed, notes = [], Allowed(), []
    checked = 0
    for r in ds["plfs"]["rates"]:
        if r["left_out"]:
            if r["left_out"] == STATES_MIXED_UP:
                allowed.add(STATES_LEFT_OUT, cell(r))
            else:
                allowed.add(LEFT_OUT, f"{cell(r)}: {r['left_out']}")
            continue
        if None in (r["lfpr"], r["wpr"], r["ur"]):
            continue
        checked += 1
        gap, tol = identity_gap(r)
        if gap > tol:
            msg = f"{cell(r)}: participation {r['lfpr']}, unemployment {r['ur']}, worker ratio {r['wpr']} ({gap:.2f} points off)"
            if gap <= SMALL_GAP:
                notes.append(f"Within {SMALL_GAP} points, shown: {msg}")
            else:
                failures.append(msg)
    report.add("Jobs: worker ratio = participation × (1 − unemployment rate)", checked, failures, notes, allowed)


def check_quarters(ds: dict, report: Report) -> None:
    """Each quarter's All-India rates are close to the mean of its three months (published from 2025). The three rates
    of a quarter given under the wrong labels still agree with each other, so only this notices it."""
    failures, checked = [], 0
    dims = ("state", "sector", "gender", "age")
    months = {(r["year"], r["period"], *(r[d] for d in dims)): r for r in ds["plfs"]["rates"] if r["frequency"] == "monthly"}
    for r in ds["plfs"]["rates"]:
        if r["frequency"] != "quarterly" or r["left_out"]:
            continue
        q = int(r["period"][1:])
        ms = [months.get((r["year"], f"{m:02d}", *(r[d] for d in dims))) for m in range(3 * q - 2, 3 * q + 1)]
        if None in ms:
            continue
        for name in ("lfpr", "wpr", "ur"):
            values = [m[name] for m in ms]
            if r[name] is None or None in values:
                continue
            checked += 1
            mean = sum(values) / 3
            if abs(r[name] - mean) > QUARTER_TOL:
                failures.append(f"{name}, {cell(r)}: {r[name]}, but its three months average {mean:.1f}")
    report.add("Jobs: each quarter's All-India rates are close to the average of its months", checked, failures)


NOT_PUBLISHED = {("quarterly", "2025", "Q1")}  # MoSPI published no quarterly PLFS figures for January-March 2025


def check_periods(ds: dict, report: Report) -> None:
    """Participation, worker ratio and unemployment for All India (aged 15 and over) are there for every quarter and month,
    in each sector from its first one on, so that figures MoSPI's data service drops do not just vanish from the site. A
    figure left out for its value (LEFT_OUT) counts as there. MoSPI may publish a new quarter or month in stages: what
    the newest one lacks is a note, unless an earlier download had it."""
    failures, notes, checked = [], [], 0
    had = ds["plfs"].get("had", set())
    have = {(r["frequency"], r["year"], r["period"], r["sector"], r["gender"], name)
            for r in ds["plfs"]["rates"] for name in ("lfpr", "wpr", "ur")
            if r["state"] == "All India" and r["age"] == "15 years and above" and r[name + "_as_printed"] not in MISSING}
    for freq, names in (("quarterly", [f"Q{q}" for q in range(1, 5)]), ("monthly", [f"{m:02d}" for m in range(1, 13)])):
        known = {k for k in have | had if k[0] == freq}
        newest = max((k[1:3] for k in known), default=None)
        for sector in sorted({k[3] for k in known}):
            first = min(k[1:3] for k in known if k[3] == sector)
            for year, p in ((str(y), p) for y in range(int(first[0]), int(newest[0]) + 1) for p in names):
                if not first <= (year, p) <= newest or (freq, year, p) in NOT_PUBLISHED:
                    continue
                for gender in ("person", "male", "female"):
                    checked += 1
                    group = (freq, year, p, sector, gender)
                    gone = [n for n in ("lfpr", "wpr", "ur") if (*group, n) not in have]
                    if not gone:
                        continue
                    text = f"{freq} {year} {p}, All India, {sector}, {gender}: no {', '.join(gone)}"
                    if (year, p) == newest and not any((*group, n) in had for n in gone):
                        notes.append(f"Not published yet: {text}")
                    else:
                        failures.append(text)
    report.add("Jobs: no quarter or month missing", checked, failures, notes)


def check_years(ds: dict, report: Report) -> None:
    """Each year's annual figures have what the pages show and the year before has. A new year that MoSPI publishes in
    stages is a note, and is not on the site until it is complete (years.py). A year that lacks what an earlier download
    had, or that a newer one has followed, fails. A state MoSPI has no figures of any more is a note."""
    p = ds["plfs"]
    failures, notes = [], []
    for x in p.get("incomplete", []):
        text = f"{x['group']}, {x['year']}: some or all missing of {'; '.join(x['lacks'])}"
        if x["held"]:
            notes.append(f"Not on the site yet: {text}")
        else:
            failures.append(text)
    tables = years.site_tables(p)
    checked = sum(len({r["year"] for name in names for r in tables[name]}) for names in years.GROUPS.values())
    report.add("Jobs: every year on the site is complete", checked, failures, notes + years.states_gone(p))


# All-India figures of past quarters known to be wrong in MoSPI's data service: gaps in the site's quarterly chart
KNOWN_GAPS = {("2019", "Q2", "person"), ("2019", "Q2", "male"), ("2019", "Q2", "female"), ("2021", "Q3", "person")}
MEN_ABOVE_WOMEN = 10  # points: men's participation and worker ratio (15 and over) are 17 to 55 above women's so far


def check_sexes(ds: dict, report: Report) -> None:
    """MoSPI has served quarters with the sexes swapped (sources.PLFS_BULLETIN). In all three rates at once, they still
    agree with each other, but women then work more than men. In one rate only, they break the identity and would just be
    left out, so an All-India quarter before the monthly figures start may not be left out unless it is known."""
    failures, checked = [], 0
    rows = [r for r in ds["plfs"]["rates"] if r["state"] == "All India" and r["age"] == "15 years and above"]
    group = [d for d in RATE_DIMS if d != "gender"]
    by = {(r["gender"], r["frequency"], *(r.get(d) for d in group)): r for r in rows if not r["left_out"]}
    for k, women in by.items():
        men = by.get(("male", *k[1:]))
        if k[0] != "female" or not men:
            continue
        for name in ("lfpr", "wpr"):
            if None in (men[name], women[name]):
                continue
            checked += 1
            if men[name] < women[name] + MEN_ABOVE_WOMEN:
                failures.append(f"{name}, {cell(women)}: men {men[name]}, women {women[name]}; are the sexes swapped?")
    for r in rows:
        if r["frequency"] == "quarterly" and r["year"] < "2025":
            checked += 1
            if r["left_out"] and (r["year"], r["period"], r["gender"]) not in KNOWN_GAPS:
                failures.append(f"{cell(r)}: newly left out ({r['left_out']})")
    report.add("Jobs: men's and women's All-India figures are not swapped", checked, failures)


# Broad industry -> (least points by which men's share is above women's, least by which rural is above urban) for All India:
# more men than women work in industry and construction, and farming is rural. About half the smallest gap so far.
INDUSTRY_GAPS = {"05-43 (secondary)": (3.0, None), "01-03 (agriculture)": (None, 19.0)}
INDUSTRY_SUM_TOL = 0.25  # points: a group whose three shares are further from 100% has a typing error


def check_industry(ds: dict, report: Report) -> None:
    """All India's shares of workers by broad industry are not under the wrong sex or sector. The shares of each group add
    up to 100% wherever they are filed, so only this notices it. Quarterly shares are in the downloads only. A group that
    does not add up has a typing error or lacks a share: it is not tested here (check_distribution notes it)."""
    failures, checked = [], 0
    groups: dict[tuple, dict[str, float]] = defaultdict(dict)
    for r in ds["plfs"]["distribution"]:
        name = BROAD_INDUSTRY.get(r["category"], r["category"])
        if r["state"] == "All India" and r["breakdown"] in ("broad_industry_work", "nic_group") and r["value"] is not None \
                and name in BROAD_INDUSTRY.values() and name != "all":
            groups[(r["frequency"], r["year"], r["period"], r["status"], r["sector"], r["gender"])][name] = r["value"]
    by = {(name, *k): v for k, shares in groups.items() if abs(sum(shares.values()) - 100) <= INDUSTRY_SUM_TOL
          and min(shares.values()) >= 0 for name, v in shares.items()}
    for (name, *when, sector, gender), v in by.items():
        men, rural = INDUSTRY_GAPS.get(name, (None, None))
        for least, other, what in (
                (men if gender == "male" else None, (sector, "female"), "women's"),
                (rural if sector == "rural" else None, ("urban", gender), "the urban share")):
            w = by.get((name, *when, *other))
            if least is None or w is None:
                continue
            checked += 1
            if v < w + least:
                failures.append(f"{' '.join(str(x) for x in when if x)}, {name}, All India, {sector}, {gender}: {v}, {what} "
                                f"{w}; are the sexes or sectors swapped?")
    # persons lie between men and women, and rural + urban between rural and urban: one of the parts under the total's name
    fields = ["name", "frequency", "year", "period", "status", "sector", "gender"]
    c, bad = brackets([{**dict(zip(fields, k)), "value": v} for k, v in by.items()], fields)
    failures += [f"{' '.join(r[f] for f in fields[1:5] if r[f])}, {r['name']}, All India, {r['sector']}, {r['gender']}: {msg}"
                 for r, msg in bad]
    report.add("Jobs: All India's shares of workers by industry are not swapped", checked + c, failures)


def brackets(rows: list[dict], key_fields: list[str], value: str = "value", tol: float = 0.1):
    """(checked, problems): totals outside their two parts (persons vs men and women, rural + urban vs rural and urban)."""
    idx = {tuple(r.get(k) for k in key_fields): r for r in rows if r.get(value) is not None}
    checked, bad = 0, []
    for field, total, parts in (("gender", "person", ("male", "female")), ("sector", "rural + urban", ("rural", "urban"))):
        i = key_fields.index(field)
        for k, r in idx.items():
            if k[i] != total:
                continue
            ps = [idx.get(k[:i] + (p,) + k[i + 1:]) for p in parts]
            if None in ps:
                continue
            checked += 1
            a, b, v = ps[0][value], ps[1][value], r[value]
            t = max(tol, max(abs(a), abs(b), abs(v)) * 0.0005)
            if not (min(a, b) - t <= v <= max(a, b) + t):
                bad.append((r, f"{field} {total} {v} outside {parts[0]} {a} and {parts[1]} {b}"))
    return checked, bad


def check_brackets(ds: dict, report: Report) -> None:
    failures, notes = [], []
    checked = 0
    shown = [r for r in ds["plfs"]["rates"] if not r["left_out"]]
    for name in ("lfpr", "wpr", "ur"):
        c, bad = brackets(shown, ["frequency"] + RATE_DIMS, name)
        checked += c
        failures += [f"{name}, {cell(r)}: {msg}" for r, msg in bad]
    keys = ["frequency", "year", "period", "state", "sector", "gender"]
    for kind, extra, tol in (("conditions", ["condition"], 0.1), ("earnings", ["kind"], 1)):
        c, bad = brackets(ds["plfs"][kind], keys + extra, tol=tol)
        checked += c
        for r, msg in bad:
            text = f"{kind}, {cell(r)} {r.get('condition', r.get('kind'))}: {msg}"
            if r["frequency"] == "annual" and r["year"] not in years.held(ds["plfs"], kind):  # the ones on the site
                failures.append(text)
            else:
                notes.append(f"Not shown on the site: {text}")
    report.add("Jobs: persons lie between men and women, rural + urban between rural and urban", checked, failures, notes)


def check_distribution(ds: dict, report: Report) -> None:
    """Shares of workers by one breakdown add up to 100%."""
    failures, allowed, notes = [], Allowed(), []
    groups: dict[tuple, dict] = defaultdict(dict)
    for r in ds["plfs"]["distribution"]:
        if r["category"].lower() == "all":
            continue
        g = groups[(r["frequency"], r["breakdown"], r["year"], r["period"], r["state"], r["sector"], r["gender"], r["status"])]
        g[r["category"]] = r["value"]
        if r["value"] is None and r["value_as_printed"] not in MISSING:
            g["_bad"] = True
    # Whether a year has nothing but cut figures: annual, by industry or occupation, none with a second decimal
    only_cut: dict[tuple, bool] = defaultdict(lambda: True)
    for r in ds["plfs"]["distribution"]:
        k = (r["frequency"], r["breakdown"], r["year"])
        if k[0] != "annual" or not k[1].startswith(CUT_BREAKDOWNS) or len(str(r["value_as_printed"]).partition(".")[2]) > 1:
            only_cut[k] = False
    categories: dict[tuple, set] = defaultdict(set)  # every category a breakdown has anywhere
    for (freq, b, *_), cats in groups.items():
        categories[(freq, b)] |= set(cats) - {"_bad"}
    checked = 0
    waiting = years.held(ds["plfs"], "workers")
    for (freq, b, year, per, state, sector, gender, status), cats in sorted(groups.items()):
        bad_value = cats.pop("_bad", False)
        where = f"{freq} {b}: {year}{' ' + per if per else ''}, {state}, {sector}, {gender}, {status}"
        problems: list[str] = []
        rule = None
        vals = [v for v in cats.values() if v is not None]
        if not vals or all(v == 0 for v in vals):
            if state == "Chandigarh" and sector == "rural":
                allowed.add(NO_SAMPLE, where)
                continue
            problems.append(f"{where}: no figures")
        else:
            checked += 1
            if bad_value:
                rule = BAD_VALUE
            if b == "broad_status_employment":
                if state == "All India":
                    rule = ALL_INDIA_STATUS
                elif status == "CWS" and year == "2025":
                    rule = CWS_STATUS_2025
                own = {c[:2]: v for c, v in cats.items()}
                total = sum(own.get(x) or 0 for x in ("1.", "2.", "4.", "5."))
                checked += 1
                if abs((own.get("1.") or 0) + (own.get("2.") or 0) - (own.get("3.") or 0)) > SUBTOTAL_TOL:
                    problems.append(f"{where}: all self-employed {own.get('3.')} ≠ {own.get('1.')} + {own.get('2.')}")
                tol = SHARE_SUM_TOL
            else:
                total = sum(vals)
                each = SHARE_CUT if total < 100 and only_cut[(freq, b, year)] else SHARE_ROUNDING
                tol = max(SHARE_SUM_TOL, each * len(vals))
            if abs(total - 100) > tol:
                missing = sorted(categories[(freq, b)] - set(cats))
                if missing and total < 100 and rule is None and not (
                        freq == "annual" and state == "All India" and b not in {*DETAIL_BREAKDOWNS, "nco_division"}):
                    rule = MISSING_CATEGORY
                    problems.append(f"{where}: shares add up to {total:.1f}%; no figure for {'; '.join(missing)}")
                else:
                    none = f"; no figure for {'; '.join(missing)}" if missing else ""
                    problems.append(f"{where}: shares add up to {total:.1f}%{none}")
        for msg in problems:
            if rule:
                allowed.add(rule, msg)
            elif freq != "annual" or (status != "PS+SS" and b != "broad_industry_work") or year in waiting:
                notes.append(f"Not shown on the site: {msg}")
            else:
                failures.append(msg)
    report.add("Jobs: shares of workers add up to 100%", checked, failures, notes, allowed)
