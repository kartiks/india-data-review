"""Every check fails on bad data: small hand-made datasets, each with one thing wrong, next to the same data
without it. (The RBI unit and state GDP checks are in test_rbi.py.)"""

import copy

import pytest
from conftest import failures_of, run_check

from jobs_prices_pipeline.checks import jobs, prices, prices2024, spending, states, values
from jobs_prices_pipeline.common import BROAD_INDUSTRY
from jobs_prices_pipeline.plfs import RATE_DIMS, STATES_MIXED_UP


def notes_of(check, ds) -> list[str]:
    return [n for s in run_check(check, ds).sections for n in s.notes]


# ---- source values ---------------------------------------------------------------------------------

def empty_ds(**kw) -> dict:
    return {"source_problems": [], "plfs": {"rates": [], "distribution": [], "conditions": [], "earnings": [],
                                            "unlabelled": []}, "cpi": [], "cpialrl": [], "hces": [], **kw}


def test_source_problems_fail_and_unreadable_values_are_allowed():
    assert failures_of(values.check_source, empty_ds()) == []
    assert failures_of(values.check_source, empty_ds(source_problems=["cpi/x: published twice"])) == ["cpi/x: published twice"]
    ds = empty_ds(hces=[{"year": "2023-24", "state": "Goa", "indicator": "MPCE", "value": None, "value_as_printed": "l0.8"}])
    report = run_check(values.check_source, ds)
    assert report.failures == 0 and report.sections[0].allowed[0]["cases"] == 1


# ---- jobs ------------------------------------------------------------------------------------------

def rate(gender="person", lfpr=50.0, wpr=47.5, ur=5.0, frequency="annual", **kw) -> dict:
    r = {"frequency": frequency, "year_type": "calendar", **{d: "all" for d in RATE_DIMS}, "year": "2024", "period": "",
         "state": "Bihar", "sector": "rural", "gender": gender, "age": "15+", "status": "PS+SS",
         "lfpr": lfpr, "wpr": wpr, "ur": ur, "left_out": ""}
    r.update({f"{k}_as_printed": str(r[k]) for k in ("lfpr", "wpr", "ur")}, **kw)
    return r


def plfs_ds(rates=(), distribution=(), conditions=(), earnings=()) -> dict:
    return {"plfs": {"rates": list(rates), "distribution": list(distribution), "conditions": list(conditions),
                     "earnings": list(earnings)}}


def test_rates_identity():
    assert failures_of(jobs.check_rates, plfs_ds([rate()])) == []
    assert failures_of(jobs.check_rates, plfs_ds([rate(wpr=46.0)]))  # 50 × 0.95 = 47.5
    # within SMALL_GAP: shown, with a note
    assert failures_of(jobs.check_rates, plfs_ds([rate(wpr=47.3)])) == []
    assert any("Within" in n for n in notes_of(jobs.check_rates, plfs_ds([rate(wpr=47.3)])))
    # left out by the build: allowed, not checked
    assert failures_of(jobs.check_rates, plfs_ds([rate(wpr=46.0, left_out="inconsistent")])) == []


def test_states_given_each_others_figures_are_listed_under_their_own_reason():
    report = run_check(jobs.check_rates, plfs_ds([rate(left_out=STATES_MIXED_UP), rate(left_out="inconsistent: x")]))
    assert [(a["reason"], a["cases"]) for a in report.sections[0].allowed] == [(jobs.STATES_LEFT_OUT, 1), (jobs.LEFT_OUT, 1)]


def test_a_quarter_under_the_wrong_labels_is_far_from_its_months():
    """MoSPI's April-June 2025 with the sexes and sectors swapped: men, rural + urban, had the figure for all persons in
    villages. The three rates still agree with each other, so only their months show it."""
    def ds(lfpr, wpr, ur):
        kw = {"year": "2025", "state": "All India", "sector": "rural + urban", "gender": "male", "status": ""}
        months = [rate(lfpr=v, wpr=v * 0.946, ur=5.4, frequency="monthly", period=p, **kw)
                  for p, v in (("04", 77.7), ("05", 77.0), ("06", 76.9))]
        return plfs_ds([*months, rate(lfpr=lfpr, wpr=wpr, ur=ur, frequency="quarterly", period="Q2", **kw)])

    assert failures_of(jobs.check_quarters, ds(77.3, 73.1, 5.4)) == []
    swapped = ds(57.1, 54.4, 4.8)
    assert failures_of(jobs.check_rates, swapped) == []
    fails = failures_of(jobs.check_quarters, swapped)
    assert len(fails) == 2 and "lfpr" in fails[0] and "57.1, but its three months average 77.2" in fails[0]
    # nothing to compare with: a month not published
    assert run_check(jobs.check_quarters, plfs_ds(ds(57.1, 54.4, 4.8)["plfs"]["rates"][1:])).checks == 0


