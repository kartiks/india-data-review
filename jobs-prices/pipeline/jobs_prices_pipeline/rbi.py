"""RBI Handbook of Statistics on Indian States: the state tables this area uses.

The handbook's page lists every table of the latest edition with its files: an Excel file and a PDF up to the 2024-25
edition, a PDF only in 2025-26. The pipeline finds the tables in RBI_STATE_TABLES by their number, checks each title,
and keeps the Excel file where there is one and the PDF otherwise. When RBI publishes a new edition (usually in
December), the weekly refresh (`--refresh-api`) picks it up; changed files are kept in sources/snapshots/.

Each sheet (a page, in a PDF) has a title, an optional sub-title ("(Rural Male)"), a unit ("(₹ Lakh)", "(Per
Thousands)"), a header row starting "State/Union Territory" with the years (on that row or the next), one row per
state and often an "ALL INDIA" row, then footnotes. "-" means not available, "." not applicable; a "*" marks a
footnote. Each table's unit and sub-titles are listed in RBI_STATE_TABLES, and a sheet with any other, or with a
column that is not a year, is reported as a problem (a failure in the checks).
"""

import re
from typing import NamedTuple

from pipeline_common.numbers import number
from pipeline_common.text import is_fy

from .common import ROOT

HANDBOOK_PAGE = "https://www.rbi.org.in/Scripts/AnnualPublications.aspx?head=Handbook%20of%20Statistics%20on%20Indian%20States"

class Table(NamedTuple):
    id: str  # our id for the table
    words: str  # words the title must contain
    unit: str  # the unit the sheet must give (spelled as UNIT_SPELLINGS maps it)
    variants: tuple[str, ...] = ("",)  # the sub-titles its sheets may have ("" for none)
    calendar_years: bool = False  # may have calendar years ('2025') as well as fiscal ones


UNEMPLOYMENT = "UNEMPLOYMENT RATE"
# The unemployment tables have the PLFS by July-June year to 2023-24 and by calendar year from 2025 (their note 4).
RBI_STATE_TABLES = {
    8: Table("unemployment_rural", UNEMPLOYMENT, "Per Thousands", ("Rural Male", "Rural Female", "Rural Overall"), True),
    9: Table("unemployment_urban", UNEMPLOYMENT, "Per Thousands", ("Urban Male", "Urban Female", "Urban Overall"), True),
    19: Table("nsdp_per_capita_current", "PER CAPITA NET STATE DOMESTIC PRODUCT", "₹"),
    20: Table("nsdp_per_capita_constant", "PER CAPITA NET STATE DOMESTIC PRODUCT", "₹"),
    21: Table("gsdp_current", "GROSS STATE DOMESTIC PRODUCT", "₹ Lakh"),
    22: Table("gsdp_constant", "GROSS STATE DOMESTIC PRODUCT", "₹ Lakh"),
    108: Table("cpi_inflation", "AVERAGE INFLATION (CPI) - GENERAL", "Per cent"),
    112: Table("wage_construction", "CONSTRUCTION WORKERS", "₹"),
    113: Table("wage_agriculture", "GENERAL AGRICULTURAL LABOURERS", "₹"),
    114: Table("wage_horticulture", "HORTICULTURE WORKERS", "₹"),
    115: Table("wage_non_agriculture", "NON-AGRICULTURAL LABOURERS", "₹"),
}
# Other spellings RBI has used for the same units
UNIT_SPELLINGS = {"Rs.": "₹", "Rs. Lakh": "₹ Lakh", "Per Cent": "Per cent", "Per Thousand": "Per Thousands"}
YEAR = re.compile(r"^\d{4}(-\d{2})?$")


# A table's title on the handbook page: a link to the table's own page (to the 2024-25 edition), or plain text in a
# table cell (2025-26).
TITLE = (r"(?:<a class='link2' href=PublicationsView\.aspx\?id=\d+>(?P<link>(?:(?!</a>).)*)</a>"
         r"|<td[^>]*>\s*(?P<text>Table ?\d+(?:(?!</td>).)*)</td>)")
FILE = re.compile(r"href='(https://rbidocs\.rbi\.org\.in/[^']+\.(XLSX|PDF))'", re.I)


def table_links(page_html: str) -> tuple[str, dict[int, tuple[str, str]]]:
    """(edition, {table number: (title, address of its file)}) from the handbook page."""
    import html as h

    m = re.search(r"Handbook of Statistics on Indian States,?\s*(\d{4}-\d{2})", page_html)
    edition = m.group(1) if m else ""
    out = {}
    # A table's files are the links after its title, before the next table's title, and only on RBI's document host
    # (rbidocs.rbi.org.in): a link elsewhere leaves the table out rather than pairing it with another. The Excel file
    # is taken where there is one: its cells need no reading of a page's layout.
    titles = list(re.finditer(TITLE, page_html, flags=re.S))
    for m, following in zip(titles, [*titles[1:], None]):
        title = re.sub(r"\s+", " ", h.unescape(m["link"] or m["text"] or "")).strip()
        n = re.match(r"Table ?(\d+)", title)
        files = FILE.findall(page_html, m.end(), following.start() if following else len(page_html))
        if n and files:
            url, _ = min(files, key=lambda f: f[1].upper() != "XLSX")  # the first Excel file, else the first PDF
            out[int(n.group(1))] = (title, url)
    return edition, out


