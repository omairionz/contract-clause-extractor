# risk.py

# Marks the clauses that can stop a company from winning.
# The list of clauses is in config/high_impact_clauses.yaml, so it can change without changing code.

import yaml

from src.models import HighImpactClause, MergedClause

HIGH_IMPACT_PATH = "config/high_impact_clauses.yaml"


# Reads the list and returns a dictionary: clause number -> its gate and what to check.
# Old numbers point to the same entry, so older solicitations work too.
def load_high_impact(file_path: str = HIGH_IMPACT_PATH):
    with open(file_path, encoding="utf-8") as file:
        gates = yaml.safe_load(file)

    lookup = {}

    for gate, items in gates.items():
        for item in items:
            entry = HighImpactClause(gate=gate, **item)

            for number in [entry.number] + entry.old_numbers:
                if number in lookup:
                    raise ValueError(f"{number} is in {file_path} more than once")
                lookup[number] = entry

    return lookup


# Returns the clauses with a gate and what to check added to the ones on the list.
# Clauses that are Only Referenced don't apply, so they don't get a gate.
def add_gates(clauses: list[MergedClause], lookup: dict[str, HighImpactClause]):
    marked = []

    for clause in clauses:
        entry = lookup.get(clause.number)

        if entry is None or clause.status == "Only Referenced":
            marked.append(clause)
        else:
            marked.append(clause.model_copy(update={"gate": entry.gate, "check": entry.check}))

    return marked