def test_totals_between_their_parts():
    def rates(person):
        return [rate("person", lfpr=person, wpr=person * 0.95), rate("male", lfpr=60.0, wpr=57.0), rate("female", lfpr=40.0, wpr=38.0)]

    assert failures_of(jobs.check_brackets, plfs_ds(rates(50.0))) == []
    fails = failures_of(jobs.check_brackets, plfs_ds(rates(70.0)))
    assert any(f.startswith("lfpr") and "outside male 60.0 and female 40.0" in f for f in fails)

    def earnings(freq, person):
        base = {"frequency": freq, "year": "2024", "period": "" if freq == "annual" else "Q1", "state": "Bihar",
                "sector": "rural", "kind": "regular"}
        return [{**base, "gender": g, "value": v} for g, v in (("person", person), ("male", 20000.0), ("female", 15000.0))]

    assert failures_of(jobs.check_brackets, plfs_ds(earnings=earnings("annual", 25000.0)))
    # not shown on the site: a note only
    assert failures_of(jobs.check_brackets, plfs_ds(earnings=earnings("quarterly", 25000.0))) == []


def shares(values_by_category, frequency="annual", breakdown="broad_industry_work", status="CWS", state="Bihar") -> list[dict]:
    base = {"frequency": frequency, "breakdown": breakdown, "year": "2024", "period": "", "state": state,
            "sector": "rural", "gender": "male", "status": status}
    return [{**base, "category": c, "value": v, "value_as_printed": str(v)} for c, v in values_by_category.items()]


def test_shares_of_workers_add_up_to_100():
    ok = {"Agriculture": 40.0, "Industry": 25.0, "Services": 35.0}
    assert failures_of(jobs.check_distribution, plfs_ds(distribution=shares(ok))) == []
    short = {"Agriculture": 40.0, "Industry": 25.0, "Services": 25.0}
    assert failures_of(jobs.check_distribution, plfs_ds(distribution=shares(short))) == [
        "annual broad_industry_work: 2024, Bihar, rural, male, CWS: shares add up to 90.0%"]
    assert failures_of(jobs.check_distribution, plfs_ds(distribution=shares(short, frequency="quarterly"))) == []
    assert failures_of(jobs.check_distribution, plfs_ds(distribution=shares({"Agriculture": None, "Industry": None})))
    # by type of work: all self-employed = own-account workers + helpers
    status = {"1. own account": 30.0, "2. helper": 10.0, "3. all self-employed": 45.0, "4. regular": 20.0, "5. casual": 40.0}
    fails = failures_of(jobs.check_distribution, plfs_ds(distribution=shares(status, breakdown="broad_status_employment", status="PS+SS")))
    assert any("all self-employed 45.0 ≠ 30.0 + 10.0" in f for f in fails)


def test_shares_cut_off_to_one_decimal_may_add_up_to_a_little_less():
    def fails(values, breakdown="industry_section"):
        rows = shares({f"Industry {i:02d}": v for i, v in enumerate(values)}, breakdown=breakdown, status="PS+SS")
        return failures_of(jobs.check_distribution, plfs_ds(distribution=rows))

    assert fails([4.9] * 19 + [5.8]) == []  # 98.9% over 20 categories
    assert fails([4.9] * 20)  # 98.0%: too low even so
    assert fails([4.9] * 19 + [8.1])  # 101.2%: cutting off never adds
    assert fails([4.9] * 18 + [4.85, 5.8])  # 98.85%, but one figure has two decimals: not cut off
    assert fails([4.9] * 19 + [5.8], breakdown="enterprise_type")  # MoSPI does not cut these


