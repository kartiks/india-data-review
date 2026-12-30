"""Reading the tables: a layout that changed is a problem, never a silent misread."""

import json

from people_pipeline import projections, timeuse
from people_pipeline.sources import AGE_YEARS, PROJECTION_YEARS, TABLE_14_PAGES


def table_14(change=lambda page, text: text) -> dict[int, str]:
    out, column = {}, 2
    for page, names in TABLE_14_PAGES.items():
        n = 3 * len(names)
        head = ("LAKSHADWEEP PUDUCHERRY\nANDAMAN & NICOBAR\nISLANDS" if page == 136 else " ".join(names))
        lines = ["TABLE – 14", "Projected Total Population by Sex as on 1st October - 2011 - 36", head, "Year",
                 "1 " + " ".join(str(column + i) for i in range(n))]
        lines += [f"{y} " + " ".join(["1,200", "700", "500"] * len(names)) for y in PROJECTION_YEARS]
        out[page], column = change(page, "\n".join(lines)), column + n
    return out


def test_states_are_read_by_the_names_across_the_page():
    rows, problems = projections.read_states(table_14())
    assert problems == [] and len(rows) == 38 * 26
    assert rows[1] == {"printed": "JAMMU & KASHMIR (UT)", "state": "Jammu & Kashmir", "year": "2011", "persons": 1200, "male": 700, "female": 500}
    assert {r["state"] for r in rows if r["printed"] in ("DAMAN & DIU", "DADRA & NAGAR HAVELI")} == {"Dadra & Nagar Haveli & Daman & Diu"}


def test_a_table_laid_out_differently_is_a_problem():
    def problems(page, old, new):
        return projections.read_states(table_14(lambda p, t: t.replace(old, new) if p == page else t))[1]

    assert problems(126, "PUNJAB HARYANA", "HARYANA PUNJAB") == ["PDF page 126: the names across it are not in the order PUNJAB, HARYANA, NCT OF DELHI"]
    assert problems(127, "BIHAR", "ASSAM") == ["PDF page 127: the names across it are not RAJASTHAN, UTTAR PRADESH, BIHAR"]
    assert problems(128, "29 30", "29 31")[0].startswith("PDF page 128: columns 29 to 37 not found")
    assert problems(129, "2015 1,200 700", "2015 1,200") == ["PDF page 129, 2015: 8 figures for 3 states"]
    assert problems(130, "\n2020 ", "\n202O ")[0].startswith("PDF page 130: years read are")
    assert problems(131, "1st October", "1st March") == ["PDF page 131: not Table 14"]


def ages_text(rows=None) -> str:
    out = ["TABLE-18", "Projected Population By Age"]
    for block in (AGE_YEARS[:3], AGE_YEARS[3:]):
        out += [" ".join(block), "0-1 " + "9 " * 8 + "9"]  # under one: a part of 0-4, not a group of its own
        out += [f"{g} " + " ".join(["30", "20", "10"] * 3) for g in (*projections.AGE_GROUPS, "Total")]
    return "\n".join(out)


def test_ages_are_read_in_two_blocks():
    ages, problems = projections.read_age_blocks(ages_text(), "Projected Population By Age")
    assert problems == [] and list(ages) == list(AGE_YEARS)
    assert ages["2036"]["80+"] == (30, 20, 10) and "0-1" not in ages["2011"]
    assert projections.read_age_blocks(ages_text().replace("\n5-9 30 20", "\n5-9 30", 1), "Projected")[1][0] == "5-9, 2011 2016 2021: 8 figures, not 9"
    assert "years 2026 2031 2041 are not expected" in projections.read_age_blocks(ages_text().replace("2036", "2041"), "Projected")[1]
    assert projections.read_age_blocks(ages_text(), "Table 99")[1] == ["'Table 99' not found"]


def test_not_downloaded_is_a_problem():
    assert projections.read(None)["problems"]


def activity(name, value="10", **kw):
    return {"icatus_activity": name, "sector": "Combined", "gender": "Female", "value": value, **kw}


def test_time_use_rows(tmp_path):
    f = tmp_path / "x.json"
    f.write_text(json.dumps({"rows": [
        activity("(Major Division: 9) Self-care and maintenance", "700"), activity("(Division: 91) Sleep and related activities", "nan"),
        activity("(110) Employment", "l2"), activity("Sleep"), activity("(120) Farming", gender="All")]}))
    rows, problems = timeuse.read_file(f, "2024", "6+")
    assert [(r["level"], r["code"], r["minutes"], r["minutes_as_printed"]) for r in rows] == [
        ("major", "9", 700, ""), ("division", "91", None, "nan"), ("group", "110", None, "l2")]
    assert rows[0]["sector"] == "all" and rows[0]["sex"] == "female"
    assert len(problems) == 3 and "printed as 'l2'" in problems[0] and "'Sleep'" in problems[1]


def test_press_release_table(tmp_path):
    title = "Table 3: Percentage share of total time in different activities in a day per person of age 6 years and above"
    lines = "".join(f"<tr><td>{a}</td>{'<td>1.0</td>' * 2}<td>3.0</td><td>4.0</td><td>5.0</td><td>3.0</td></tr>" for a in timeuse.RELEASE_ACTIVITIES)
    f = tmp_path / "r.html"
    f.write_text(f"<p>{title}</p><table>{lines}<tr><td>Total</td></tr></table>")
    shares, problems = timeuse.read_release(f)
    assert problems == [] and shares[("all", "female")] == [5.0] * 9 and shares[("rural", "person")] == [1.0] * 9
    f.write_text(f"<p>{title}</p><table>{lines.replace('Learning', 'Studying')}</table>")
    assert timeuse.read_release(f)[1] == ["press release, Table 3: no row 'Learning'"]
    f.write_text("nothing")
    assert timeuse.read_release(f) == ({}, ["press release: Table 3 not found"])
