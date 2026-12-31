# summarize.py

# Uses Claude to explain one clause in plain English, using only its official text:
#     python -m src.summarize 252.204-7025

import hashlib
import os
import sys

from anthropic import APIError
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.exceptions import OutputParserException

from src.cache import read_cache, save_cache
from src.fetch import fetch_clause
from src.models import ClauseSummary, MergedClause, OfficialClause
from src.full_text import find_full_text

MODEL_NAME = "claude-opus-5-6"
PROMPT_PATH = "config/summarize_clause.md"


# Connects to Claude. The answer has to match ClauseSummary, not free-form text.
def make_model():
    load_dotenv()  # reads ANTHROPIC_API_KEY from the .env file
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise ValueError("ANTHROPIC_API_KEY is missing from your .env file")
    model = ChatAnthropic(model=MODEL_NAME, max_tokens=8000)
    return model.with_structured_output(ClauseSummary, method="json_schema")


# Puts the clause into the prompt file's {number}, {title}, and {text} spots
def build_prompt(clause: OfficialClause):
    with open(PROMPT_PATH, encoding="utf-8") as file:
        prompt = file.read()

    return prompt.format(number=clause.number, title=clause.title, text=clause.text)


# Makes spacing, capital letters, and quote marks the same, so only the words are compared
def simplify(text: str):
    for curly, straight in {"“": '"', "”": '"', "’": "'", "‘": "'"}.items():
        text = text.replace(curly, straight)
    return " ".join(text.lower().split())


# Checks that the quote really is in the clause
def is_real_quote(quote: str, text: str):
    quote = simplify(quote).strip(' ".')
    return quote != "" and quote in simplify(text)


# Returns the summary, or None if Claude's quote isn't in the clause.
# An invented quote means the rest of the summary can't be trusted either.
def summarize_clause(clause: OfficialClause, model):
    summary = model.invoke(build_prompt(clause))

    if not is_real_quote(summary.quote, clause.text):
        return None

    return summary

# Returns the saved summary if there is one. Otherwise asks Claude and saves the answer.
def get_summary(clause: OfficialClause, model):
    # The file name includes a short code made from the model name and the whole prompt.
    # If the clause, the prompt, or the model changes, so does the code, and Claude is asked again.
    code = hashlib.sha256((MODEL_NAME + build_prompt(clause)).encode()).hexdigest()[:12]
    name = f"{clause.number}-{code}.json"

    saved = read_cache(name, max_age_days=None)
    if saved is not None:
        return ClauseSummary.model_validate_json(saved)

    summary = summarize_clause(clause, model)
    if summary is not None:
        save_cache(name, summary.model_dump_json().encode())

    return summary


# Picks the best text to explain, and a note telling the reader where it came from.
# The solicitation's own wording comes first, because that's what the company would agree to.
def choose_text(clause: MergedClause, texts: list[str]):
    full_text = find_full_text(texts, clause)
    if full_text is not None:
        source = OfficialClause(
            number=clause.number, title=clause.title or "", date=clause.date, text=full_text, url="solicitation"
        )
        return source, "Based on this solicitation's own wording. "

    official = fetch_clause(clause.number)
    if official is None or clause.version_check == "Same version":
        return official, ""

    return official, f"Based on the {official.date} official version. This solicitation's wording may differ. "


# Explains one clause from the solicitation
def explain_clause(clause: MergedClause, texts: list[str], model):
    source, note = choose_text(clause, texts)
    if source is None:
        return clause.model_copy(update={"summary": "No text found to explain. Look this clause up before bidding."})

    print(f"  Explaining {clause.number}...")
    try:
        summary = get_summary(source, model)
    except (APIError, OutputParserException) as error:
        print(f"WARNING: couldn't explain {clause.number}: {error}")
        summary = None

    if summary is None:
        return clause.model_copy(update={"summary": "No summary. Read this clause yourself before bidding."})

    return clause.model_copy(update={"summary": note + summary.summary, "actions": summary.actions})


# Explains every clause that has a gate, and leaves the rest as they are
def add_summaries(clauses: list[MergedClause], texts: list[str], model):
    return [explain_clause(clause, texts, model) if clause.gate else clause for clause in clauses]


if __name__ == "__main__":
    clause = fetch_clause(sys.argv[1])

    # Without the official text, Claude would have to answer from memory, so don't ask
    if clause is None:
        sys.exit("No official text found, so there is nothing to summarize")

    summary = get_summary(clause, make_model())

    if summary is None:
        sys.exit("The summary was thrown out, because its quote isn't in the clause")

    print(f"{clause.number} {clause.title} ({clause.date})")
    print()
    print(summary.summary)
    print()
    for action in summary.actions:
        print(f"- {action}")
    print()
    print(f'Quote: "{summary.quote}"')