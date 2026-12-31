# cli.py

# Runs the whole tool on one solicitation folder using one command
# python -m src.cli input/abmc

import argparse
import os
import re
import sys
import requests

from src.export import export_clauses
from src.extract import find_clauses, merge_clauses
from src.pdf_text import load_documents
from src.versions import check_versions
from src.risk import add_gates, load_high_impact
from src.summarize import add_summaries, make_model
from src.full_text import combine_repeats, join_pages

# A solicitation number, like "74330222R0033" or "HT003826RE001":
# [A-Z0-9]{6}    the contracting office, like "743302"
# \d{2}          the fiscal year, like "22"
# [BQR]          the type: B = invitation for bids, Q = request for quotes, R = request for proposals
# [A-Z0-9]{4,8}  the serial number, like "0033"
# -?             a hyphen is allowed between the parts
SOLICITATION_NUMBER_PATTERN = r"\b[A-Z0-9]{6}-?\d{2}-?[BQR]-?[A-Z0-9]{4,8}\b"



# Reads what was typed on the command line, then runs the tool
def main():
    parser = argparse.ArgumentParser(description="Find every FAR and DFARS clause in a solicitation.")
    parser.add_argument("folder", help="the folder holding one solicitation's PDFs, like input/abmc")
    
    parser.add_argument("--explain", action="store_true", help="use Claude to explain the gate clauses (costs money)")
    arguments = parser.parse_args()
    folder = arguments.folder
    # "input/abmc/" -> "input/abmc" -> "abmc", so results go to output/abmc
    name = os.path.basename(os.path.normpath(folder))

    try:
        process_folder(folder, os.path.join("output", name), arguments.explain)
    except ValueError as error:
        sys.exit(f"ERROR: {error}")  # prints the message and stops, without a long traceback
    except PermissionError as error:
        sys.exit(f"ERROR: couldn't save {error.filename}. If it's open in Excel, close it and run this again.")



# Returns the solicitation numbers these files belong to.
# A number counts only if it's on at least half of a file's pages, like a page header.
# That way, one passing reference to another solicitation is ignored.
def find_solicitation_numbers(pages: list[dict]):
    page_totals = {}    # file name -> how many pages it has
    number_totals = {}  # (file name, number) -> how many pages the number is on

    for page in pages:
        file_name = page["file_name"]
        page_totals[file_name] = page_totals.get(file_name, 0) + 1

        # set() removes repeats, so each number counts once per page
        for number in set(re.findall(SOLICITATION_NUMBER_PATTERN, page["page_content"])):
            number = number.replace("-", "")
            key = (file_name, number)
            number_totals[key] = number_totals.get(key, 0) + 1

    return {
        number
        for (file_name, number), total in number_totals.items()
        if total >= page_totals[file_name] / 2
    }


# Returns the files in the folder that the tool can't read, so nothing is skipped silently
def list_skipped_files(input_folder: str):
    return [
        name for name in sorted(os.listdir(input_folder))
        if not name.lower().endswith(".pdf")
    ]


# Runs every step on one folder. ValueError means "stop, and tell the user why".
def process_folder(input_folder: str, output_folder: str, explain: bool = False):
    if not os.path.isdir(input_folder):
        raise ValueError(f"There is no folder called {input_folder}")

    for name in list_skipped_files(input_folder):
        print(f"WARNING: skipped {name}, because only PDFs can be read")

    pages = load_documents(input_folder)
    if not pages:
        raise ValueError(f"There are no PDFs in {input_folder}")

    numbers = find_solicitation_numbers(pages)
    if len(numbers) > 1:
        raise ValueError(
            f"These files look like {len(numbers)} different solicitations: "
            f"{', '.join(sorted(numbers))}. Put each one in its own folder."
        )
    
    # Made before the slow steps, so a missing API key stops the tool right away
    model = make_model() if explain else None

    texts = join_pages(pages)
    clauses = combine_repeats(merge_clauses(find_clauses(pages)), texts)

    clauses = add_gates(clauses, load_high_impact())
    
    # If the internet is down, the tool still saves its results, just without version checks
    print("Checking versions. The first run can take a minute or so...")

    try:
        clauses = check_versions(clauses)
        if explain:
            clauses = add_summaries(clauses, texts, model)
    except requests.RequestException:
        print("WARNING: couldn't reach the official clause files, so some steps were skipped")

    for label in ("Same version", "Different version", "Not available"):
        total = sum(1 for clause in clauses if clause.version_check == label)
        print(f"  {label}: {total}")

    # Lists the clauses in each gate, so the biggest risks show up right away
    print("Clauses that can stop you from winning:")
    for gate in sorted({clause.gate for clause in clauses if clause.gate}):
        numbers = sorted({clause.number for clause in clauses if clause.gate == gate})
        print(f"  {gate}: {', '.join(numbers)}")
        
    export_clauses(clauses, output_folder)
    return clauses


if __name__ == "__main__":
    main()