def test_swapped_sexes_are_noticed():
    def rate(gender, lfpr, year="2023", left_out=""):
        return {"frequency": "quarterly", "year": year, "period": "Q2", "state": "All India", "sector": "urban", "gender": gender,
                "age": "15 years and above", "status": "", "lfpr": lfpr, "wpr": lfpr - 5, "ur": 5.0, "left_out": left_out}

    def fails(*rows):
        return failures_of(jobs.check_sexes, plfs_ds(rates=list(rows)))

    assert fails(rate("male", 73.5), rate("female", 23.2)) == []
    assert len(fails(rate("male", 23.2), rate("female", 73.5))) == 2  # participation and worker ratio
    assert len(fails(*({**rate(g, v), "frequency": "annual", "period": "", "religion": "all"}
                       for g, v in (("male", 23.2), ("female", 73.5))))) == 2
    # one rate swapped alone breaks the identity: the combination is left out, which a past quarter may not be
    assert len(fails(rate("male", 73.5), rate("female", 23.2, left_out="inconsistent: ..."))) == 1
    assert fails(rate("male", 73.5, year="2019", left_out="inconsistent: ...")) == []  # known
    assert fails(rate("male", 73.5, year="2026", left_out="inconsistent: ...")) == []  # a gap, as before


def test_swapped_shares_of_workers_by_industry_are_noticed():
    def row(sector, gender, category, value):
        return {"frequency": "quarterly", "year": "2026", "period": "Q3", "state": "All India", "sector": sector, "gender": gender,
                "status": "", "breakdown": "broad_industry_work", "category": category, "value": value}

    names = [n for n in BROAD_INDUSTRY if n != "all"]  # farming, industry, services
    right = {("rural", "male"): (49.0, 25.0), ("rural", "female"): (76.0, 10.0), ("rural", "person"): (58.0, 20.0),
             ("urban", "male"): (4.8, 32.0), ("urban", "female"): (11.0, 23.0), ("urban", "person"): (6.3, 30.0)}

    def fails(cells):
        return failures_of(jobs.check_industry, plfs_ds(distribution=[
            row(*k, c, v) for k, (a, b) in cells.items() for c, v in zip(names, (a, b, 100 - a - b))]))

    other = {"male": "female", "female": "male", "rural": "urban", "urban": "rural", "person": "person"}
    assert fails(right) == []
    assert len(fails({(s, other[g]): v for (s, g), v in right.items()})) == 2  # sexes: industry, rural and urban
    assert len(fails({(other[s], g): v for (s, g), v in right.items()})) == 3  # sectors: farming, by sex and in all
    men_as_all = {**right, ("urban", "male"): right["urban", "person"], ("urban", "person"): right["urban", "male"]}
    assert "gender person 4.8 outside male 6.3 and female 11.0" in fails(men_as_all)[0]
    # a typing error, not a share: the group does not add up
    slip = [row("urban", "male", n, v) for n, v in zip(names, (4.8, 3.2, 63.2))] + [
        row("urban", "female", n, v) for n, v in zip(names, (11.0, 23.0, 66.0))]
    assert failures_of(jobs.check_industry, plfs_ds(distribution=slip)) == []


def test_no_quarter_or_month_missing():
    def rates(periods, frequency="quarterly", **values):
        base = {"state": "All India", "sector": "urban", "age": "15 years and above", "frequency": frequency}
        printed = {"lfpr_as_printed": "50", "wpr_as_printed": "47.5", "ur_as_printed": "5", **values}
        return [{**base, "year": y, "period": p, "gender": g, **printed} for y, p in periods for g in ("person", "male", "female")]

    quarters = [("2024", "Q3"), ("2024", "Q4"), ("2025", "Q2")]  # January-March 2025 was not published
    assert failures_of(jobs.check_periods, plfs_ds(rates=rates(quarters))) == []
    assert len(failures_of(jobs.check_periods, plfs_ds(rates=rates(quarters[::2])))) == 3  # a quarter gone
    # participation still served, unemployment not; and a figure that is there but unreadable
    only = rates(quarters[:1]) + rates(quarters[1:2], ur_as_printed=None) + rates(quarters[2:], ur_as_printed="l0.8")
    assert failures_of(jobs.check_periods, plfs_ds(rates=only))[0] == "quarterly 2024 Q4, All India, urban, person: no ur"
    assert len(failures_of(jobs.check_periods, plfs_ds(rates=only))) == 3

    # the newest quarter in stages: participation first
    staged = rates(quarters[:1]) + rates(quarters[1:2], wpr_as_printed=None, ur_as_printed=None)
    assert failures_of(jobs.check_periods, plfs_ds(rates=staged)) == []
    # the same, but an earlier download had its unemployment: lost
    lost = failures_of(jobs.check_periods, {"plfs": {**plfs_ds(rates=staged)["plfs"], "had": {("quarterly", "2024", "Q4", "urban", g, "ur") for g in ("person", "male", "female")}}})
    assert len(lost) == 3 and lost[0] == "quarterly 2024 Q4, All India, urban, person: no wpr, ur"
    # it had one for persons only, which are still there: men's and women's are not lost
    part = [r if r["gender"] == "person" else {**r, "ur_as_printed": None} for r in rates(quarters[:2]) if r["period"] == "Q4"]
    assert failures_of(jobs.check_periods, {"plfs": {**plfs_ds(rates=rates(quarters[:1]) + part)["plfs"],
                                                     "had": {("quarterly", "2024", "Q4", "urban", "person", "ur")}}}) == []
    # the newest quarter gone altogether, though an earlier download had it
    had = {("quarterly", "2024", "Q4", "urban", g, n) for g in ("person", "male", "female") for n in ("lfpr", "wpr", "ur")}
    assert len(failures_of(jobs.check_periods, {"plfs": {**plfs_ds(rates=rates(quarters[:1]))["plfs"], "had": had}})) == 3

    # villages are published from 2025 only, and tested from then on: an older quarter fails, the newest is a note
    later = [("2025", "Q2"), ("2025", "Q3"), ("2025", "Q4")]
    towns = rates([("2024", "Q4"), *later])
    villages = [{**r, "sector": "rural"} for r in rates(later)]
    assert failures_of(jobs.check_periods, plfs_ds(rates=towns + villages)) == []
    assert failures_of(jobs.check_periods, plfs_ds(rates=towns + [r for r in villages if r["period"] != "Q4"])) == []
    assert len(failures_of(jobs.check_periods, plfs_ds(rates=towns + [r for r in villages if r["period"] != "Q3"]))) == 3
    assert len(failures_of(jobs.check_periods, plfs_ds(rates=rates([("2026", "02"), ("2026", "04")], "monthly")))) == 3


