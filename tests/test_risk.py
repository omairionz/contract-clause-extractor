# test_risk.py
# Checks that high-impact clauses get the right gate.

import pytest

from src.export import build_rows
from src.models import MergedClause
from src.risk import add_gates, load_high_impact


# Helper: builds a quick clause so each test only shows what matters
def make_clause(number, status="Applies"):
    return MergedClause(
        number=number,
        title="A Title",
        date="Nov 2021",
        alternate_or_deviation=None,
        status=status,
        listed_in=["fake.pdf p. 8"],
        mentioned_in=[],
    )


# The real list loads without typos, missing fields, or repeated numbers
def test_real_list_loads():
    assert load_high_impact()["52.212-1"].gate == "1 - Bid rejected"


# An old number and its new number get the same gate and the same check
def test_old_number_matches_new_number():
    lookup = load_high_impact()
    assert lookup["52.204-21"] == lookup["52.240-93"]


def test_gate_is_added():
    clause = add_gates([make_clause("52.204-7")], load_high_impact())[0]
    assert clause.gate == "2 - Not eligible"
    assert "SAM" in clause.check


# 52.202-1 (Definitions) isn't on the list
def test_other_clauses_get_no_gate():
    assert add_gates([make_clause("52.202-1")], load_high_impact())[0].gate is None


# An unchecked HUBZone box shouldn't scare anyone
def test_only_referenced_gets_no_gate():
    clause = make_clause("52.219-3", status="Only Referenced")
    assert add_gates([clause], load_high_impact())[0].gate is None


# Gate 1 is at the top, and clauses without a gate come last
def test_gates_are_sorted_first():
    clauses = [make_clause("52.202-1"), make_clause("52.212-2"), make_clause("52.204-7"), make_clause("52.212-1")]
    rows = build_rows(add_gates(clauses, load_high_impact()))
    assert [row["Clause"] for row in rows] == ["52.212-1", "52.204-7", "52.212-2", "52.202-1"]


# The same number twice is a mistake, so the tool stops and names it
def test_repeated_number_stops(tmp_path):
    file = tmp_path / "list.yaml"
    file.write_text(
        '"1 - Bid rejected":\n'
        '  - {number: "52.212-1", check: "a"}\n'
        '  - {number: "52.212-1", check: "b"}\n'
    )
    with pytest.raises(ValueError, match="more than once"):
        load_high_impact(str(file))