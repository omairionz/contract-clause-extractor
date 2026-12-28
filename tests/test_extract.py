# test_extract.py
# Checks that clauses get the right label.

from src.extract import find_clauses, label_clause


# A number at the start of a line, with a date, is a real entry
def test_list_entry_is_included():
    assert label_clause("", "Jun 2020") == "Included"


# No date means the clause is only mentioned
def test_no_date_is_mentioned():
    assert label_clause("", None) == "Mentioned"
    assert label_clause("in accordance with DFARS clause", None) == "Mentioned"


# In a checklist, only marked clauses are included
def test_checklist_marks():
    assert label_clause("X (9)", "Oct 2018") == "Included"
    assert label_clause("__X__ (9)", "Oct 2018") == "Included"
    assert label_clause("[X] (9)", "Oct 2018") == "Included"
    assert label_clause("_________ (4)", "Jun 2020") == "Mentioned"


# "(x)" is the Roman numeral for ten, not a checked box
def test_roman_numeral_is_not_a_checkmark():
    assert label_clause("(x)", "Jun 2020") == "Mentioned"


# A numbered item with no visible checkbox needs a person to look
def test_plain_list_number_is_check():
    assert label_clause("(3)", "Nov 2021") == "Check"


# A whole page goes in, and complete labeled records come out
def test_find_clauses():
    pages = [{
        "page_content": (
            "52.202-1 52.202-1 Definitions (JUN 2020)\n"
            "X (9) 52.209-9, Updates of Information (Oct 2018)\n"
            "see FAR 52.204-7."
        ),
        "page": 8,
        "file_name": "fake.pdf",
    }]

    result = [(clause.number, clause.status) for clause in find_clauses(pages)]

    assert result == [
        ("52.202-1", "Mentioned"),  # the first copy has no date after it
        ("52.202-1", "Included"),   # the second copy does
        ("52.209-9", "Included"),
        ("52.204-7", "Mentioned"),
    ]