# ---- prices ----------------------------------------------------------------------------------------

def cpi_row(month, index, inflation=None, state="All India", sector="Combined", subgroup="General-Overall"):
    return {"month": month, "state": state, "sector": sector, "subgroup": subgroup, "index": index, "inflation": inflation}


def test_cpi_inflation_reproduced():
    ok = [cpi_row("2024-01", 100.0), cpi_row("2025-01", 105.0, 5.0)]
    assert failures_of(prices.check_cpi_inflation, {"cpi": ok}) == []
    assert failures_of(prices.check_cpi_inflation, {"cpi": [cpi_row("2024-01", 100.0), cpi_row("2025-01", 105.0, 5.2)]})


def test_cpi_combined_between_rural_and_urban():
    rows = [cpi_row("2025-01", 100.0, sector="Rural"), cpi_row("2025-01", 110.0, sector="Urban")]
    assert failures_of(prices.check_cpi_combined, {"cpi": rows + [cpi_row("2025-01", 105.0)]}) == []
    assert failures_of(prices.check_cpi_combined, {"cpi": rows + [cpi_row("2025-01", 111.0)]})


def test_cpi_no_month_missing():
    rows = [cpi_row("2025-01", 100.0), cpi_row("2025-02", 100.0), cpi_row("2025-03", 100.0),
            cpi_row("2025-01", 100.0, state="Goa"), cpi_row("2025-03", 100.0, state="Goa")]
    assert failures_of(prices.check_cpi_months, {"cpi": rows}) == []  # Goa's gap is a note
    assert any("Goa" in n for n in notes_of(prices.check_cpi_months, {"cpi": rows}))
    fails = failures_of(prices.check_cpi_months, {"cpi": [r for r in rows if r["month"] != "2025-02" or r["state"] != "All India"]})
    assert fails == ["CPI general index, All India, Combined: no index for 1 months (2025-02)"]
    # an item group: a row with no index is MoSPI's gap, no row at all is a lost one
    health = [cpi_row(m, None if m == "2025-01" else 100.0, sector="Urban", subgroup="Health") for m in ("2025-01", "2025-02", "2025-03")]
    assert failures_of(prices.check_cpi_months, {"cpi": rows + health}) == []
    assert failures_of(prices.check_cpi_months, {"cpi": rows + health[:1] + health[2:]}) == [
        "CPI, Health, All India, Urban: no row for 2025-02"]


def test_cpialrl_inflation_reproduced():
    def row(month, index, inflation):
        return {"month": month, "indicator": "General Index", "base_year": "2019", "state": "Bihar",
                "index_al": index, "index_al_as_printed": str(index), "inflation_al": inflation}

    assert failures_of(prices.check_cpialrl, {"cpialrl": [row("2024-06", 130.0, None), row("2025-06", 136.5, 5.0)]}) == []
    assert failures_of(prices.check_cpialrl, {"cpialrl": [row("2024-06", 130.0, None), row("2025-06", 136.5, 4.0)]})


