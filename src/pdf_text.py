# pdf_text.py

import os
import re # Python's pattern matching library, used in rejoin_clause_numbers
import pdfplumber
import glob as glob_module

# extracts text from each pdf and puts text inside documents[]
# similar method in rfp-analyzer/src/parse_rfp.py
def load_documents(data_path: str): 
    documents = []
    data_paths = sorted(glob_module.glob(os.path.join(data_path, "*.pdf")))

    if not data_paths:
        print(f"WARNING: no PDFs found in {os.path.abspath(data_path)}")

    for pdf_path in data_paths:
        pages = []
        file_name = os.path.basename(pdf_path)
        with pdfplumber.open(pdf_path) as pdf: 
            for page_num, page in enumerate(pdf.pages): 
                text = page.extract_text() or ""

                if not text.strip():
                    print(f"WARNING: no text on {file_name} page {page_num + 1} (may be scanned)")
                
                pages.append({
                    "page_content": text,
                    "page": page_num + 1,
                    "file_name": file_name
                })

        pages = line_number_removal(pages)
        for page in pages:
            page["page_content"] = rejoin_clause_numbers(page["page_content"])

        documents.extend(pages)

    return documents

# Removes printed line numbers (1, 2, 3...) from the start of each line.
def line_number_removal(pages: list[dict]):
    expected_line_number = 1 # line number we expect to see next
    total_lines = 0 # every line in file
    removed_lines = 0 # number of removed lines / how many lines started with expected_line_number
    cleaned_pages = []

    for page in pages:
        cleaned_lines = []

        for line in page["page_content"].split("\n"):
            total_lines += 1
            first_word = line.split(" ")[0]

            # only remove line numbers we expect
            if first_word == str(expected_line_number):
                line = line[len(first_word):].lstrip()
                expected_line_number += 1
                removed_lines += 1

            cleaned_lines.append(line)

        cleaned_pages.append({**page, "page_content": "\n".join(cleaned_lines)})

    # safety check if line numbers weren't removed sufficiently or they do not exist
    return cleaned_pages if removed_lines > total_lines / 2 else pages

def rejoin_clause_numbers(text: str):
    # \b            start of a number, so 552.204 is not mistaken for 52.204
    # (252\.|52\.)  piece 1: "252." or "52."
    # \s*           any spaces or line breaks (this is what gets thrown away)
    # (2\d\d-)      piece 2: a 2, two more digits, and a hyphen, like "204-"
    # \s*           any spaces or line breaks again
    # (\d+)         piece 3: the last digits, like "7012"
    pattern = r"\b(252\.|52\.)\s*(2\d\d-)\s*(\d+)"

    # \1\2\3 puts the three pieces back together with nothing between them
    return re.sub(pattern, r"\1\2\3", text)

# ADDED: temporary check. Runs only when you run this file directly.
# Delete it later
if __name__ == "__main__":
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(project_root, "input", "abmc")
    for page in load_documents(data_path):
        if "pws" in page["file_name"].lower() and page["page"] in (17, 18):
            print(f"\n===== {page['file_name']}, page {page['page']} =====")
            print(page["page_content"])