def cell(v) -> tuple[float | None, str, str]:
    """(number, as printed, flag): flag is '' , 'not available', 'not applicable' or 'footnote'."""
    if v is None:
        return None, "", "not available"
    if isinstance(v, (int, float)):
        return float(v), str(v), ""
    s = str(v).strip()
    if s in ("-", "–", "NA", "N.A."):
        return None, s, "not available"
    if s == ".":
        return None, s, "not applicable"
    x = number(s, strip="*")
    if x is None:
        return None, s, "unreadable"
    return x, s, "footnote" if "*" in s else ""


def xlsx_sheets(path) -> list[tuple[str, list[list]]]:
    """(sheet name, its rows) for an Excel file. The first column is blank."""
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:  # a read-only workbook keeps its file open until closed
        return [(ws.title, [list(r) for r in ws.iter_rows(values_only=True)]) for ws in wb.worksheets]
    finally:
        wb.close()


def pdf_sheets(path) -> list[tuple[str, list[list]]]:
    """(page name, its rows) for a PDF, laid out like the Excel file's sheets. Each page has one ruled table, whose
    cells are read by its lines, not by the spaces between words: neighbouring years are printed without a space
    ('1993-941999-00') and long names on two lines. In a row with figures a cell without text is "", which is not a
    figure (a problem), rather than None ("not available"): the tables print a dash for that."""
    import pdfplumber

    out = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            rows = [r for table in page.extract_tables() for r in table]
            out.append((f"page {page.page_number}",
                        [[None, *([x or "" for x in r] if any(r[1:]) else r)] for r in rows]))
    return out


def read_table(path, table_no: int, spec: Table) -> tuple[list[dict], list[str]]:
    """Every value of one table, one record each, and any problems. Each sheet's title must have the table's number,
    and its notes under the title (in brackets) must be the table's unit and one of its variants: anything else is a
    problem, since the site looks figures up by variant and shows them in that unit."""
    sheets = pdf_sheets(path) if str(path).lower().endswith(".pdf") else xlsx_sheets(path)
    out, problems = [], []
    for sheet, rows in sheets:
        b = [str(r[1]).strip() if len(r) > 1 and r[1] is not None else "" for r in rows]
        head = next((i for i, x in enumerate(b) if x.startswith("State/Union Territory")), None)
        title = next((x for x in b[:head] if x), "")  # the Excel files start with a blank row
        title = re.sub(r"\s*\((Contd|Concld)\.?\)\s*$", "", re.sub(r"\s+", " ", title), flags=re.I)
        if head is None:
            problems.append(f"Table {table_no} sheet {sheet}: no 'State/Union Territory' header")
            continue
        if not re.match(rf"TABLE {table_no}\b", title, flags=re.I):
            problems.append(f"Table {table_no} sheet {sheet}: its title is {title!r}")
        notes = [x.strip("()") for x in b[1:head] if x.startswith("(")]
        units = [UNIT_SPELLINGS.get(x, x) for x in notes if UNIT_SPELLINGS.get(x, x) == spec.unit]
        variant = " ".join(x for x in notes if UNIT_SPELLINGS.get(x, x) != spec.unit)
        unit = units[0] if units else ""
        if not units:
            problems.append(f"Table {table_no} sheet {sheet}: unit ({spec.unit}) not found; notes under the title: {notes}")
        if variant not in spec.variants:
            problems.append(f"Table {table_no} sheet {sheet}: sub-title {variant!r} is not one of {list(spec.variants)}")
        def header(row: list) -> dict[int, str]:
            return {j: str(c).strip() for j, c in enumerate(row) if j > 1 and c is not None and str(c).strip()}

        cols, start = header(rows[head]), head + 1
        if not any(YEAR.match(c) for c in cols.values()):
            cols, start = header(rows[head + 1] if head + 1 < len(rows) else []), head + 2
        if not any(YEAR.match(c) for c in cols.values()):
            cols = {}
        # YEAR only looks like a year: a typo such as '2023-25' would break the year-before lookups later, and a
        # calendar year in a table by fiscal year is a change to look at. No column is left out silently.
        for j, year in list(cols.items()):
            if not (is_fy(year, short=True) or (spec.calendar_years and re.fullmatch(r"\d{4}", year))):
                problems.append(f"Table {table_no} sheet {sheet}: year {year!r} in the header is not a fiscal year; "
                                "its column is left out")
                del cols[j]
        if not cols:
            problems.append(f"Table {table_no} sheet {sheet}: no years in the header")
            continue
        for r, name in zip(rows[start:], b[start:]):
            if not name or not any(r[j] is not None for j in cols if j < len(r)):
                continue  # footnotes and blank rows
            state = re.sub(r"\s+", " ", name.replace("*", "")).strip()
            for j, year in cols.items():
                v, printed, flag = cell(r[j] if j < len(r) else None)
                if flag == "unreadable":
                    problems.append(f"Table {table_no} {variant} {state} {year}: value {printed!r} is not a number")
                out.append({"table": table_no, "table_id": spec.id, "title": title, "variant": variant, "unit": unit,
                            "state": "All India" if state.upper() == "ALL INDIA" else state, "year": year, "value": v,
                            "value_as_printed": printed, "flag": flag, "sheet": sheet})
    return out, problems


def read_all(manifest: dict) -> tuple[list[dict], list[str], dict]:
    """Every value of the chosen handbook tables, the reader's problems, and {table number: edition}."""
    out, problems, editions = [], [], {}
    for n, spec in RBI_STATE_TABLES.items():
        e = manifest.get(f"rbi/table{n:03d}")
        if not e or e.get("empty"):
            problems.append(f"RBI table {n} not downloaded")
            continue
        recs, probs = read_table(ROOT / e["file"], n, spec)
        for r in recs:
            r["source"] = f"rbi/table{n:03d}"
        out += recs
        problems += probs
        editions[n] = e.get("edition", "")
    return out, problems, editions
