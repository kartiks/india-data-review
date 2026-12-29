"""rbi.read_table on sheet layouts test_rbi.py leaves out (several sheets, years under the header, sheets it cannot
read), and rbi.read_all."""

import openpyxl

from jobs_prices_pipeline import rbi

SPEC = rbi.RBI_STATE_TABLES[8]


def sheet(wb, title, rows):
    ws = wb.create_sheet(title)
    for r in rows:
        ws.append(r)


def save(path, sheets: dict[str, list[list]]):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for title, rows in sheets.items():
        sheet(wb, title, rows)
    wb.save(path)
    return path


def head(variant="Rural Male", unit="Per Thousands", title="TABLE 8: STATE-WISE UNEMPLOYMENT RATE"):
    return [[None, title], [None, f"({variant})"], [None, f"({unit})"]]


def test_reads_every_sheet_with_years_on_the_row_under_the_header(tmp_path):
    path = save(tmp_path / "t.xlsx", {
        "T8": head() + [[None, "State/Union Territory", "Year"], [None, None, "2022-23", "2023-24"],
                        [1, "Bihar", 30, 31], [None, None], [None, "Source: PLFS"]],
        "T8 (2)": head(variant="Rural Female", title="TABLE 8: STATE-WISE UNEMPLOYMENT RATE (Contd.)")
                  + [[None, "State/Union Territory", None, "2023-24"], [1, "Bihar*", None, 12], [2, "All India", None, "."]],
    })
    recs, problems = rbi.read_table(path, 8, SPEC)
    assert problems == []
    assert [(r["sheet"], r["variant"], r["state"], r["year"], r["value"], r["flag"]) for r in recs] == [
        ("T8", "Rural Male", "Bihar", "2022-23", 30.0, ""), ("T8", "Rural Male", "Bihar", "2023-24", 31.0, ""),
        ("T8 (2)", "Rural Female", "Bihar", "2023-24", 12.0, ""),  # footnote mark on the name dropped
        ("T8 (2)", "Rural Female", "All India", "2023-24", None, "not applicable")]
    assert {r["title"] for r in recs} == {"TABLE 8: STATE-WISE UNEMPLOYMENT RATE"}  # '(Contd.)' dropped
    assert {(r["table"], r["table_id"], r["unit"]) for r in recs} == {(8, "unemployment_rural", "Per Thousands")}


def test_a_sheet_without_a_header_or_years_is_a_problem_and_the_others_are_read(tmp_path):
    path = save(tmp_path / "t.xlsx", {
        "Chart": [[None, "A chart"]],
        "NoYears": head() + [[None, "State/Union Territory", "Rural"], [None, None, "Male"], [1, "Bihar", 1]],
        "T8": head() + [[None, "State/Union Territory", "2023-24"], [1, "Bihar", 31]],
    })
    recs, problems = rbi.read_table(path, 8, SPEC)
    assert problems == ["Table 8 sheet Chart: no 'State/Union Territory' header",
                        "Table 8 sheet NoYears: no years in the header"]
    assert [(r["sheet"], r["value"]) for r in recs] == [("T8", 31.0)]


def unreadable(tmp_path):
    path = save(tmp_path / "t.xlsx", {"T8": head() + [[None, "State/Union Territory", "2023-24"], [1, "Bihar", "3l.5"]]})
    return rbi.read_table(path, 8, SPEC)


def test_an_unreadable_value_is_a_problem_and_kept_as_printed(tmp_path):
    recs, problems = unreadable(tmp_path)
    assert [(r["value"], r["value_as_printed"], r["flag"]) for r in recs] == [(None, "3l.5", "unreadable")]
    assert len(problems) == 1 and "Bihar 2023-24" in problems[0] and "'3l.5'" in problems[0]


def test_an_unreadable_value_is_reported_as_not_a_number(tmp_path):
    _, problems = unreadable(tmp_path)
    assert problems[0].endswith("value '3l.5' is not a number")


