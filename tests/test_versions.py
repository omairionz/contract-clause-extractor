# test_versions.py
# Checks that each clause gets the right version label.

from src import versions
from src.models import MergedClause, OfficialClause
from src.versions import check_versions, compare_versions


# Helpers: build a quick clause and official version so each test only shows what matters
def make_clause(date="Nov 2021", alternate_or_deviation=None, status="Applies"):
    return MergedClause(
        number="52.204-21",
        title="Basic Safeguarding of",  # cut off, like a title that wrapped
        date=date,
        alternate_or_deviation=alternate_or_deviation,
        status=status,
        listed_in=["fake.pdf p. 8"],
        mentioned_in=[],
    )


def make_official():
    return OfficialClause(
        number="52.204-21", title="Basic Safeguarding of Systems", date="Nov 2021", text="text", url="url"
    )


def test_same_date():
    assert compare_versions(make_clause(), make_official()) == "Same version"


def test_different_date():
    assert compare_versions(make_clause(date="Jun 2016"), make_official()) == "Different version"


# The dates match, but the agency changed the wording
def test_deviation_with_same_date():
    clause = make_clause(alternate_or_deviation="Deviation 2026-O0025")
    assert compare_versions(clause, make_official()) == "Different version"


def test_no_official_text():
    assert compare_versions(make_clause(), None) == "Not available"


# The official title replaces the cut-off one, and the official date is added
def test_official_details_are_added(monkeypatch):
    monkeypatch.setattr(versions, "fetch_clause", lambda number: make_official())
    clause = check_versions([make_clause(date="Jun 2016")])[0]
    assert clause.title == "Basic Safeguarding of Systems"
    assert clause.date == "Jun 2016"  # the solicitation's own date is kept
    assert clause.official_date == "Nov 2021"
    assert clause.version_check == "Different version"


# With no official version, the title from the solicitation is kept
def test_title_is_kept_when_not_available(monkeypatch):
    monkeypatch.setattr(versions, "fetch_clause", lambda number: None)
    clause = check_versions([make_clause()])[0]
    assert clause.title == "Basic Safeguarding of"
    assert clause.version_check == "Not available"


# Clauses that don't apply aren't looked up
def test_only_referenced_is_not_checked(monkeypatch):
    monkeypatch.setattr(versions, "fetch_clause", lambda number: make_official())
    clause = check_versions([make_clause(status="Only Referenced")])[0]
    assert clause.version_check == "Not checked"

# Without a date in the solicitation, we can't say whether the versions match
def test_no_date_in_solicitation():
    assert compare_versions(make_clause(date=None), make_official()) == "Not checked"