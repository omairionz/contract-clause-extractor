# test_excel.py
# Checks that the Excel file has the right sheets, rows, and formatting.

from openpyxl import load_workbook

from src.export import build_rows, save_excel
from src.models import MergedClause


# Helper: builds a quick clause so each test only shows what matters
def make_clause(number, gate=None, actions=()):
    return MergedClause(
        number=number,
        title="A Title",
        date="Nov 2021",
        alternate_or_deviation=None,
        status="Applies",
        listed_in=["fake.pdf p. 8"],
        mentioned_in=[],
        gate=gate,
        actions=list(actions),
    )


# Helper: saves the clauses and opens the file again
def save_and_open(clauses, folder):
    path = str(folder / "clauses.xlsx")
    save_excel(build_rows(clauses), path, "Not legal advice.")
    return load_workbook(path)


# Gate clauses get their own sheet, and every clause is on the second one
def test_sheets(tmp_path):
    workbook = save_and_open([make_clause("52.204-7", gate="2 - Not eligible"), make_clause("52.202-1")], tmp_path)
    assert workbook.sheetnames == ["Gate Clauses", "All Clauses", "Guide"]
    assert workbook["Gate Clauses"].max_row == 2  # the column names plus one clause
    assert workbook["All Clauses"].max_row == 3


# A solicitation with no gate clauses still gets a file
def test_no_gate_clauses(tmp_path):
    assert save_and_open([make_clause("52.202-1")], tmp_path).sheetnames == ["All Clauses", "Guide"]


# Empty Summary and Actions columns are left off the first sheet
def test_empty_columns_are_left_out(tmp_path):
    without = save_and_open([make_clause("52.204-7", gate="2 - Not eligible")], tmp_path)
    assert "Actions" not in [cell.value for cell in without["Gate Clauses"][1]]

    clause = make_clause("52.204-7", gate="2 - Not eligible", actions=["Register in SAM."])
    explained = save_and_open([clause], tmp_path)
    assert "Actions" in [cell.value for cell in explained["Gate Clauses"][1]]


# Long text wraps, and gate 1 is red
def test_formatting(tmp_path):
    sheet = save_and_open([make_clause("52.212-1", gate="1 - Bid rejected")], tmp_path)["Gate Clauses"]
    assert sheet["A2"].alignment.wrap_text
    assert sheet["A2"].fill.fgColor.rgb.endswith("F8CBAD")