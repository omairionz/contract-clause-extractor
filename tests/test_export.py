# test_export.py
# Checks that merged clauses are saved correctly.

import csv

from src.export import build_rows, export_clauses
from src.models import MergedClause


# Helper: builds a quick merged clause so each test only shows what matters
def make_merged(number, status="Applies", title="A Title"):
    return MergedClause(
        number=number,
        title=title,
        date="Jun 2020",
        alternate_or_deviation=None,
        status=status,
        listed_in=["fake.pdf p. 8", "fake.pdf p. 11"],
        mentioned_in=[],
    )


# Double-Check comes first, then clause numbers in counting order, with FAR before DFARS
def test_rows_are_sorted():
    rows = build_rows([
        make_merged("52.202-1", status="Only Referenced"),
        make_merged("252.204-7012"),
        make_merged("52.204-21"),
        make_merged("52.204-9"),
        make_merged("52.233-3", status="Double-Check"),
    ])
    assert [row["Clause"] for row in rows] == [
        "52.233-3", "52.204-9", "52.204-21", "252.204-7012", "52.202-1",
    ]


# A missing title says so, instead of leaving a blank
def test_missing_title_says_not_found():
    rows = build_rows([make_merged("52.209-6", title=None)])
    assert rows[0]["Title"] == "Not found"


# The saved CSV holds the same rows when it's read back.
# tmp_path is a temporary folder that pytest creates for this test.
def test_csv_can_be_read_back(tmp_path):
    clauses = [make_merged("52.204-21", title="Safeguards, Basic")]
    export_clauses(clauses, str(tmp_path))

    with open(tmp_path / "clauses.csv", encoding="utf-8-sig", newline="") as file:
        saved_rows = list(csv.DictReader(file))

    assert saved_rows == build_rows(clauses)


# The Markdown file always carries the disclaimer
def test_markdown_has_disclaimer(tmp_path):
    export_clauses([make_merged("52.204-21")], str(tmp_path))
    text = (tmp_path / "clauses.md").read_text(encoding="utf-8")
    assert "not legal advice" in text


# Each clause names the rulebook it comes from
def test_source_names():
    rows = build_rows([
        make_merged("52.204-21"),
        make_merged("252.204-7012"),
        make_merged("352.211-3"),
        make_merged("452.204-70"),
    ])
    sources = {row["Clause"]: row["Source"] for row in rows}
    assert sources == {
        "52.204-21": "FAR",
        "252.204-7012": "DFARS",
        "352.211-3": "HHSAR",
        "452.204-70": "Agency supplement",
    }

# Actions are numbered, one per line in Excel. A line break would break a Markdown table,
# so it becomes <br> there.
def test_actions_are_numbered(tmp_path):
    clause = make_merged("52.204-7").model_copy(update={"actions": ["Register in SAM.", "Stay registered."]})
    assert build_rows([clause])[0]["Actions"] == "1. Register in SAM.\n2. Stay registered."

    export_clauses([clause], str(tmp_path / "test"))
    markdown = (tmp_path / "test" / "clauses.md").read_text(encoding="utf-8")
    assert "1. Register in SAM.<br>2. Stay registered." in markdown