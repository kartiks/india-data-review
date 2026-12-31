"""Checks that the published national accounts hang together, and that every
figure on the site can be traced to an official source.

1. Source rows: every row read has a known year, stage, industry and sector.
2. Accounting identities, for every series, year, estimate stage and price basis:
   - the eight industries add up to total GVA; group industries = their parts;
     each industry's sub-industries (crops, livestock, ...) are a complete, known set and add up to it
   - GDP = GVA + net taxes on products; net taxes = taxes - subsidies
   - NDP = GDP - depreciation; GNI = GDP + net primary income from abroad;
     GNDI = GNI + net current transfers from abroad
   - investment and saving by institutional sector add up to the total
3. Growth rates: every published GDP growth rate is reproduced from the
   published GDP levels (against the previous year's estimate available then).
4. Quarters add up to the year; published quarterly growth matches the levels exactly (rounded, or truncated
   to one decimal as MoSPI's API does in the 2011-12 series).
5. The back series (1950-51 to 2011-12) joins the current series in 2011-12.
6. Spending side: the gap between GDP and its spending components
   ("discrepancies") is listed for review.
7. Budget: the GDP assumption is found in every budget and its stated growth
   reproduces from the two numbers printed with it.
8. Forecasts: every quoted forecast sentence is found in the official document.
9. Population and figures per person: population read cleanly from its sources,
   and per-person figures reproduce MoSPI's published ones (see population_checks.py).
10. State accounts: identities, growth, per-person figures and the sum of states
   against India's GDP (see states_checks.py).
11. Text: no '<', '>' or control characters in any key or value of the data files
   (pipeline_common.data_text).

Exceptions are allowed only through KNOWN_EXCEPTIONS and KNOWN_RULES, each with a reason, and are counted in
validation_summary.json.
Writes gdp/data/validation_report.md and validation_summary.json; exits non-zero on any failure.
"""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from pipeline_common import log as pipeline_log
from pipeline_common.data_text import check_data_text
from pipeline_common.report import Allowed, Exceptions, Report
from pipeline_common.text import fy, fy_start, prev_fy

from . import energy_checks, population_checks, states_checks, world_checks
from .ids import BROAD, GROUPS, STAGE_ORDER
from .forecasts import verify_quotes
from .sources import BUDGETS, LATEST_BUDGET

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

LEVEL_TOL = 10  # ₹ crore: published figures are rounded to the crore, so sums can be a few crore off
GROWTH_TOL = 0.051  # points: growth rates are printed to one decimal (off by up to 0.05), plus float slack
# A published growth rate further than this from every reading of the levels is treated as an error.
GROSS_GROWTH_GAP = 1.5
# Series where MoSPI's API keeps the estimates every rate was measured against, so every rate (annual and quarterly,
# GDP and industries) must match the levels to within rounding.
EXACT_GROWTH_SERIES = {"2022-23"}

# The sub-industries MoSPI publishes for each industry (ids from pipeline_common.text.slug), as one or more
# complete sets. An estimate that has sub-industries for an industry must have exactly one of its sets, and they
# must add up to it.
SUBINDUSTRIES = {
    "agriculture": [["crops", "livestock", "forestry_and_logging", "fishing_and_aquaculture"]],
    "manufacturing": [["food_products_beverages_and_tobacco", "textiles_apparel_and_leather_products",
                       "metal_products", "machinery_and_equipment", "other_manufactured_goods"]],
    "trade_hotels": [["trade_repair_services", "hotels_restaurants"]],
    "transport_comm": [
        ["railways", "road_transport", "water_transport", "air_transport", "services_incidental_to_transport",
         "storage", "communication_services_related_to_broadcasting"],
        # the back series before 2004-05 gives road, water, air and incidental services as one figure
        ["railways", "transport_by_other_means", "storage", "communication_services_related_to_broadcasting"],
    ],
}

