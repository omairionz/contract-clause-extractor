# patterns.py

# 1) Finds clause numbers in text
# 2) Finds date of each clause
# 3) Alternate or deviation
# 4) Title of clause

# Every list_ function takes the same page text and returns a list in the same order,
# with one item per clause number. None means "not found".

# patterns.py reads whats printed from each page
# extract.py does so for all pages and decides what it means

import re

# \b          start of a number, so 552.204 is not mistaken for 52.204
# (?:252|52)  either 252 (DFARS) or 52 (FAR)
# \.          a real period (a plain . would match any character)
# 2\d\d       a 2 and two more digits, like "204"
# -           a hyphen
# \d+         one or more digits, like "21" or "7012"
CLAUSE_NUMBER_PATTERN = r"\b(?:252|52)\.2\d\d-\d+"

# A month, an optional space, then a 4-digit year: "Jun 2020", "JUN 2020", "Oct2014"
# The two pairs of parentheses save the month and the year separately
DATE_PATTERN = r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\s*(\d{4})\b"

# "Alternate I", or "Deviation" with or without a number like 2026-O0036
ALTERNATE_OR_DEVIATION_PATTERN = r"\b(Alternate) ([IVXA]+)\b|\b(Deviation)(?: (\d{4}-O\d{4}))?"


def split_clause_text(text: str):
    matches = list(re.finditer(CLAUSE_NUMBER_PATTERN, text))
    pieces = []

    for i, match in enumerate(matches):
        if i + 1 < len(matches):
            end = matches[i + 1].start()
        else:
            end = len(text)
        end = min(end, match.end() + 300)
        pieces.append(text[match.end():end])

    return pieces


def list_clause_numbers(text: str):
    return re.findall(CLAUSE_NUMBER_PATTERN, text)


def list_clause_dates(text: str):
    dates = []

    for piece in split_clause_text(text):
        match = re.search(DATE_PATTERN, piece, re.IGNORECASE)
        if match:
            month = match.group(1)[:3].capitalize()
            dates.append(f"{month} {match.group(2)}")
        else:
            dates.append(None)

    return dates


def list_clause_alternates_or_deviations(text: str):
    results = []

    for piece in split_clause_text(text):
        first_line = piece.split("\n")[0]  # later lines often belong to another clause
        found = []

        for match in re.finditer(ALTERNATE_OR_DEVIATION_PATTERN, first_line, re.IGNORECASE):
            if match.group(1):
                label = f"Alternate {match.group(2).upper()}"
            elif match.group(4):
                label = f"Deviation {match.group(4).upper()}"
            else:
                label = "Deviation"

            if label not in found:  # the same label is often printed twice on a line
                found.append(label)

        results.append("; ".join(found) or None)  # an empty string becomes None

    return results


def list_clause_titles(text: str):
    titles = []

    for piece in split_clause_text(text):
        date = re.search(DATE_PATTERN, piece, re.IGNORECASE)
        if not date:
            titles.append(None)  # no date usually means the clause is only mentioned
            continue

        title = piece[:date.start()]
        # Remove labels such as "(Deviation)", "(Alternate I)" and "(Tailored)"
        title = re.sub(r"\((?:Alternate|Deviation|Tailored)[^)]*\)", "", title, flags=re.IGNORECASE)
        title = " ".join(title.split())  # turn line breaks and double spaces into one space
        title = title.strip(" .,(")      # trim leftover punctuation from both ends
        titles.append(title or None)

    return titles


def list_clause_prefixes(text: str):
    prefixes = []

    for match in re.finditer(CLAUSE_NUMBER_PATTERN, text):
        # rfind searches backwards for the last line break before this number.
        # Adding 1 moves to the first character of the line.
        line_start = text.rfind("\n", 0, match.start()) + 1
        prefix = text[line_start:match.start()].strip()

        # Some solicitations print the number twice: "52.202-1 52.202-1 Definitions"
        if prefix == match.group():
            prefix = ""

        prefixes.append(prefix)

    return prefixes


def build_clause_table(text: str):
    rows = []

    # zip walks through all four lists together: first items, then second items, and so on
    for number, title, date, alternate in zip(
        list_clause_numbers(text),
        list_clause_titles(text),
        list_clause_dates(text),
        list_clause_alternates_or_deviations(text),
    ):
        rows.append({
            "number": number,
            "title": title,
            "date": date,
            "alternate_or_deviation": alternate,
        })

    return rows
