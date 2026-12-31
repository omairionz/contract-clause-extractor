# export.py

# saves clauses from extract.py as Excel, CSV, and Markdown files

import csv
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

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

# The columns on the first Excel sheet, in reading order: what it is, then what to do about it
GATE_COLUMNS = [
    "Gate", "Clause", "Title", "What to check", "Summary", "Actions",
    "Status", "Version", "Version check", "Listed in",
]

# How wide each Excel column is, in characters. Any column not listed gets 16.
WIDTHS = {
    "Title": 34, "What to check": 34, "Summary": 60, "Actions": 60,
    "Listed in": 28, "Mentioned in": 28, "Term": 28, "Meaning": 90,
}

# Background colors, chosen by the gate's first character
GATE_COLORS = {"1": "F8CBAD", "2": "FFE699", "3": "DDEBF7"}

HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF")
THIN_LINE = Side(style="thin", color="D9D9D9")
BORDER = Border(top=THIN_LINE, bottom=THIN_LINE, left=THIN_LINE, right=THIN_LINE)

# The Guide sheet, which explains every label
GUIDE = [
    {"Term": "1 - Bid rejected", "Meaning": "Getting this wrong can get your offer thrown out before anyone scores it."},
    {"Term": "2 - Not eligible", "Meaning": "You have to meet this requirement to win or perform the contract."},
    {"Term": "3 - Lose on price or score", "Meaning": "You can still bid, but this affects how your offer compares to others."},
    {"Term": "Applies", "Meaning": "The solicitation lists this clause as part of the contract."},
    {"Term": "Double-Check", "Meaning": "The tool couldn't tell whether this clause applies. Look at the page listed."},
    {"Term": "Only Referenced", "Meaning": "The number is printed somewhere, but the solicitation doesn't clearly add the clause."},
    {"Term": "Same version", "Meaning": "The date matches the official published clause. The solicitation may still fill in blanks."},
    {"Term": "Different version", "Meaning": "The wording may differ from the official clause. Read it in the solicitation."},
    {"Term": "Not available", "Meaning": "There is no official text to compare with, often because the clause is new."},
    {"Term": "Not checked", "Meaning": "The solicitation gives no date for this clause, or the check couldn't run."},
]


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


# Adds one formatted sheet to the Excel file
def add_sheet(workbook: Workbook, name: str, columns: list[str], rows: list[dict]):
    sheet = workbook.create_sheet(name)
    sheet.append(columns)

    for row in rows:
        sheet.append([row[column] for column in columns])

    for cells in sheet.iter_rows():
        for cell in cells:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = BORDER

    for cell in sheet[1]:  # row 1 holds the column names
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT

    for number, column in enumerate(columns, start=1):
        sheet.column_dimensions[get_column_letter(number)].width = WIDTHS.get(column, 16)

    if "Gate" in columns:
        color_gates(sheet, columns.index("Gate") + 1)

    sheet.freeze_panes = "A2"  # keeps the column names in view while scrolling
    sheet.auto_filter.ref = sheet.dimensions  # adds the filter arrows

    # Prints sideways, with every column fitting on the page
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0  # 0 means as many pages long as it needs
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.print_title_rows = "1:1"  # repeats the column names on every page


# Colors each gate cell, so the most serious clauses stand out
def color_gates(sheet, gate_column: int):
    for row in range(2, sheet.max_row + 1):
        cell = sheet.cell(row, gate_column)
        color = GATE_COLORS.get(str(cell.value or "")[:1])
        if color:
            cell.fill = PatternFill("solid", fgColor=color)
            cell.font = Font(name="Calibri", bold=True)


# Saves the rows as an Excel file with three sheets: Gate Clauses, All Clauses, and Guide
def save_excel(rows: list[dict], file_path: str, disclaimer: str):
    workbook = Workbook()
    workbook.remove(workbook.active)  # a new workbook starts with an empty sheet we don't need

    # Without --explain, Summary and Actions are empty, so leave them out
    gate_rows = [row for row in rows if row["Gate"]]
    gate_columns = [column for column in GATE_COLUMNS if any(row[column] for row in gate_rows)]

    if gate_rows:
        add_sheet(workbook, "Gate Clauses", gate_columns, gate_rows)

    add_sheet(workbook, "All Clauses", list(rows[0]), rows)
    add_sheet(workbook, "Guide", ["Term", "Meaning"], GUIDE + [{"Term": "Please note", "Meaning": disclaimer}])

    workbook.save(file_path)


# Creates the output folder and saves all three files in it
def export_clauses(clauses: list[MergedClause], output_folder: str):
    if not clauses:
        print("WARNING: no clauses found, so no files were saved")
        return

    os.makedirs(output_folder, exist_ok=True)  # exist_ok means it's fine if it's already there
    rows = build_rows(clauses)
    name = os.path.basename(output_folder)  # "output/abmc" becomes "abmc"

    save_excel(rows, os.path.join(output_folder, "clauses.xlsx"), DISCLAIMER)
    save_csv(rows, os.path.join(output_folder, "clauses.csv"))
    save_markdown(rows, os.path.join(output_folder, "clauses.md"), name)
    print(f"Saved {len(rows)} clauses to {output_folder}")