# (check id, key) -> reason. Keys are the message prefixes the checks produce.
KNOWN_EXCEPTIONS: dict[tuple[str, str], str] = {
    ("source", "nas/2011-12/Current/Annually/ind19: row with year '1999'"):
        "MoSPI's API returns one Gross National Disposable Income row (First Advance Estimate, ₹3,62,04,793 crore) "
        "labelled with the year '1999'. No fiscal year is given, so the row is left out. The value matches no other "
        "GNDI figure in the series and does not affect GDP or growth.",
    ("industry_growth", "2011-12 series, 2019-20 AE2, total: published nominal growth 3.3%"):
        "MoSPI's API gives 3.3% for nominal GVA growth in the Second Advance Estimates of 2019-20, but the same "
        "release's GVA levels give 7.3% over every estimate of 2018-19, and nominal GDP growth in that release is "
        "7.4%. The rate looks mistyped in the API. The site shows the latest estimate of 2019-20 (RE3), not this one.",
    # Forecast sentences that do not name their year; the year is read from the text around them.
    ("forecast", "Economic Survey (Ministry of Finance), Economic Survey 2015-16 → 2016-17: the quotes name no fiscal year"):
        "Neither sentence names the year: 'the 7 to 7¾ per cent range' and '7.0 to 7.75 per cent in the coming "
        "year'. The paragraphs they conclude (Volume I, 1.45-1.49) weigh oil prices 'next fiscal year compared "
        "with ... 2015-16', so the year is 2016-17.",
    ("forecast", "Economic Survey (Ministry of Finance), Economic Survey 2023-24 → 2024-25: the quotes name no fiscal year"):
        "The sentence does not name the year; it closes the Survey's Outlook section, which opens (paragraph 1.52, "
        "the page before) with 'the prospects for FY25', i.e. 2024-25.",
    ("forecast", "Reserve Bank of India, monetary policy statements, First Quarter Review of Monetary Policy 2011-12 → "
                 "2011-12: the quotes name no fiscal year"):
        "The sentence retains the projection 'as set out in the May 3 Policy Statement'; paragraph 36, just before "
        "it, says that statement 'projected baseline real GDP growth for 2011-12 at around 8.0 per cent'.",
    ("forecast", "Reserve Bank of India, monetary policy statements, Second Quarter Review of Monetary Policy 2013-14 → "
                 "2013-14: the quotes name no fiscal year"):
        "The sentence gives 5.0 per cent 'for the year as a whole'; the same sentence begins with growth 'in the "
        "second half of 2013-14 relative to the first half', so the year is 2013-14.",
    ("forecast", "Reserve Bank of India, monetary policy statements, Governor's Statement – Seventh Bi-monthly Monetary "
                 "Policy Statement, 2019-20 (off-cycle, COVID) → 2020-21: the quotes name no fiscal year"):
        "This record holds no projection: the sentence says why the MPC gave none. It follows 'as regards the "
        "outlook for 2020-21' in the same statement, so the record is for 2020-21.",
}
INTRO = ("National and state accounts (MoSPI), the Union Budget's GDP assumption and published forecasts. "
         "Every allowed exception lists its reason.")


BACK_ADDITIVITY = (
    "MoSPI's back series links each industry's older figures to the 2011-12 base separately, so before 2004-05 "
    "the industries do not add up exactly to total GVA (about 5% apart in 1950-51, 0.3% in 2000-01), nor the "
    "sub-industries to their industry (up to about 19% for transport's parts in the 1950s); both are exact from "
    "2004-05, where the back series was recompiled in full. Industry shares on the site for these years are "
    "shares of the sum of industries."
)
EARLY_NET_TAXES = (
    "In MoSPI's API, net taxes on products for the First Advance and Provisional Estimates of 2014-15 and 2015-16 "
    "do not equal GDP minus GVA from the same release. GDP and GVA are the published headline figures (the "
    "February 2015 release put 2014-15 real GVA at ₹98.58 lakh crore, as here), so they are shown; net taxes for "
    "these four releases are not used."
)
EARLY_INDUSTRY_GROWTH = (
    "The First Advance and Provisional Estimates of 2014-15 were the first releases on the 2011-12 base. Their "
    "industry growth rates were measured against 2013-14 as estimated at the time; MoSPI's API keeps 2013-14 only "
    "as later revised (RE2, RE3 and the additional revision of 2011-12 to 2013-14), which moved some industries' "
    "levels by several percent. The site shows the latest estimate of 2014-15."
)
# (check, test on the message) -> reason, for whole families of known differences.
KNOWN_RULES = [
    ("industry_growth", lambda m: m.startswith(("2011-12 series, 2014-15 AE1,", "2011-12 series, 2014-15 PE,")),
     EARLY_INDUSTRY_GROWTH),
    # Only sums that are off (" — printed … parts give …"); a missing or unknown sub-industry always fails.
    ("identity", lambda m: m.startswith("2011-12-back series, ") and int(m[21:25]) < 2004 and " — printed " in m,
     BACK_ADDITIVITY),
    ("identity", lambda m: any(m.startswith(f"2011-12 series, {y}, {s},") for y in ("2014-15", "2015-16") for s in ("AE1", "PE"))
     and "GDP = GVA + net taxes" in m, EARLY_NET_TAXES),
]
EXCEPTIONS = Exceptions(KNOWN_EXCEPTIONS, KNOWN_RULES)