def test_read_all_reads_each_downloaded_table_and_names_the_missing_ones(tmp_path, monkeypatch):
    monkeypatch.setattr(rbi, "ROOT", tmp_path)
    monkeypatch.setattr(rbi, "RBI_STATE_TABLES", {8: SPEC, 9: rbi.RBI_STATE_TABLES[9], 21: rbi.RBI_STATE_TABLES[21]})
    save(tmp_path / "t8.xlsx", {"T8": head() + [[None, "State/Union Territory", "2023-24"], [1, "Bihar", 31]]})
    manifest = {"rbi/table008": {"file": "t8.xlsx", "edition": "2024-25"},
                "rbi/table021": {"url": "u", "empty": True}}
    recs, problems, editions = rbi.read_all(manifest)
    assert [(r["table"], r["state"], r["source"]) for r in recs] == [(8, "Bihar", "rbi/table008")]
    assert problems == ["RBI table 9 not downloaded", "RBI table 21 not downloaded"]
    assert editions == {8: "2024-25"}


class Page:
    """A PDF page as pdfplumber gives it: the cells of its ruled table."""

    def __init__(self, number, rows):
        self.page_number, self.rows = number, rows

    def extract_tables(self):
        return [self.rows]


class Pdf:
    def __init__(self, *pages):
        self.pages = [Page(i + 1, rows) for i, rows in enumerate(pages)]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass


def pdf(monkeypatch, *pages):
    import pdfplumber

    monkeypatch.setattr(pdfplumber, "open", lambda path: Pdf(*pages))
    return rbi.read_table("table.pdf", 8, SPEC)


def test_reads_a_pdf_page_like_a_sheet(monkeypatch):
    recs, problems = pdf(monkeypatch, [
        ["TABLE 8: STATE-WISE\nUNEMPLOYMENT RATE (Contd.)", None, None, None], ["(Rural Male)", None, None, None],
        ["(Per Thousands)", None, None, None],
        ["State/Union Territory", "1999-00", "2023-24", "2025"],  # the PLFS by calendar year from 2025
        ["Andaman and Nicobar\nIslands", "1,023", "-", "."], ["ALL INDIA", "24", "25", "24"]])
    assert problems == []
    assert [(r["state"], r["year"], r["value"], r["flag"]) for r in recs] == [
        ("Andaman and Nicobar Islands", "1999-00", 1023.0, ""),
        ("Andaman and Nicobar Islands", "2023-24", None, "not available"),
        ("Andaman and Nicobar Islands", "2025", None, "not applicable"),
        ("All India", "1999-00", 24.0, ""), ("All India", "2023-24", 25.0, ""), ("All India", "2025", 24.0, "")]
    assert {(r["title"], r["sheet"], r["variant"]) for r in recs} == {
        ("TABLE 8: STATE-WISE UNEMPLOYMENT RATE", "page 1", "Rural Male")}


def test_a_pdf_cell_without_text_is_a_problem(monkeypatch):
    # not "not available": the tables print a dash for that
    _, problems = pdf(monkeypatch, [["TABLE 8: X", None, None], ["(Rural Male)", None, None], ["(Per Thousands)", None, None],
                                    ["State/Union Territory", "2022-23", "2023-24"], ["Bihar", "31", None]])
    assert problems == ["Table 8 Rural Male Bihar 2023-24: value '' is not a number"]


def test_a_pdf_page_without_a_table_is_a_problem(monkeypatch):
    assert pdf(monkeypatch, [])[1] == ["Table 8 sheet page 1: no 'State/Union Territory' header"]


def test_another_tables_file_is_a_problem(tmp_path):
    path = save(tmp_path / "t.xlsx", {"T9": head(title="TABLE 9: STATE-WISE UNEMPLOYMENT RATE")
                                      + [[None, "State/Union Territory", "2023-24"], [1, "Bihar", 31]]})
    assert rbi.read_table(path, 8, SPEC)[1] == [
        "Table 8 sheet T9: its title is 'TABLE 9: STATE-WISE UNEMPLOYMENT RATE'"]


def test_a_calendar_year_or_another_heading_in_a_table_by_fiscal_year_is_a_problem(tmp_path):
    notes = [[None, "TABLE 21: GROSS STATE DOMESTIC PRODUCT"], [None, "(₹ Lakh)"]]
    path = save(tmp_path / "t.xlsx", {"T21": notes + [[None, "State/Union Territory", "2023-24", "2025", "Growth"],
                                                      [None, "Bihar", 1, 2, 3]]})
    recs, problems = rbi.read_table(path, 21, rbi.RBI_STATE_TABLES[21])
    assert [r["year"] for r in recs] == ["2023-24"]
    assert problems == [f"Table 21 sheet T21: year {y!r} in the header is not a fiscal year; its column is left out"
                        for y in ("2025", "Growth")]
