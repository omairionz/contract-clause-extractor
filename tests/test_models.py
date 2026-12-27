# test_models.py
# Checks that ClauseReference accepts good records and rejects bad ones.

import pytest
from pydantic import ValidationError

from src.models import ClauseReference


# A record with only the required fields works, and the rest become None
def test_missing_details_become_none():
    clause = ClauseReference(number="52.204-21", file_name="pws.pdf", page=17)
    assert clause.number == "52.204-21"
    assert clause.date is None


# Something that isn't a clause number is rejected
def test_bad_clause_number_is_rejected():
    with pytest.raises(ValidationError):
        ClauseReference(number="227.7103-7", file_name="pws.pdf", page=17)


# A record that doesn't say which page it came from is rejected
def test_missing_page_is_rejected():
    with pytest.raises(ValidationError):
        ClauseReference(number="52.204-21", file_name="pws.pdf")