# export.py

# saves clauses from extract.py into CSV and markdown format
# eventually save into Excel

import csv
import os

from src.models import MergedClause

# The digits before the period say which rulebook a clause comes from
SOURCES = {
    "52": "FAR",
    "252": "DFARS",   # Defense
    "352": "HHSAR",   # Health and Human Services
    "552": "GSAR",    # General Services Administration
    "852": "VAAR",    # Veterans Affairs
    "1852": "NFS",    # NASA
    "3052": "HSAR",   # Homeland Security
}

# The order the statuses appear in. Double-Check comes first, because a person has to act on it.
STATUS_ORDER = ["Double-Check", "Applies", "Only Referenced"]

DISCLAIMER = "Decision support only, not legal advice. Verify every clause against the solicitation."

# Returns the value used to sort a clause: gate first, then status, then number.
# Clauses without a gate use "9", so they come after gates 1, 2, and 3.
# Example: "52.204-21" becomes [52, 204, 21], so 52.204-9 comes before 52.204-21
def sort_key(clause: MergedClause):
    number_parts = [int(part) for part in clause.number.replace("-", ".").split(".")]
    return clause.gate or "9", STATUS_ORDER.index(clause.status), number_parts

# Turns clauses into sorted rows
def build_rows(clauses: list[MergedClause]):
    rows = []

    for clause in sorted(clauses, key=sort_key):
        rows.append({
            "Clause": clause.number,
            "Title": clause.title or "Not found",
            "Gate": clause.gate or "",
            "What to check": clause.check or "",
            "Summary": clause.summary or "",
            # One numbered action per line, inside the same cell
            "Actions": "\n".join(f"{i}. {action}" for i, action in enumerate(clause.actions, start=1)),
            "Version": clause.date or "Not found",
            "Alternate or deviation": clause.alternate_or_deviation or "",
            "Official version": clause.official_date or "",
            "Version check": clause.version_check,
            "Source": SOURCES.get(clause.number.split(".")[0], "Agency supplement"),
            "Status": clause.status,
            "Listed in": "; ".join(clause.listed_in),
            "Mentioned in": "; ".join(clause.mentioned_in),
        })

    return rows

# Saves the rows as a CSV file
def save_csv(rows: list[dict], file_path: str):
    with open(file_path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

# Saves the rows as a Markdown table, with totals and disclaimer at the top
def save_markdown(rows: list[dict], file_path: str, name: str):
    columns = list(rows[0])
    lines = [f"# Clauses in {name}", "", f"*{DISCLAIMER}*", ""]

    for status in STATUS_ORDER:
        total = sum(1 for row in rows if row["Status"] == status)
        lines.append(f"- **{status}:** {total}")

    lines.append("")
    lines.append("| " + " | ".join(columns) + " |")
    lines.append("|" + " --- |" * len(columns))

    for row in rows:
        # A | inside a title would start a new column, so \| marks it as plain text.
        # A line break would end the row, so <br> is used instead.
        values = [row[column].replace("|", "\\|").replace("\n", "<br>") for column in columns]
        lines.append("| " + " | ".join(values) + " |")

    with open(file_path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")


# Creates the output folder and saves both files in it
def export_clauses(clauses: list[MergedClause], output_folder: str):
    if not clauses:
        print("WARNING: no clauses found, so no files were saved")
        return

    os.makedirs(output_folder, exist_ok=True)  # exist_ok means it's fine if it's already there
    rows = build_rows(clauses)
    name = os.path.basename(output_folder)  # "output/abmc" becomes "abmc"

    save_csv(rows, os.path.join(output_folder, "clauses.csv"))
    save_markdown(rows, os.path.join(output_folder, "clauses.md"), name)
    print(f"Saved {len(rows)} clauses to {output_folder}")

