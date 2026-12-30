# fetch.py

# Gets the official title, date, and full text of one FAR or DFARS clause
# from the files the government publishes on GitHub:
#     python -m src.fetch 52.204-21

import re
import sys
import xml.etree.ElementTree as ET

import requests

from src.cache import read_cache, save_cache
from src.models import OfficialClause

# The digits before the period pick the rulebook, and each rulebook has its own folder
OFFICIAL_FOLDERS = {
    "52": "https://raw.githubusercontent.com/GSA/GSA-Acquisition-FAR/master/dita/",
    "252": "https://raw.githubusercontent.com/GSA/GSA-Acquisition-DFARS/master/dita/",
}

# A date in parentheses, like "(Nov 2021)", "(JUNE 2013)", or "(Sept 2006)"
# [a-z]*  allows the rest of a month's name
OFFICIAL_DATE_PATTERN = r"\(\s*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s*(\d{4})\s*\)"

# Builds the web address of a clause's official file, or None if we have no source for it
def build_url(number: str):
    folder = OFFICIAL_FOLDERS.get(number.split(".")[0])
    return f"{folder}{number}.dita" if folder else None


# Downloads one file. Returns None if the file doesn't exist.
def download_file(url: str):
    response = requests.get(url, timeout=30)  # give up after 30 seconds instead of waiting forever

    if response.status_code == 404:  # 404 means "no such file"
        return None

    response.raise_for_status()  # any other problem stops the tool with an error
    return response.content


# Turns the downloaded file into a title, a date, and readable text.
# Returns None for a reserved clause, which is a number that is no longer used.
def parse_clause(content: bytes, number: str, url: str):
    root = ET.fromstring(content)

    # The title tag holds "52.204-21 Basic Safeguarding of..." so remove the number
    title = " ".join("".join(root.find(".//title").itertext()).split())
    title = title.removeprefix(number).strip(" .")

    body = root.find(".//conbody")
    if body is None:  # most reserved clauses have a title but no body
        return None

    # Some links have an address but no words, so show the address.
    # "245.107.dita#DFARS_245.107" becomes "245.107", and web addresses stay whole.
    for link in body.iter("xref"):
        if not "".join(link.itertext()).strip():
            link.text = link.get("href", "").split(".dita")[0]

    # Mark where each paragraph starts, because the next step removes every line break
    for paragraph in body.iter("p"):
        paragraph.text = "¶" + (paragraph.text or "")

    text = " ".join("".join(body.itertext()).split())
    text = "\n".join(line.strip() for line in text.split("¶") if line.strip())
    if not text:  # some reserved clauses have a body with nothing in it
        return None

    # The clause's own date is the first one. Later dates belong to its alternates.
    match = re.search(OFFICIAL_DATE_PATTERN, text, re.IGNORECASE)
    date = f"{match.group(1)[:3].capitalize()} {match.group(2)}" if match else None

    return OfficialClause(number=number, title=title, date=date, text=text, url=url)


# Combines the steps. Returns None if there is no official text for the clause.
def fetch_clause(number: str):
    url = build_url(number)
    if url is None:
        return None

    # Use the saved copy if there is one. Otherwise download the file and save it.
    name = f"{number}.dita"
    content = read_cache(name)

    if content is None:
        content = download_file(url)
        if content is None:
            return None
        save_cache(name, content)

    return parse_clause(content, number, url)


if __name__ == "__main__":
    clause = fetch_clause(sys.argv[1])

    if clause is None:
        print("No official text found.")
    else:
        print(clause.title)
        print(clause.date)
        print(clause.url)
        print()
        print(clause.text)
