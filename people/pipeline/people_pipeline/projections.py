"""Reading the population projections (sources.PROJECTIONS): Tables 14, 18 and 19 of the report, a PDF with real text.

Every table is read by its printed layout, and anything unexpected is a problem, not a guess: the title, the names
across the page, the column numbers under them, and the number of figures on each line.
"""

import re
from pathlib import Path

from pipeline_common.numbers import strict_number

from .sources import AGE_YEARS, PROJECTION_YEARS, STATE_NAMES, TABLE_14_PAGES, TABLE_18_PAGES, TABLE_19_PAGE

AGE_GROUPS = [f"{a}-{a + 4}" for a in range(0, 80, 5)] + ["80+"]


def page_texts(path: Path, pages: list[int]) -> dict[int, str]:
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        return {p: pdf.pages[p - 1].extract_text() or "" for p in pages}


def figures(line: str) -> list[float]:
    return [strict_number(x) for x in line.split()]


def site_name(printed: str) -> str:
    return STATE_NAMES.get(printed) or printed.title()


def read_states(texts: dict[int, str]) -> tuple[list[dict], list[str]]:
    """Table 14: [{printed, state, year, persons, male, female}] in thousands, on 1 October."""
    rows, problems = [], []
    column = 2  # column 1 is the year
    for page, names in TABLE_14_PAGES.items():
        text = texts.get(page, "")
        head = re.sub(r"\s+", " ", text.partition("\n2011 ")[0])
        if "Projected Total Population by Sex as on 1st October" not in head:
            problems.append(f"PDF page {page}: not Table 14")
        numbers = " ".join(str(n) for n in (1, *range(column, column + 3 * len(names))))
        if numbers not in head:
            problems.append(f"PDF page {page}: columns {column} to {column + 3 * len(names) - 1} not found")
        column += 3 * len(names)
        # "ANDAMAN & NICOBAR ISLANDS" is printed over two lines, with the other names between them
        words = head.split()
        if [n for n in names if n not in head and not all(w in words for w in n.split())]:
            problems.append(f"PDF page {page}: the names across it are not {', '.join(names)}")
        elif page != 136 and " ".join(names) not in head:
            problems.append(f"PDF page {page}: the names across it are not in the order {', '.join(names)}")
        years = []
        for line in text.splitlines():
            if not (m := re.match(r"(20\d\d) (.+)$", line)):
                continue
            values = figures(m[2])
            years.append(int(m[1]))
            if len(values) != 3 * len(names) or None in values:
                problems.append(f"PDF page {page}, {m[1]}: {len(values)} figures for {len(names)} states")
                continue
            rows += [{"printed": n, "state": site_name(n), "year": m[1], "persons": values[3 * i], "male": values[3 * i + 1],
                      "female": values[3 * i + 2]} for i, n in enumerate(names)]
        if years != list(PROJECTION_YEARS):
            problems.append(f"PDF page {page}: years read are {years}")
    return rows, problems


def read_age_blocks(text: str, title: str) -> tuple[dict[str, dict[str, tuple[float, ...]]], list[str]]:
    """A table by age: {year: {age group or "Total": (persons, male, female)}}, printed as two blocks of three years."""
    out: dict[str, dict[str, tuple[float, ...]]] = {y: {} for y in AGE_YEARS}
    problems = [] if re.search(title, re.sub(r"\s+", " ", text)) else [f"'{title}' not found"]
    block: tuple[str, ...] = ()
    for line in text.splitlines():
        if found := re.search(r"(20\d\d) (20\d\d) (20\d\d)$", line):
            block = found.groups()
            if block not in (AGE_YEARS[:3], AGE_YEARS[3:]):
                problems.append(f"years {' '.join(block)} are not expected")
                block = ()
        label, _, rest = line.partition(" ")
        if label not in (*AGE_GROUPS, "Total") or not block:
            continue
        values = figures(rest)
        if len(values) != 9 or None in values:
            problems.append(f"{label}, {' '.join(block)}: {len(values)} figures, not 9")
            continue
        for i, year in enumerate(block):
            if label in out[year]:
                problems.append(f"{label}, {year}: read twice")
            out[year][label] = tuple(values[3 * i:3 * i + 3])
    for year, groups in out.items():
        if missing := [g for g in (*AGE_GROUPS, "Total") if g not in groups]:
            problems.append(f"{year}: no figures for {', '.join(missing)}")
    return out, problems


def read(path: Path | None) -> dict:
    """{states, ages, shares, problems} from the report."""
    if path is None:
        return {"states": [], "ages": {}, "shares": {}, "problems": ["the population projections are not downloaded"]}
    texts = page_texts(path, [*TABLE_14_PAGES, *TABLE_18_PAGES, TABLE_19_PAGE])
    states, a = read_states(texts)
    ages, b = read_age_blocks("\n".join(texts[p] for p in TABLE_18_PAGES), r"TABLE-18 Projected Population By Age and Sex as on 01st March")
    shares, c = read_age_blocks(texts[TABLE_19_PAGE], r"TABLE-19 Percentage Distribution of Projected Population By Age and Sex")
    return {"states": states, "ages": ages, "shares": shares,
            "problems": [f"Table 14, {p}" for p in a] + [f"Table 18: {p}" for p in b] + [f"Table 19: {p}" for p in c]}