def allowed() -> Allowed:
    """A section's allowed exceptions, looked up in EXCEPTIONS. No CSV lists the cases a section leaves out of the
    report, so the report does not point to one."""
    return Allowed(EXCEPTIONS, more_hint="")


def nodes(ds: dict, freq: str = "annual"):
    """(series, period, stage, node) for every published estimate."""
    for series, freqs in ds["data"].items():
        for period, stages in freqs.get(freq, {}).items():
            for stage, node in stages.items():
                yield series, period, stage, node


def where(series: str, period: str, stage: str, price: str) -> str:
    return f"{series} series, {period}, {stage}, {'current' if price == 'cur' else 'constant'} prices"


def check_source(ds: dict, report: Report) -> None:
    known = allowed()
    failures = known.sort_out("source", ds["source_problems"])
    notes = [f"Left out: {d}" for d in ds["duplicate_rows"]]
    notes += [f"Read from the download of {e['fetched_on']} (since revised; sources/snapshots/): {e['series']} "
              f"series, {e['year']}{' ' + e['quarter'] if e['quarter'] else ''} {e['stage']}, {len(e['indicators'])} "
              "indicators" for e in ds.get("earlier_releases", [])]
    with open(DATA / "national_accounts.csv", encoding="utf-8") as f:
        rows = sum(1 for _ in f) - 1
    report.add("Every published row is understood", rows, failures, notes, known)


def sum_check(target: dict | None, parts: list[dict | None], price: str) -> tuple[bool, float, float] | None:
    if not target or price not in target or any(not p or price not in p for p in parts):
        return None
    s = sum(p[price] for p in parts)
    return abs(s - target[price]) <= LEVEL_TOL, target[price], s


def subindustry_problem(ind: str, sub: dict, total: dict | None) -> str | None:
    """Why the sub-industries published for an industry cannot be added up to it, or None. A part missing, an
    unknown part or a missing industry figure would otherwise make the sum check skip silently."""
    if ind not in SUBINDUSTRIES:
        return f"not expected for this industry ({', '.join(sorted(sub))}): add its sub-industries to SUBINDUSTRIES"
    sets = SUBINDUSTRIES[ind]
    if set(sub) not in [set(s) for s in sets]:
        best = min(sets, key=lambda s: len(set(s) ^ set(sub)))
        missing, extra = sorted(set(best) - set(sub)), sorted(set(sub) - set(best))
        return "; ".join(x for x in (f"missing {', '.join(missing)}" if missing else "",
                                     f"unexpected {', '.join(extra)}" if extra else "") if x)
    if not total:
        return f"published, but {ind} itself is not"
    return None