# ---- household spending ----------------------------------------------------------------------------

CLASSES = ["0-5", "5-10", "10-20", "20-30", "30-40", "40-50", "50-60", "60-70", "70-80", "80-90", "90-95", "95-100"]


def hces_row(indicator, value, **kw):
    return {"year": "2023-24", "state": "Goa", "sector": "Rural", "imputation_type": "Without Imputation",
            "indicator": indicator, "value": value, "left_out": "", **kw}


def hces_classes(average):
    # every class at 1,000: the population-weighted average is 1,000
    return [hces_row(spending.MPCE, average)] + [
        hces_row(spending.MPCE + " Over 12 Fractile Classes", 1000.0, mpce_fractile_classes=c) for c in CLASSES]


def hces_shares(cereal):
    rows = [("Food Total", 50.0), ("Non-Food Total", 50.0), ("Cereal", cereal), ("Milk and Milk Products", 50.0 - 20.0),
            ("Conveyance", 50.0)]
    return [hces_row(spending.CATEGORY_SHARES, v, item_category=c) for c, v in rows]


def test_hces_classes_and_categories_add_up():
    assert failures_of(spending.check_hces, {"hces": hces_classes(1000.0) + hces_shares(20.0)}) == []
    assert failures_of(spending.check_hces, {"hces": hces_classes(1100.0)}) == [
        "HCES 2023-24, Goa, Rural, Without Imputation: spending classes average ₹1,000, published average ₹1,100"]
    assert failures_of(spending.check_hces, {"hces": hces_shares(25.0)}) == [
        "HCES 2023-24, Goa, Rural, Without Imputation %: food items add up to 55.00, food total 50.0"]
    assert failures_of(spending.check_hces, {"hces": []}) == ["no HCES data"]


def test_hces_overall():
    pop = [{"year": "2023-24", "state": s, "sector": sec, "persons_00": p, "mpce_a2": m}
           for s, p in (("Goa", 100), ("All India", 100)) for sec, m in (("Rural", 1000.0), ("Urban", 2000.0))]
    api = [hces_row(spending.MPCE, m, state=s, sector=sec) for s in ("Goa", "All India") for sec, m in (("Rural", 1000.0), ("Urban", 2000.0))]
    overall = [{"year": "2023-24", "state": "Goa", "imputation_type": "Without Imputation", "mpce_rural": 1000.0,
                "mpce_urban": 2000.0, "mpce": 1500.0}]
    ds = {"hces_population": pop, "hces": api, "hces_overall": overall}
    assert failures_of(spending.check_hces_overall, ds) == []

    bad = copy.deepcopy(ds)
    bad["hces"][0]["value"] = 1010.0  # the data service and Table A2 disagree
    bad["hces_population"][2]["persons_00"] = 300  # All India is not the states' sum
    bad["hces_overall"][0]["mpce"] = 2500.0  # overall outside rural and urban
    fails = failures_of(spending.check_hces_overall, bad)
    assert len(fails) == 3
    assert failures_of(spending.check_hces_overall, {**ds, "hces_population": []}) == ["Table A2 not read"]


# ---- RBI handbook ----------------------------------------------------------------------------------

def rbi_rec(table, state, year, value, variant=""):
    return {"table": table, "state": state, "year": year, "value": value, "variant": variant}


def test_rbi_read_needs_enough_states_from_one_edition():
    from jobs_prices_pipeline.rbi import RBI_STATE_TABLES

    recs = [{**rbi_rec(n, f"State {i}", "2023-24", 1.0, spec.variants[0]), "unit": spec.unit}
            for n, spec in RBI_STATE_TABLES.items() for i in range(30 if n != 112 else 10)]
    ds = {"rbi": recs, "rbi_problems": [], "rbi_editions": {8: "2024-25", 9: "2023-24"}}
    fails = failures_of(states.check_rbi_read, ds)
    assert any("RBI table 112 (wage_construction): 10 states read, expected at least 18" in f for f in fails)
    assert any("different editions" in f for f in fails)


def test_rbi_inflation_agrees_with_mospi_indices():
    cpi = [cpi_row(f"{y}-{m:02d}", 100.0 if (y, m) < (2023, 4) else 110.0, state="Kerala")
           for y in (2022, 2023, 2024) for m in range(1, 13)]
    ok = {"cpi": cpi, "rbi": [rbi_rec(108, "Kerala", "2023-24", 10.0)]}
    assert failures_of(states.check_rbi_inflation, ok) == []
    assert failures_of(states.check_rbi_inflation, {**ok, "rbi": [rbi_rec(108, "Kerala", "2023-24", 5.0)]}) == [
        "Kerala 2023-24: RBI 5.0%, MoSPI's indices give 10.00%"]


