# test_patterns.py
# Confirms whether patterns.py returns the correct output


from src.patterns import (
    build_clause_table,
    list_clause_alternates_or_deviations,
    list_clause_dates,
    list_clause_numbers,
    list_clause_titles,
    list_clause_prefixes
)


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

    
# 552 is a GSA clause, and agency clauses are now covered
def test_agency_clauses():
    result = list_clause_numbers("552.204-9")
    assert result == ["552.204-9"]

# Both date styles come out written the same way
def test_dates_are_written_the_same_way():
    assert list_clause_dates("52.202-1 Definitions (JUN 2020)") == ["Jun 2020"]
    assert list_clause_dates("52.203-3 Gratuities. Apr 1984") == ["Apr 1984"]


# A clause with no date must not take the next clause's date
def test_date_is_not_borrowed_from_next_clause():
    result = list_clause_dates("see 52.204-7. 52.203-3 Gratuities. Apr 1984")
    assert result == [None, "Apr 1984"]


# Finds an alternate, a numbered deviation, a plain deviation, and nothing
def test_alternates_and_deviations():
    text = (
        "52.203-6 Restrictions. (Alternate I) Jun 2020 Alternate I Nov 2021\n"
        "252.244-7998 Purchasing. (DEVIATION 2026-O0015) Feb 2026\n"
        "52.204-91 Contractor Identification. (Deviation) Feb 2026\n"
        "52.203-3 Gratuities. Apr 1984"
    )
    result = list_clause_alternates_or_deviations(text)
    assert result == ["Alternate I", "Deviation 2026-O0015", "Deviation", None]


# A title can wrap onto the next line, and labels are not part of it
def test_titles():
    text = (
        "52.204-25 Prohibition on Contracting for Certain\nServices or Equipment (Nov 2021)\n"
        "52.204-91 Contractor Identification. (Deviation) Feb 2026"
    )
    result = list_clause_titles(text)
    assert result == [
        "Prohibition on Contracting for Certain Services or Equipment",
        "Contractor Identification",
    ]


# The combined table has one row per clause, with all four facts
def test_build_clause_table():
    result = build_clause_table("52.204-91 Contractor Identification. (Deviation) Feb 2026")
    assert result == [{
        "number": "52.204-91",
        "title": "Contractor Identification",
        "date": "Feb 2026",
        "alternate_or_deviation": "Deviation",
    }]

# The checkbox landed on the line below its clause number
def test_box_on_next_line():
    text = "52.207-6 SOLICITATION OF OFFERS AUG 2024\n☐\nSMALL BUSINESS TEAMING"
    assert list_clause_prefixes(text) == ["☐"]


# The second box belongs to 52.209-12, so 52.207-6 must not take it
def test_box_belongs_to_next_clause():
    text = "52.207-6 SOLICITATION AUG 2024\n☒ 52.209-12 TAX MATTERS OCT 2025"
    assert list_clause_prefixes(text) == ["", "☒"]


# The label wrapped onto the second line of the table row
def test_wrapped_labels():
    text = "52.204-7 REGISTRATION, WITH NOV 2025\nAlt I ALTERNATE I (DEVIATION)"
    assert list_clause_alternates_or_deviations(text) == ["Alternate I; Deviation"]


# "DEVIATIONS" here is part of the title, not a label
def test_deviations_in_title():
    text = "52.252-6 AUTHORIZED DEVIATIONS IN CLAUSES NOV 2020"
    assert list_clause_alternates_or_deviations(text) == [None]