def check_identities(ds: dict, report: Report) -> None:
    failures, notes = [], []
    checked = 0
    stats: dict[str, int] = defaultdict(int)
    known = allowed()

    def test(name: str, loc: str, res) -> None:
        nonlocal checked
        if res is None:
            return
        checked += 1
        stats[name] += 1
        ok, printed, computed = res
        if not ok:
            msg = f"{loc}: {name} — printed {printed:,.0f}, parts give {computed:,.0f} ({printed - computed:+,.0f})"
            failures.extend(known.sort_out("identity", [msg]))

    for freq in ("annual", "quarterly"):
        for series, period, stage, n in nodes(ds, freq):
            gva = n.get("gva_by_industry", {})
            subs = n.get("gva_sub", {})
            for ind, sub in list(subs.items()):
                if problem := subindustry_problem(ind, sub, gva.get(ind)):
                    checked += 1
                    failures.append(f"{series} series, {period}, {stage}: sub-industries of {ind}: {problem}")
                    subs = {k: v for k, v in subs.items() if k != ind}
            for price in ("cur", "con"):
                loc = where(series, period, stage, price)
                if not any(gva.get(i, {}).get("summed") for i in BROAD):
                    test("8 industries = total GVA", loc, sum_check(gva.get("total"), [gva.get(i) for i in BROAD], price))
                for group, parts in GROUPS.items():
                    if not gva.get(group, {}).get("summed"):
                        test("industry group = its parts", loc, sum_check(gva.get(group), [gva.get(p) for p in parts], price))
                fine = [i for g in GROUPS.values() for i in g] + [i for i in BROAD if i not in GROUPS]
                if any(gva.get(i, {}).get("summed") for i in BROAD):
                    test("finer industries = total GVA (where groups are not published)", loc,
                         sum_check(gva.get("total"), [gva.get(i) for i in fine], price))
                for ind, sub in subs.items():
                    lacking = sorted(k for k, v in sub.items() if price not in v)
                    if price in gva[ind] and lacking:
                        checked += 1
                        failures.append(f"{loc}: sub-industries of {ind}: no figure for {', '.join(lacking)}")
                    else:
                        test("sub-industries = industry", loc, sum_check(gva[ind], list(sub.values()), price))
                test("GDP = GVA + net taxes on products", loc, sum_check(n.get("gdp"), [gva.get("total"), n.get("net_taxes")], price))
                if n.get("product_taxes") and n.get("product_subsidies") and price in n["product_taxes"]:
                    neg = {price: -n["product_subsidies"][price]} if price in n["product_subsidies"] else None
                    test("net taxes = taxes − subsidies", loc, sum_check(n.get("net_taxes"), [n["product_taxes"], neg], price))
                if n.get("cfc") and price in n["cfc"]:
                    test("NDP = GDP − depreciation", loc, sum_check(n.get("ndp"), [n.get("gdp"), {price: -n["cfc"][price]}], price))
                test("GNI = GDP + net primary income from abroad", loc,
                     sum_check(n.get("gni"), [n.get("gdp"), n.get("primary_income_row")], price))
                test("GNDI = GNI + net current transfers from abroad", loc,
                     sum_check(n.get("gndi"), [n.get("gni"), n.get("transfers_row")], price))
                for ind in ("gfcf", "saving", "cfc"):
                    by = n.get(f"{ind}_by_sector")
                    if by:
                        sectors = ["public_nonfin", "private_nonfin", "public_fin", "private_fin", "government", "households"]
                        test(f"{ind} by sector = total", loc, sum_check(n.get(ind), [by.get(s) for s in sectors], price))
    notes.insert(0, "Checks run: " + "; ".join(f"{k} ({v})" for k, v in sorted(stats.items())))
    # One example of each reason: the back series alone has hundreds of cases.
    report.add("Accounting identities hold in every estimate", checked, failures, notes, known, limit=1)


