# extract.py
# Decide what clauses are included vs. mentioned

import re

from src.models import ClauseReference
from src.patterns import build_clause_table, list_clause_prefixes

# A marked checkbox at the start of a line: "X", "[X]", "__X__", or a check symbol.
# "(x)" is left out on purpose, because it's usually the Roman numeral for ten.
SELECTED_PATTERN = r"[\[_\s]*[Xx☒☑✓✔][\]_\s]"

# A plain list number and nothing else, like "(3)"
LIST_NUMBER_PATTERN = r"\(\d+\)"

# Decides whether a clause in included in the solicitation or only mentioned
def label_clause(prefix: str, date: str | None):
    if date is None:
        return "Mentioned"

    if prefix == "":
        return "Included"

    if re.match(SELECTED_PATTERN, prefix + " "):
        return "Included"

    if re.fullmatch(LIST_NUMBER_PATTERN, prefix):
        return "Check"

    return "Mentioned"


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