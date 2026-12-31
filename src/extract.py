# extract.py

# Finds every clause on every page and returns one labeled record for each
# Decides which clauses apply, then merges repeats.

# patterns.py reads what's printed from each page
# extract.py does so for all pages and decides what it means

import re

from src.models import ClauseReference, MergedClause
from src.patterns import build_clause_table, list_clause_prefixes

# A marked checkbox at the start of a line: "X", "[X]", "__X__", or a check symbol.
# "(x)" is left out on purpose, because it's usually the Roman numeral for ten.
SELECTED_PATTERN = r"[\[_\s]*[Xx☒☑✓✔][\]_\s]"

# A plain list number and nothing else, like "(3)"
LIST_NUMBER_PATTERN = r"\(\d+\)"

# Box 27a on Standard Form 1449, the first page of many solicitations.
# When it's checked, the clauses named in it apply, even though the form gives no dates.
FORM_BOX_TEXT = "27a. SOLICITATION INCORPORATES BY REFERENCE"


# Decides whether a clause applies, is only referenced, or needs a double-check
def label_clause(prefix: str, date: str | None):
    # On some forms the X is a picture, so the text can't prove whether the box is checked
    if FORM_BOX_TEXT in prefix:
        return "Double-Check"
    
    if date is None:
        return "Only Referenced"

    if prefix == "":
        return "Applies"

    if re.match(SELECTED_PATTERN, prefix + " "):
        return "Applies"

    if re.fullmatch(LIST_NUMBER_PATTERN, prefix):
        return "Double-Check"

    return "Only Referenced"


# Finds every clause on every page and returns one labeled record for each
def find_clauses(pages: list[dict]):
    clauses = []

    for page in pages:
        text = page["page_content"]

        # Both lists are in the same order, so zip pairs each row with its own prefix
        for row, prefix in zip(build_clause_table(text), list_clause_prefixes(text)):
            clauses.append(ClauseReference(
                **row,
                file_name=page["file_name"],
                page=page["page"],
                status=label_clause(prefix, row["date"]),
            ))

    return clauses


# Helper: returns the first value that isn't None, or None if there isn't one
def first_known(values: list[str | None]):
    for value in values:
        if value is not None:
            return value
    return None


# Helper: lists where the clauses appear, like "pws.pdf p. 17", without repeats
def list_locations(clauses: list[ClauseReference]):
    locations = []

    for clause in clauses:
        location = f"{clause.file_name} p. {clause.page}"
        if location not in locations:
            locations.append(location)

    return locations


# Merges repeats, so each clause version becomes one row
def merge_clauses(clauses: list[ClauseReference]):
    listed = {}    # Applies or Double-Check, grouped by number + date + alternate/deviation
    mentions = {}  # Only Referenced, grouped by number only, because mentions rarely give a version

    # Clauses that are listed with a date somewhere in the solicitation
    dated_numbers = {
        clause.number for clause in clauses
        if clause.status != "Only Referenced" and clause.date
    }

    # Step 1: sort every record into a group.
    # setdefault gets the group's list, or starts an empty one if the group is new.
    for clause in clauses:
        # Box 27a gives no date. If the clause is listed with a date somewhere else,
        # that record is better, so the form only counts as a mention.
        has_better_record = clause.date is None and clause.number in dated_numbers

        if clause.status == "Only Referenced" or has_better_record:
            mentions.setdefault(clause.number, []).append(clause)
        else:
            version = (clause.number, clause.date, clause.alternate_or_deviation)
            listed.setdefault(version, []).append(clause)

    merged = []

    # Step 2: make one row for each listed version
    for (number, date, alternate), group in listed.items():
        listed_in = list_locations(group)
        mentioned_in = list_locations(mentions.get(number, []))

        # One clear "Applies" settles it. Otherwise a person still needs to check.
        is_applies = any(clause.status == "Applies" for clause in group)

        merged.append(MergedClause(
            number=number,
            title=first_known([clause.title for clause in group]),
            date=date,
            alternate_or_deviation=alternate,
            status="Applies" if is_applies else "Double-Check",
            listed_in=listed_in,
            # Skip pages where it's already listed
            mentioned_in=[place for place in mentioned_in if place not in listed_in],
        ))

    # Step 3: make one row for each clause that is only referenced
    listed_numbers = {number for number, date, alternate in listed}

    for number, group in mentions.items():
        if number not in listed_numbers:
            merged.append(MergedClause(
                number=number,
                title=first_known([clause.title for clause in group]),
                date=first_known([clause.date for clause in group]),
                alternate_or_deviation=None,
                status="Only Referenced",
                listed_in=[],
                mentioned_in=list_locations(group),
            ))

    return merged
