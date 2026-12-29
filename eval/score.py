# score.py

# Compares the tool's results with a hand-made answer key:
# python -m eval.score abmc

import argparse
import csv
import os
import re
import sys

from src.extract import find_clauses, merge_clauses
from src.models import MergedClause
from src.patterns import CLAUSE_NUMBER_PATTERN
from src.pdf_text import load_documents

NUMBER_COLUMN = "Clause number"
ANSWER_COLUMN = "Does this line add the clause?"


def main():
    parser = argparse.ArgumentParser(description="Score the tool against an answer key.")
    parser.add_argument("name", help="the solicitation's folder name, like abmc")
    name = parser.parse_args().name

    key_path = os.path.join("eval", "ground_truth", f"{name}.csv")
    if not os.path.isfile(key_path):
        sys.exit(f"ERROR: There is no answer key at {key_path}")

    pages = load_documents(os.path.join("input", name))
    if not pages:
        sys.exit(f"ERROR: There are no PDFs in {os.path.join('input', name)}")

    yes, judgment = load_answer_key(key_path)
    clauses = merge_clauses(find_clauses(pages))
    print_score(name, score_clauses(clauses, yes, judgment), yes, judgment)
    

# Reads an answer key and returns two sets of clause numbers: yes and judgment.
# A clause can have many rows, so one "Yes" anywhere makes the whole clause a yes.
def load_answer_key(file_path: str):
    answers = {}  # clause number -> every answer given for it

    with open(file_path, encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            number = row[NUMBER_COLUMN].strip()

            # Skip rows without a FAR or DFARS number, which version 1 doesn't cover
            if re.fullmatch(CLAUSE_NUMBER_PATTERN, number):
                answers.setdefault(number, set()).add(row[ANSWER_COLUMN].strip().lower())

    yes = {number for number, given in answers.items() if "yes" in given}
    judgment = {number for number, given in answers.items() if "judgment call" in given} - yes

    return yes, judgment


# Compares the tool's clauses with the answer key
def score_clauses(clauses: list[MergedClause], yes: set[str], judgment: set[str]):
    applies = {clause.number for clause in clauses if clause.status == "Applies"}
    double_check = {clause.number for clause in clauses if clause.status == "Double-Check"}

    # Judgment calls have no right answer, so they don't help or hurt the score.
    # On sets, - means "remove", & means "in both", and len counts the items.
    applies = applies - judgment
    correct = applies & yes

    return {
        "correct": correct,
        "wrong": applies - yes,
        "flagged": (yes & double_check) - applies,
        "missed": yes - applies - double_check,
        # Recall: of the clauses that really apply, how many did the tool say apply?
        "recall": len(correct) / len(yes) if yes else 0,
        # Precision: of the clauses the tool said apply, how many really do?
        "precision": len(correct) / len(applies) if applies else 0,
    }


# Prints the score, and names every clause that needs a look
def print_score(name: str, score: dict, yes: set[str], judgment: set[str]):
    found = len(score["correct"])

    print(f"\n{name}")
    print(f"  Recall:    {score['recall']:.1%}  ({found} of {len(yes)} clauses that apply were found)")
    print(f"  Precision: {score['precision']:.1%}  ({found} of {found + len(score['wrong'])} finds were right)")
    print(f"  Not scored: {len(judgment)} judgment calls")

    for label in ("missed", "wrong", "flagged"):
        numbers = ", ".join(sorted(score[label])) or "none"
        print(f"  {label.capitalize()}: {numbers}")


if __name__ == "__main__":
    main()