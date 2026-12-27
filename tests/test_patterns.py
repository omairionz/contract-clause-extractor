# test_patterns.py
# Confirms whether test_patterns.py returns the correct output

from src.patterns import list_clause_numbers


# Finds both kinds of clause, in the order they appear
def test_normal_case():
    result = list_clause_numbers("see 52.204-21 and 252.204-7012")
    assert result == ["52.204-21", "252.204-7012"]


# The (b) is a paragraph letter, not part of the clause number
def test_paragraph_letter_is_removed():
    result = list_clause_numbers("FAR 52.212-3(b)")
    assert result == ["52.212-3"]


# 227.7103-7 is a regulation section, not a clause
def test_regulation_section():
    result = list_clause_numbers("DFARS 227.7103-7")
    assert result == []

    
# 552 is a GSA clause, which version 1 doesn't cover
def test_extraneous_clauses():
    result = list_clause_numbers("552.204-9")
    assert result == []
