# test_pdf_text.py
# Checks that the functions in pdf_text.py give the right answers.

from src.pdf_text import line_number_removal, rejoin_clause_numbers


# A clause number split across two lines should be put back together
def test_split_number_is_rejoined():
    result = rejoin_clause_numbers("252.240-\n7997")  # \n means a line break
    assert result == "252.240-7997"


# A stray space inside a clause number should be removed
def test_stray_space_is_removed():
    result = rejoin_clause_numbers("252. 240-7997")
    assert result == "252.240-7997"


# A file without line numbers should not be changed
def test_file_without_line_numbers_is_unchanged():
    pages = [{
        "page_content": "1 Kick Off Meeting\nWithin 5 business days\nVirtual via MS Teams",
        "page": 1,
        "file_name": "fake.pdf",
    }]
    assert line_number_removal(pages) == pages


# A line number must not become part of a clause number
def test_line_number_does_not_create_fake_clause():
    pages = [{
        "page_content": "1 in accordance with DFARS clause 252.204-\n2 7012.",
        "page": 1,
        "file_name": "fake.pdf",
    }]
    cleaned = line_number_removal(pages)
    text = rejoin_clause_numbers(cleaned[0]["page_content"])

    assert "252.204-7012" in text     # the real clause is there
    assert "252.204-2" not in text    # the fake one is not