@pytest.fixture
def whole_years(monkeypatch):
    """The handbook as if it averaged 2025-26 over all its months."""
    monkeypatch.setattr(states, "PART_YEARS", {})


def test_rbi_inflation_of_part_of_a_year_is_compared_over_the_same_months():
    """The handbook averages 2025-26 over April-December 2025: January-March, and the base-2024 series, are not used."""
    cpi = [cpi_row(f"{y}-{m:02d}", 110.0 if (y, m) >= (2025, 4) else 105.0 if (y, m) >= (2025, 1) else 100.0,
                   state="Kerala") for y in (2024, 2025) for m in range(1, 13)]
    ds = {"cpi": cpi, "rbi": [rbi_rec(108, "Kerala", "2025-26", 10.0)]}
    report = run_check(states.check_rbi_inflation, ds)
    assert (report.checks, report.failures) == (1, 0)
    assert "2025-26 is compared over 9 months" in " ".join(report.sections[0].notes)
    assert failures_of(states.check_rbi_inflation, {**ds, "rbi": [rbi_rec(108, "Kerala", "2025-26", 8.6)]}) == [
        "Kerala 2025-26: RBI 8.6%, MoSPI's indices give 10.00%"]


@pytest.mark.usefixtures("whole_years")
def test_rbi_inflation_chains_the_base_2024_series():
    """FY 2025-26 needs January-March 2026, from the base-2024 releases: each month's index a year earlier × (1 +
    its inflation). Kerala's base-2012 index is 100 through 2024-25 and 110 from April 2025; the releases give 10%
    for January-March 2026 (against 100 a year earlier), so 2025-26 averages 110: 10% inflation."""
    cpi = [cpi_row(f"{y}-{m:02d}", 100.0 if (y, m) < (2025, 4) else 110.0, state="Kerala")
           for y in (2024, 2025) for m in range(1, 13)]
    releases = {f"2026-{m:02d}": {"states": [{"name": "Kerala", "values": six(999.0, 10.0)}]} for m in (1, 2, 3)}
    ds = {"cpi": cpi, "cpi2024": {"releases": releases}, "rbi": [rbi_rec(108, "Kerala", "2025-26", 10.0)]}
    report = run_check(states.check_rbi_inflation, ds)
    assert report.checks == 1 and report.failures == 0
    assert "1 comparisons use chained months" in " ".join(report.sections[0].notes)
    assert failures_of(states.check_rbi_inflation, {**ds, "rbi": [rbi_rec(108, "Kerala", "2025-26", 8.0)]}) == [
        "Kerala 2025-26: RBI 8.0%, MoSPI's indices give 10.00%"]


def test_rbi_inflation_counts_what_it_does_not_compare():
    """Lockdown months are allowed with their reason; a state with no index, or a year not published yet, is a
    note with its count; any other missing month fails."""
    months = [f"{y}-{m:02d}" for y in range(2019, 2024) for m in range(1, 13)]
    cpi = [cpi_row(m, 100.0, state=s) for m in months for s in ("Goa", "Bihar")
           if not (m in ("2020-04", "2020-05") or (s == "Bihar" and m == "2022-06"))]
    rbi = [rbi_rec(108, "Goa", "2020-21", 0.0), rbi_rec(108, "Goa", "2021-22", 0.0),  # lockdown
           rbi_rec(108, "Ladakh", "2021-22", 4.0),  # no index
           rbi_rec(108, "Goa", "2024-25", 4.0),  # not published yet
           rbi_rec(108, "Bihar", "2022-23", 0.0)]  # a month missing for no known reason
    report = run_check(states.check_rbi_inflation, {"cpi": cpi, "rbi": rbi})
    s = report.sections[0]
    assert s.failures == ["Bihar 2022-23: MoSPI's indices lack 2022-06"]
    assert s.allowed == [{"reason": states.LOCKDOWN, "cases": 2}]
    notes = " ".join(s.notes)
    assert "1 state-years: no MoSPI index under the handbook's state name: {'Ladakh': ['2021-22']}" in notes
    assert "Not compared yet (MoSPI's indices so far run to 2023-12): {'2024-25': 1}" in notes


