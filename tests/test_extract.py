# test_extract.py
# Checks that clauses get the right label.

from src.extract import find_clauses, label_clause, merge_clauses
from src.models import ClauseReference


# A number at the start of a line, with a date, is a real entry
def test_list_entry_applies():
    assert label_clause("", "Jun 2020") == "Applies"


# No date means the clause is only mentioned
def test_no_date_is_mentioned():
    assert label_clause("", None) == "Only Referenced"
    assert label_clause("in accordance with DFARS clause", None) == "Only Referenced"


# In a checklist, only marked clauses apply
def test_checklist_marks():
    assert label_clause("X (9)", "Oct 2018") == "Applies"
    assert label_clause("__X__ (9)", "Oct 2018") == "Applies"
    assert label_clause("[X] (9)", "Oct 2018") == "Applies"
    assert label_clause("_________ (4)", "Jun 2020") == "Only Referenced"


# "(x)" is the Roman numeral for ten, not a checked box
def test_roman_numeral_is_not_a_checkmark():
    assert label_clause("(x)", "Jun 2020") == "Only Referenced"


# A numbered item with no visible checkbox needs a person to look
def test_plain_list_number_is_check():
    assert label_clause("(3)", "Nov 2021") == "Double-Check"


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
        ("52.202-1", "Only Referenced"),  # the first copy has no date after it
        ("52.202-1", "Applies"),   # the second copy does
        ("52.209-9", "Applies"),
        ("52.204-7", "Only Referenced"),
    ]


# Helper: builds a quick record so each test only shows what matters
def make_clause(page, status, number="52.204-25", date="Nov 2021", alternate=None):
    return ClauseReference(
        number=number,
        file_name="fake.pdf",
        page=page,
        date=date,
        alternate_or_deviation=alternate,
        status=status,
    )


# The same clause listed twice and mentioned once becomes one row
def test_repeats_become_one_row():
    result = merge_clauses([
        make_clause(8, "Applies"),
        make_clause(11, "Applies"),
        make_clause(17, "Only Referenced", date=None),
    ])

    assert len(result) == 1
    assert result[0].status == "Applies"
    assert result[0].listed_in == ["fake.pdf p. 8", "fake.pdf p. 11"]
    assert result[0].mentioned_in == ["fake.pdf p. 17"]


# A clear Applies settles a Double-Check for the same version
def test_applies_beats_check():
    result = merge_clauses([make_clause(11, "Double-Check"), make_clause(8, "Applies")])
    assert [clause.status for clause in result] == ["Applies"]


# The basic clause and its alternate are different versions, so both stay
def test_versions_stay_separate():
    result = merge_clauses([
        make_clause(27, "Applies"),
        make_clause(27, "Applies", alternate="Alternate I"),
    ])
    assert [clause.alternate_or_deviation for clause in result] == [None, "Alternate I"]


# A clause that is never listed stays Only Referenced
def test_mentioned_only():
    result = merge_clauses([make_clause(12, "Only Referenced"), make_clause(17, "Only Referenced")])
    assert len(result) == 1
    assert result[0].status == "Only Referenced"
    assert result[0].listed_in == []


# Box 27a names clauses without a date, so a person needs to look
def test_form_box_is_double_check():
    prefix = "X27a. SOLICITATION INCORPORATES BY REFERENCE (FEDERAL ACQUISITION REGULATION) FAR"
    assert label_clause(prefix, None) == "Double-Check"

    # Box 27b is filled in at award, so it doesn't count
    prefix = "27b. CONTRACT/PURCHASE ORDER INCORPORATES BY REFERENCE FAR"
    assert label_clause(prefix, None) == "Only Referenced"


# If the clause is also listed with a date, the form doesn't create a second row
def test_dated_record_beats_form_box():
    result = merge_clauses([
        make_clause(1, "Double-Check", number="52.212-1", date=None),
        make_clause(21, "Applies", number="52.212-1", date="Nov 2021"),
    ])

    assert len(result) == 1
    assert result[0].status == "Applies"
    assert result[0].mentioned_in == ["fake.pdf p. 1"]


# If the form is the only place it's listed, it keeps its own row
def test_form_box_alone_is_kept():
    result = merge_clauses([make_clause(1, "Double-Check", number="52.212-1", date=None)])
    assert result[0].status == "Double-Check"