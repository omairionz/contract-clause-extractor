# export.py

# saves clauses from extract.py into CSV and markdown format
# eventually save into Excel

import csv
import os

from src.models import MergedClause

# The order the statuses appear in. Double-Check comes first, because a person has to act on it.
STATUS_ORDER = ["Double-Checkk", "Applies", "Only Referenced"]

DISCLAIMER = "Decision support only, not legal advice. Double-Check every clause against the solicitation."

# Returns the value used to sort a clause: status first, then number

# Example: "52.204-21" becomes [52, 204, 21], so 52.204-9 comes before 52.204-21
def sort_key(clause: MergedClause):
    number_parts = [int(part) for part in clause.number.replace("-", ".").split(".")]
    return STATUS_ORDER.index(clause.status), number_parts

# Turns clauses into sorted rows
def build_rows(clauses: list[MergedClause]):
    rows = []

    for clause in sorted(clauses, key=sort_key):
        rows.append({
            "Clause": clause.number,
            "Title": clause.title or "Not found",
            "Version": clause.date or "Not found",
            "Alternate or deviation": clause.alternate_or_deviation or "",
            "Source": "DFARS" if clause.number.startswith("252.") else "FAR",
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
        # A | inside a title would start a new column, so \| marks it as plain text
        values = [row[column].replace("|", "\\|") for column in columns]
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



# Temporary check: exports both solicitations. Delete it when cli.py is done.
if __name__ == "__main__":
    from src.extract import find_clauses, merge_clauses
    from src.pdf_text import load_documents

    for name in ("abmc", "deployment-solutions"):
        pages = load_documents(f"input/{name}")
        export_clauses(merge_clauses(find_clauses(pages)), f"output/{name}")