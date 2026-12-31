# test_full_text.py
# Checks that a clause's complete wording is found, and that lists of numbers aren't mistaken for it.

from src.full_text import combine_repeats, find_full_text, join_pages
from src.models import MergedClause

FULL_TEXT = "52.212-1 Instructions to Offerors (Feb 2026)\nHold prices for 180 days.\n(End of provision)"


# Helper: builds a quick clause so each test only shows what matters
def make_clause(number="52.212-1", date="Feb 2026"):
    return MergedClause(
        number=number,
        title="A Title",
        date=date,
        alternate_or_deviation=None,
        status="Applies",
        listed_in=["fake.pdf p. 57"],
        mentioned_in=[],
    )


# The text starts at the heading and stops at the end of the clause
def test_full_text_is_found():
    text = "Section L\n" + FULL_TEXT + "\nSection M"
    assert find_full_text([text], make_clause()) == FULL_TEXT


# This row is followed by a different clause, so the text after it isn't its own
def test_row_in_a_list_is_not_full_text():
    text = "52.204-7 System for Award Management Feb 2026\n" + FULL_TEXT
    assert find_full_text([text], make_clause(number="52.204-7")) is None


# A different date means it's a different version
def test_different_date_is_not_used():
    assert find_full_text([FULL_TEXT], make_clause(date="Sep 2023")) is None


# Page headers are removed, so they don't land in the middle of a sentence
def test_page_headers_are_removed():
    pages = [
        {"file_name": "fake.pdf", "page_content": f"Page {number} of 3\nText {word}"}
        for number, word in [(1, "one"), (2, "two"), (3, "three")]
    ]
    assert join_pages(pages) == ["Text one\nText two\nText three"]

# The same heading printed with and without "(Deviation)" is one clause
def test_repeated_heading_is_combined():
    plain = make_clause()
    labeled = plain.model_copy(update={"alternate_or_deviation": "Deviation"})
    assert combine_repeats([labeled, plain], [FULL_TEXT]) == [labeled]


# Two versions in a list are really two versions, so both stay
def test_listed_versions_are_not_combined():
    plain = make_clause()
    labeled = plain.model_copy(update={"alternate_or_deviation": "Alternate I"})
    assert len(combine_repeats([labeled, plain], ["52.212-1 Instructions Feb 2026"])) == 2