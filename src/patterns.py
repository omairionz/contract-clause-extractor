# patterns.py
# Finds clause numbers in text

from src.pdf_text import load_documents

import re

def list_clause_numbers(text: str):
    # \b          start of a number, so 552.204 is not mistaken for 52.204
    # (?:252|52)  either 252 (DFARS) or 52 (FAR)
    # \.          a real period (a plain . would match any character)
    # 2\d\d       a 2 and two more digits, like "204"
    # -           a hyphen
    # \d+         one or more digits, like "21" or "7012"
    pattern = r"\b(?:252|52)\.2\d\d-\d+"

    # \1\2\3 puts the three pieces back together with nothing between them
    return re.findall(pattern, text)

