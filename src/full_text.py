# full_text.py

# Finds a clause's complete wording inside the solicitation itself.
# This beats the official version, because agencies often rewrite clauses for one solicitation.

import re
from collections import Counter

from src.models import MergedClause
from src.patterns import CLAUSE_NUMBER_PATTERN, DATE_PATTERN

# Printed after the last line of a clause: "(End of clause)" or "(End of provision)"
END_PATTERN = r"\(\s*End of (?:clause|provision)\s*\)"


# Joins the pages of each file into one long text, without page headers and footers
def join_pages(pages: list[dict]):
    files = {}
    for page in pages:
        files.setdefault(page["file_name"], []).append(page["page_content"].split("\n"))

    texts = []
    for page_lines in files.values():
        # Replacing digits with # makes "Page 5 of 68" and "Page 6 of 68" count as the same line
        counts = Counter(re.sub(r"\d", "#", line) for lines in page_lines for line in set(lines))

        # A line on more than half of the pages is a header or footer
        kept = [
            line for lines in page_lines for line in lines
            if len(page_lines) < 3 or counts[re.sub(r"\d", "#", line)] <= len(page_lines) / 2
        ]
        texts.append("\n".join(kept))

    return texts


# Returns the first date in some text, written our way, like "Feb 2026"
def first_date(text: str):
    match = re.search(DATE_PATTERN, text, re.IGNORECASE)
    return f"{match.group(1)[:3].capitalize()} {match.group(2)}" if match else None


# Checks whether a different clause starts somewhere in these lines.
# A clause starts with its number at the beginning of a line, and a date on that line or the next.
def has_other_clause(lines: list[str], number: str):
    for i, line in enumerate(lines):
        match = re.match(CLAUSE_NUMBER_PATTERN, line)
        if match and match.group() != number and first_date("\n".join(lines[i:i + 2])):
            return True
    return False


# Returns the clause's complete text, or None if the solicitation only lists its number
def find_full_text(texts: list[str], clause: MergedClause):
    if clause.date is None:
        return None

    for text in texts:
        # ^ with re.MULTILINE means the number has to be at the start of a line
        for match in re.finditer(r"^" + re.escape(clause.number) + r"\b", text, re.MULTILINE):
            end = re.search(END_PATTERN, text[match.start():], re.IGNORECASE)
            if end is None:
                break

            found = text[match.start():match.start() + end.end()]
            lines = found.split("\n")

            # The heading needs the same date, or this is only a mention or another version
            if first_date("\n".join(lines[:2])) != clause.date:
                continue

            # If another clause starts before the end, this was only a row in a list
            if not has_other_clause(lines[1:], clause.number):
                return found

    return None


# Some solicitations print a clause's heading twice, once with "(Deviation)" and once without,
# which looks like two versions. When both lead to the same text, keep only the labeled one.
def combine_repeats(clauses: list[MergedClause], texts: list[str]):
    labeled = {(clause.number, clause.date): clause for clause in clauses if clause.alternate_or_deviation}
    kept = []

    for clause in clauses:
        twin = labeled.get((clause.number, clause.date))

        is_repeat = (
            twin is not None
            and not clause.alternate_or_deviation
            and clause.listed_in == twin.listed_in  # both headings are on the same page
            and find_full_text(texts, clause) is not None
        )

        if not is_repeat:
            kept.append(clause)

    return kept