def check_growth(ds: dict, report: Report) -> None:
    """Each published growth rate must follow from the levels: this year's estimate vs an estimate of last year."""
    failures, notes, unreproduced = [], [], []
    known = allowed()
    checked = 0
    pairing: dict[tuple[str, str], int] = defaultdict(int)
    for series, freqs in ds["data"].items():
        annual = freqs.get("annual", {})
        for year, stages in annual.items():
            prev_year = prev_fy(year)
            prev = annual.get(prev_year, {})
            for stage, n in stages.items():
                g = n.get("growth", {}).get("gdp")
                if not g:
                    continue
                for price, key in (("con", "real"), ("cur", "nominal")):
                    if key not in g or price not in n.get("gdp", {}):
                        continue
                    checked += 1
                    hits = [ps for ps, pn in prev.items() if price in pn.get("gdp", {})
                            and abs((n["gdp"][price] / pn["gdp"][price] - 1) * 100 - g[key]) <= GROWTH_TOL]
                    if hits:
                        best = max(hits, key=lambda s: STAGE_ORDER.get(s, 99))
                        pairing[(stage, best)] += 1
                    elif not prev:
                        notes.append(f"{series} series, {year} {stage}: {key} growth {g[key]}% not checkable (no {prev_year} levels)")
                    else:
                        calcs = {ps: (n["gdp"][price] / pn["gdp"][price] - 1) * 100
                                 for ps, pn in prev.items() if price in pn.get("gdp", {})}
                        opts = ", ".join(f"{ps} {v:.2f}%" for ps, v in calcs.items())
                        msg = f"{series} series, {year} {stage}: published {key} growth {g[key]}%, levels give {opts}"
                        gap = min(abs(v - g[key]) for v in calcs.values())
                        if gap > GROSS_GROWTH_GAP or series in EXACT_GROWTH_SERIES:
                            failures.extend(known.sort_out("growth", [msg]))
                        else:
                            unreproduced.append(msg)
    notes.insert(0, "Which estimate of the previous year each stage's growth is measured against: "
                 + "; ".join(f"{a} vs {b} ({c})" for (a, b), c in sorted(pairing.items())))
    if unreproduced:
        notes.insert(1, f"{len(unreproduced)} published rates are within {GROSS_GROWTH_GAP} points of the levels but not "
                     "exact. Each was measured against an estimate of the previous year that MoSPI's API no longer "
                     "keeps (it keeps one figure per year and stage, after later revisions). The site shows growth "
                     "rates as MoSPI announced them. Listed for review:")
        notes[2:2] = unreproduced
    report.add("Published GDP growth rates follow from published GDP levels", checked, failures, notes, known)


def check_industry_growth(ds: dict, report: Report) -> None:
    """Each published industry growth rate (annual and quarterly) must follow from that industry's GVA levels:
    this period's estimate vs an estimate of the same period a year earlier."""
    failures, unreproduced = [], []
    known = allowed()
    checked = uncheckable = 0
    for freq in ("annual", "quarterly"):
        for series, period, stage, n in nodes(ds, freq):
            year, _, quarter = period.partition(" ")
            prev_period = prev_fy(year) + (f" {quarter}" if quarter else "")
            prev = ds["data"][series][freq].get(prev_period, {})
            levels = n.get("gva_by_industry", {})
            for ind, g in n.get("gva_growth", {}).items():
                for price, key in (("con", "real"), ("cur", "nominal")):
                    if key not in g or price not in levels.get(ind, {}):
                        continue
                    calcs = {ps: (levels[ind][price] / pn["gva_by_industry"][ind][price] - 1) * 100
                             for ps, pn in prev.items() if price in pn.get("gva_by_industry", {}).get(ind, {})}
                    if not calcs:
                        uncheckable += 1
                        continue
                    checked += 1
                    gap = min(abs(v - g[key]) for v in calcs.values())
                    if gap <= GROWTH_TOL:
                        continue
                    opts = ", ".join(f"{ps} {v:.2f}%" for ps, v in calcs.items())
                    msg = f"{series} series, {period} {stage}, {ind}: published {key} growth {g[key]}%, levels give {opts}"
                    if gap > GROSS_GROWTH_GAP or series in EXACT_GROWTH_SERIES:
                        failures.extend(known.sort_out("industry_growth", [msg]))
                    else:
                        unreproduced.append((gap, msg))
    notes = []
    if uncheckable:
        notes.append(f"{uncheckable} published rates not checkable (no levels for the year before).")
    if unreproduced:
        notes.append(f"{len(unreproduced)} published rates in the 2011-12 series are within {GROSS_GROWTH_GAP} points of "
                     "the levels but not exact: as for GDP, each was measured against an estimate of the year before "
                     "that MoSPI's API no longer keeps. The 20 furthest apart, for review:")
        notes += [m for _, m in sorted(unreproduced, reverse=True)[:20]]
    report.add("Published industry growth rates follow from industry GVA levels", checked, failures, notes, known)


