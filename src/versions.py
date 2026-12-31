# versions.py

# Compares each clause in the solicitation with the official published version,
# so nobody reads the official wording and assumes it's what the solicitation uses.

from src.fetch import fetch_clause
from src.models import MergedClause, OfficialClause


# Decides which label one clause gets
def compare_versions(clause: MergedClause, official: OfficialClause | None):
    if official is None:
        return "Not available"

    # Without a date in the solicitation, there's nothing to compare
    if clause.date is None:
        return "Not checked"

    # A deviation means the agency changed the wording, even if the dates match
    if "Deviation" in (clause.alternate_or_deviation or ""):
        return "Different version"

    if clause.date == official.date:
        return "Same version"

    return "Different version"


# Returns the clauses with the official title, the official date, and a version label added.
# Clauses that are Only Referenced are left as they are, because they don't apply.
def check_versions(clauses: list[MergedClause]):
    checked = []

    for clause in clauses:
        if clause.status == "Only Referenced":
            checked.append(clause)
            continue

        official = fetch_clause(clause.number)

        # model_copy makes a new clause with only these fields changed
        checked.append(clause.model_copy(update={
            "title": official.title if official else clause.title,
            "official_date": official.date if official else None,
            "version_check": compare_versions(clause, official),
        }))

    return checked