def chained_ds(release_states: dict[str, list[str]], rbi_states=("Kerala",)) -> dict:
    """Base-2012 indices for 2024-2025, releases for January-March 2026 with the states given per month (10%
    inflation each), and RBI's 2025-26 inflation (10%) for rbi_states."""
    cpi = [cpi_row(f"{y}-{m:02d}", 100.0 if (y, m) < (2025, 4) else 110.0, state=s)
           for s in ("Kerala", "Goa") for y in (2024, 2025) for m in range(1, 13)]
    releases = {m: {"states": [{"name": s, "values": six(999.0, 10.0)} for s in names]}
                for m, names in release_states.items()}
    return {"cpi": cpi, "cpi2024": {"releases": releases}, "rbi": [rbi_rec(108, s, "2025-26", 10.0) for s in rbi_states]}


@pytest.mark.usefixtures("whole_years")
def test_rbi_inflation_fails_on_a_state_missing_from_one_release():
    """A state the base-2024 releases carry, but missing from one of them (dropped from its table, or spelled
    differently), fails rather than becoming a note."""
    months = ("2026-01", "2026-02", "2026-03")
    ok = chained_ds({m: ["Kerala", "Goa"] for m in months}, ("Kerala", "Goa"))
    assert failures_of(states.check_rbi_inflation, ok) == []
    dropped = chained_ds({"2026-01": ["Kerala", "Goa"], "2026-02": ["Goa"], "2026-03": ["Kerala", "Goa"]})
    assert failures_of(states.check_rbi_inflation, dropped) == ["Kerala 2025-26: MoSPI's indices lack 2026-02"]
    respelled = chained_ds({"2026-01": ["Kerala", "Goa"], "2026-02": ["Kerela", "Goa"], "2026-03": ["Kerala", "Goa"]})
    assert failures_of(states.check_rbi_inflation, respelled) == ["Kerala 2025-26: MoSPI's indices lack 2026-02"]


@pytest.mark.usefixtures("whole_years")
def test_rbi_inflation_lists_a_state_in_no_base_2024_release():
    """A state with base-2012 indices but in no base-2024 release (as Daman & Diu, merged with Dadra & Nagar Haveli in
    the new series) is not compared, and listed by name."""
    report = run_check(states.check_rbi_inflation, chained_ds({m: ["Goa"] for m in ("2026-01", "2026-02", "2026-03")}))
    s = report.sections[0]
    assert (s.checks, s.failures) == (0, [])
    assert ("1 state-years: no MoSPI index under the handbook's state name: "
            "{'Kerala': ['2025-26 (in no base-2024 release, from 2026-01 on)']}") in " ".join(s.notes)


def test_rbi_totals_within_their_parts():
    unemployment = [rbi_rec(8, "Goa", "2023-24", v, f"Rural {g}") for g, v in (("Male", 50.0), ("Female", 60.0))]
    wages = [rbi_rec(112, s, "2023-24", v) for s, v in (("Goa", 400.0), ("Bihar", 300.0))]
    ok = unemployment + wages + [rbi_rec(8, "Goa", "2023-24", 55.0, "Rural Overall"), rbi_rec(112, "All India", "2023-24", 350.0)]
    assert failures_of(states.check_rbi_totals, {"rbi": ok}) == []
    bad = unemployment + wages + [rbi_rec(8, "Goa", "2023-24", 70.0, "Rural Overall"), rbi_rec(112, "All India", "2023-24", 500.0)]
    assert len(failures_of(states.check_rbi_totals, {"rbi": bad})) == 2


# ---- consumer prices, base 2024 --------------------------------------------------------------------

def six(index, inflation):
    return [index, index, index, inflation, inflation, inflation]


def release(month="2026-01") -> dict:
    """A release that passes every check: inflation 2% everywhere, 2025 at 100 and January 2026 at 102."""
    divisions = [{"code": f"{i:02d}", "name": f"Division {i}", "values": six(102.0, 2.0)} for i in range(1, 13)]
    return {
        "divisions": divisions + [{"code": "00", "name": "All India", "values": six(102.0, 2.0)}],
        "groups": [{"code": f"{i:02d}.1", "name": f"Group {i}", "values": six(102.0, 2.0)} for i in range(43)],
        "states": [{"name": f"State {i}", "values": six(102.0, 2.0)} for i in range(36)],
        "series": [{"month": f"2025-{m:02d}", "values": [100.0, 100.0, 100.0, None, None, None], "provisional": False}
                   for m in range(1, 13)] + [{"month": "2026-01", "values": six(102.0, 2.0), "provisional": True}],
        "series_combined": [], "problems": [],
        "summary": {"current": {"general_inflation": [2.0, 2.0, 2.0]}},
        "headline": {"rural": 2.0, "urban": 2.0, "combined": 2.0},
        "pdf": None,
    }