def check_quarters(ds: dict, report: Report) -> None:
    failures, notes = [], []
    known = allowed()
    checked = 0
    for series, freqs in ds["data"].items():
        q = freqs.get("quarterly", {})
        annual = freqs.get("annual", {})
        years = sorted({p.split()[0] for p in q})
        for y in years:
            quarters = [q.get(f"{y} Q{i}", {}).get("LATEST") for i in range(1, 5)]
            if all(quarters) and y in annual:
                for price in ("cur", "con"):
                    if any(price not in qq.get("gdp", {}) for qq in quarters):
                        continue
                    s = sum(qq["gdp"][price] for qq in quarters)
                    checked += 1
                    hits = [st for st, n in annual[y].items() if abs(n.get("gdp", {}).get(price, -1e18) - s) <= LEVEL_TOL]
                    latest = max(annual[y], key=lambda st: STAGE_ORDER.get(st, 99))
                    if latest in hits:
                        continue
                    msg = f"{series} series, {y}: four quarters add to {s:,.0f} ({price}), annual {latest} is {annual[y][latest]['gdp'].get(price, 0):,.0f}"
                    if hits:
                        notes.append(f"{msg}; they match the {', '.join(hits)} instead")
                    else:
                        failures.extend(known.sort_out("quarters", [msg]))
            # quarterly growth vs same quarter a year earlier
            py = prev_fy(y)
            for i in range(1, 5):
                n, p = q.get(f"{y} Q{i}", {}).get("LATEST"), q.get(f"{py} Q{i}", {}).get("LATEST")
                g = (n or {}).get("growth", {}).get("gdp")
                if not (n and p and g):
                    continue
                for price, key in (("con", "real"), ("cur", "nominal")):
                    if key in g and price in n.get("gdp", {}) and price in p.get("gdp", {}):
                        checked += 1
                        calc = (n["gdp"][price] / p["gdp"][price] - 1) * 100
                        if not quarterly_rate_matches(calc, g[key]):
                            msg = f"{series} series, {y} Q{i}: published {key} growth {g[key]}%, levels give {calc:.2f}%"
                            failures.extend(known.sort_out("quarters", [msg]))
    notes.append("Quarterly growth must match the levels exactly: MoSPI's API rewrites quarterly rates with the "
                 "quarterly levels, and in the 2011-12 series it truncates them to one decimal instead of rounding, "
                 "so either is accepted.")
    report.add("Quarters add up to the year; quarterly growth follows from levels", checked, failures, notes, known)


def quarterly_rate_matches(calc: float, published: float) -> bool:
    """A published quarterly rate (one decimal) matches the levels' growth rounded, or truncated toward zero."""
    return abs(calc - published) <= GROWTH_TOL or abs(math.trunc(calc * 10) / 10 - published) < 1e-9


def check_join(ds: dict, report: Report) -> None:
    failures, notes = [], []
    back = ds["data"]["2011-12-back"]["annual"]["2011-12"]["BACK"]
    cur = ds["data"]["2011-12"]["annual"]["2011-12"]
    latest = max(cur, key=lambda s: STAGE_ORDER.get(s, 99))
    checked = 0
    for price in ("cur", "con"):
        checked += 1
        a, b = back["gdp"][price], cur[latest]["gdp"][price]
        msg = f"2011-12 GDP ({price}): back series {a:,.0f}, current series {latest} {b:,.0f}"
        (notes if abs(a - b) <= LEVEL_TOL else failures).append(msg)
    years = [r["year"] for r in ds["long_run"]]
    gaps = [f"{a} → {b}" for a, b in zip(years, years[1:]) if fy_start(b) != fy_start(a) + 1]
    checked += 1
    if gaps:
        failures.append(f"long-run series has gaps: {gaps}")
    notes.append(f"Long-run series runs {years[0]} to {years[-1]} without gaps.")
    report.add("Back series joins the current series", checked, failures, notes)


def check_expenditure(ds: dict, report: Report) -> None:
    """GDP minus its spending components = 'discrepancies' in MoSPI's tables. Listed, not failed."""
    notes = []
    checked = 0
    for series, period, stage, n in nodes(ds):
        comps = ["pfce", "gfce", "gfcf", "stocks", "valuables", "exports"]
        if not all(c in n and "cur" in n[c] for c in comps + ["imports", "gdp"]):
            continue
        checked += 1
        total = sum(n[c]["cur"] for c in comps) - n["imports"]["cur"]
        gap = (n["gdp"]["cur"] - total) / n["gdp"]["cur"] * 100
        if abs(gap) > 3:
            notes.append(f"{series} series, {period} {stage}: discrepancy {gap:+.1f}% of GDP (current prices)")
    notes.insert(0, "GDP is measured from production; the spending components are estimated separately, "
                 "and MoSPI shows the difference as 'discrepancies'. Gaps above 3% of GDP:")
    report.add("Spending side: size of the statistical discrepancy (for review, not failures)", checked, [], notes)


