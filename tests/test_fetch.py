# test_fetch.py
# Checks that official clause files are found and read correctly.
# These tests use a small made-up file, so they work without the internet.

from src import fetch
from src.fetch import build_url, fetch_clause, parse_clause

# A tiny version of an official file, with the same tags as the real ones
FAKE_FILE = b"""<dita><concept>
<title><ph>52.204-21</ph> Basic Safeguarding
of Systems.</title>
<conbody>
<p>As prescribed in 4.1903, insert the following clause:</p>
<p>Basic Safeguarding of Systems (June 2020)</p>
<ol><li><p><ph>(a)</ph> <i>Definitions</i>.
As used in this clause</p></li></ol>
<p>Alternate I (Mar 2023)</p>
</conbody>
</concept></dita>"""


# FAR and DFARS clauses come from different folders
def test_build_url():
    assert build_url("52.204-21").endswith("GSA-Acquisition-FAR/master/dita/52.204-21.dita")
    assert build_url("252.204-7012").endswith("GSA-Acquisition-DFARS/master/dita/252.204-7012.dita")


# We don't have a source for agency clauses yet
def test_no_source_for_agency_clause():
    assert build_url("352.211-3") is None
    assert fetch_clause("352.211-3") is None


# The number and the period are removed, and the wrapped title is joined
def test_title():
    assert parse_clause(FAKE_FILE, "52.204-21", "url").title == "Basic Safeguarding of Systems"


# "June 2020" is written our way, and the alternate's later date is ignored
def test_date():
    assert parse_clause(FAKE_FILE, "52.204-21", "url").date == "Jun 2020"


# Every paragraph gets its own line, with no line breaks inside it
def test_text_has_one_line_per_paragraph():
    lines = parse_clause(FAKE_FILE, "52.204-21", "url").text.split("\n")
    assert len(lines) == 4
    assert lines[2] == "(a) Definitions. As used in this clause"


# A reserved clause has a title, but its body is missing or empty
def test_reserved_clause():
    no_body = b"<dita><concept><title>52.214-30 [Reserved]</title></concept></dita>"
    empty_body = b"<dita><concept><title>52.223-6 [Reserved]</title><conbody/></concept></dita>"
    assert parse_clause(no_body, "52.214-30", "url") is None
    assert parse_clause(empty_body, "52.223-6", "url") is None


# When the file doesn't exist, the result is None instead of a crash.
# monkeypatch swaps in a pretend download for this one test.
def test_missing_file(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # work in an empty folder, so your real cache isn't used
    monkeypatch.setattr(fetch, "download_file", lambda url: None)
    assert fetch_clause("52.204-91") is None


# Asking for the same clause twice only downloads it once
def test_second_time_uses_cache(monkeypatch, tmp_path):
    downloads = []

    def pretend_download(url):
        downloads.append(url)
        return FAKE_FILE

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(fetch, "download_file", pretend_download)

    first = fetch_clause("52.204-21")
    second = fetch_clause("52.204-21")

    assert first == second
    assert len(downloads) == 1


# Links without words show their address, so no information is lost
def test_links_without_words():
    content = b"""<dita><concept><title>52.204-21 Title.</title><conbody>
    <p>See <xref href="https://www.sprs.example/"/> and <xref href="245.107.dita#DFARS_245.107"/>.</p>
    </conbody></concept></dita>"""
    text = parse_clause(content, "52.204-21", "url").text
    assert text == "See https://www.sprs.example/ and 245.107."