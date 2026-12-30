# test_cli.py
# Checks that cli.py stops when something is wrong with the input folder.

import pytest

from src.cli import find_solicitation_numbers, list_skipped_files, process_folder


# Helper: builds a quick page so each test only shows what matters
def make_page(file_name, text):
    return {"file_name": file_name, "page": 1, "page_content": text}


# Two solicitations in one folder are both found, so the tool knows to stop
def test_two_solicitations_are_found():
    pages = [
        make_page("a.pdf", "74330222R0033 Page 1 of 48"),
        make_page("b.pdf", "HT003826RE001 Page 1 of 68"),
        make_page("pws.pdf", "No solicitation number here"),
    ]
    assert find_solicitation_numbers(pages) == {"74330222R0033", "HT003826RE001"}


# The same number with and without hyphens is one solicitation
def test_hyphens_do_not_matter():
    pages = [make_page("a.pdf", "743302-22-R-0033"), make_page("b.pdf", "74330222R0033")]
    assert find_solicitation_numbers(pages) == {"74330222R0033"}


# A number on only one of three pages is a passing reference, so it's ignored
def test_passing_reference_is_ignored():
    pages = [
        make_page("pws.pdf", "This replaces HT003826RE001"),
        make_page("pws.pdf", "Scope of work"),
        make_page("pws.pdf", "Deliverables"),
    ]
    assert find_solicitation_numbers(pages) == set()


# Files that aren't PDFs are reported
def test_skipped_files_are_listed(tmp_path):
    (tmp_path / "pricing.xlsx").touch()  # touch creates an empty file
    (tmp_path / "solicitation.pdf").touch()
    assert list_skipped_files(str(tmp_path)) == ["pricing.xlsx"]


# A folder that doesn't exist, or has no PDFs, stops with a clear message
def test_bad_folders_stop(tmp_path):
    with pytest.raises(ValueError, match="no folder"):
        process_folder(str(tmp_path / "missing"), str(tmp_path))
    with pytest.raises(ValueError, match="no PDFs"):
        process_folder(str(tmp_path), str(tmp_path))