def check_budget(ds: dict, report: Report) -> None:
    failures, notes = [], []
    found = {a["budget"]: a for a in ds["budget_assumptions"]}
    checked = 0
    for start in BUDGETS:
        y = fy(start)
        checked += 1
        a = found.get(y)
        if not a:
            hint = (f" (not downloaded? LATEST_BUDGET is {LATEST_BUDGET}, set in pipeline_common/budget_glance.py: run "
                    "--fetch once the budget is published)") if start == LATEST_BUDGET else ""
            failures.append(f"Budget {y}: GDP assumption not found in Budget at a Glance{hint}")
            continue
        if a["printed_year"].replace("20", "", 1) != y and a["printed_year"] != y:
            if a["printed_year"][:4] != y[:4]:
                failures.append(f"Budget {y}: sentence is for {a['printed_year']}")
        if a.get("growth_pct") is not None:
            checked += 1
            calc = (a["gdp_crore"] / a["base_gdp_crore"] - 1) * 100
            msg = f"Budget {y}: ₹{a['gdp_crore']:,.0f} crore is {calc:.2f}% over ₹{a['base_gdp_crore']:,.0f} crore; printed {a['growth_pct']}%"
            (notes if abs(calc - a["growth_pct"]) <= GROWTH_TOL else failures).append(msg)
        if a.get("note"):
            notes.append(f"Budget {y}: {a['note']}")
    report.add("Budget GDP assumption found and consistent", checked, failures, notes)


def check_forecasts(ds: dict, report: Report) -> None:
    checked, failures, notes = verify_quotes(ds)
    known = allowed()
    failures = known.sort_out("forecast", failures)
    report.add("Every forecast is quoted from its official document", checked, failures, notes, known)


def check_revisions(ds: dict, report: Report) -> None:
    """Largest revisions between the first and latest estimate of growth (for review)."""
    notes = []
    annual = ds["data"]["2011-12"]["annual"]
    for y, stages in sorted(annual.items()):
        withg = [s for s in stages if stages[s].get("growth", {}).get("gdp", {}).get("real") is not None]
        if len(withg) < 2:
            continue
        first = min(withg, key=lambda s: STAGE_ORDER.get(s, 99))
        last = max(withg, key=lambda s: STAGE_ORDER.get(s, 99))
        a, b = stages[first]["growth"]["gdp"]["real"], stages[last]["growth"]["gdp"]["real"]
        if abs(b - a) >= 1:
            notes.append(f"{y}: real growth first {a}% ({first}), latest {b}% ({last}), revised {b - a:+.1f} points")
    report.add("Large revisions to growth (for review, not failures)", 0, [], notes)


def check_unused_exceptions(report: Report) -> None:
    """KNOWN_EXCEPTIONS entries no message matched in this run (MoSPI fixed the figure, or the message changed), for
    review, as for the state accounts. Run after every check that uses EXCEPTIONS."""
    unused = [f"{c}: {k}" for c, k in EXCEPTIONS.unused()]
    if unused:
        report.add("Known exceptions no longer needed (for review: remove them)", 0, [], unused)


def main(ds: dict | None = None, out: Path | None = None) -> int:
    """Run every check on ds (default: the saved gdp.json) and write the report to out (default: gdp/data/)."""
    ds = ds or json.loads((DATA / "gdp.json").read_text())
    report = Report(INTRO)
    EXCEPTIONS.reset()
    check_source(ds, report)
    check_identities(ds, report)
    check_growth(ds, report)
    check_industry_growth(ds, report)
    check_quarters(ds, report)
    check_join(ds, report)
    check_budget(ds, report)
    check_forecasts(ds, report)
    check_expenditure(ds, report)
    check_revisions(ds, report)
    check_unused_exceptions(report)
    population_checks.check(ds, report)
    states_checks.check(ds, report)
    energy_checks.check(report)
    world_checks.check(ds, report)
    check_data_text(out or DATA, report)
    return report.write(out or DATA)


if __name__ == "__main__":
    pipeline_log.setup(__package__)
    sys.exit(main())