def cpi2024_ds(rel: dict | None = None, linking=0.5) -> dict:
    rel = rel or {"2026-01": release()}
    latest = max(rel)
    old = [cpi_row(f"2025-{m:02d}", 200.0, sector=s) for m in range(1, 13) for s in ("Rural", "Urban", "Combined")]
    return {"cpi": old, "cpi2024": {"releases": rel, "latest": latest, "series": rel[latest]["series"],
                                    "linking": {s: linking for s in ("Rural", "Urban", "Combined")}}}


def test_cpi2024_checks_pass_on_a_good_release():
    for check in (prices2024.check_releases_read, prices2024.check_headline_agrees, prices2024.check_inflation,
                  prices2024.check_combined, prices2024.check_revisions, prices2024.check_linking_factor,
                  prices2024.check_pdf):
        assert failures_of(check, cpi2024_ds()) == [], check.__name__
    assert failures_of(prices2024.check_cpi2024, {"cpi2024": {"releases": {}}}) == ["no releases"]


def broken(change) -> dict:
    r = release()
    change(r)
    return {"2026-01": r}


@pytest.mark.parametrize("check, change, message", [
    (prices2024.check_releases_read, lambda r: r["groups"].pop(), "read 12 divisions, 42 groups, 36 states"),
    (prices2024.check_releases_read, lambda r: r["divisions"].pop(), "no All India row"),
    (prices2024.check_releases_read, lambda r: r["states"][0].update(name="Andhra Pradesh 4.32"), "1 names end in a figure"),
    (prices2024.check_releases_read, lambda r: r["problems"].append("2026-01: no states table found"), "no states table"),
    (prices2024.check_headline_agrees, lambda r: r["headline"].update(combined=2.1), "inflation (rural, urban, combined) differs"),
    (prices2024.check_inflation, lambda r: r["series"][-1]["values"].__setitem__(5, 2.1), "2026-01 combined: index 102.0 vs 100.0"),
    (prices2024.check_combined, lambda r: r["states"][0]["values"].__setitem__(2, 103.0), "State 0: combined 103.0 outside"),
])
def test_cpi2024_checks_fail_on_a_bad_release(check, change, message):
    fails = failures_of(check, cpi2024_ds(broken(change)))
    assert any(message in f for f in fails), fails


def test_cpi2024_a_backtick_is_allowed():
    report = run_check(prices2024.check_releases_read, cpi2024_ds(broken(lambda r: r["problems"].append("2026-01: '109.`39'"))))
    assert report.failures == 0 and report.sections[0].allowed[0]["cases"] == 1


def test_cpi2024_final_figures_must_not_change():
    earlier, later = release(), release()
    later["series"][0]["values"] = [100.5, 100.0, 100.0, None, None, None]  # January 2025, final in every release
    fails = failures_of(prices2024.check_revisions, cpi2024_ds({"2025-12": earlier, "2026-01": later}))
    assert fails and fails[0].startswith("Final figure changed: 2025-01")


def test_cpi2024_linking_factor():
    assert len(failures_of(prices2024.check_linking_factor, cpi2024_ds(linking=0.6))) == 3  # 100 / 200 = 0.5
    ds = cpi2024_ds()
    ds["cpi"] = ds["cpi"][3:]  # January 2025 missing from the old series
    assert all("cannot check" in f for f in failures_of(prices2024.check_linking_factor, ds))


def test_cpi2024_release_page_matches_its_pdf(monkeypatch):
    r = release()
    r["pdf"] = "sources/raw/cpi2024/2026-01.pdf"
    page = [f"{v:.2f}" for rows in (r["divisions"], r["groups"], r["states"]) for x in rows for v in x["values"]]
    page += [f"{v:.2f}" for x in r["series"] for v in x["values"] if v is not None]
    monkeypatch.setattr(prices2024, "pdf_numbers", lambda path: page)
    assert failures_of(prices2024.check_pdf, cpi2024_ds({"2026-01": r})) == []
    monkeypatch.setattr(prices2024, "pdf_numbers", lambda path: [x for x in page if x != "102.00"])
    fails = failures_of(prices2024.check_pdf, cpi2024_ds({"2026-01": r}))
    assert fails and "not found in its PDF: ['102.00']" in fails[0]
