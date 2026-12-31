# test_summarize.py
# Checks the code around the AI. A pretend model stands in for Claude,
# so these tests are free and work without the internet or an API key.

from src import summarize
from src.models import ClauseSummary, MergedClause, OfficialClause
from src.summarize import add_summaries, build_prompt, choose_text, get_summary, is_real_quote, summarize_clause

CLAUSE = OfficialClause(
    number="52.204-21",
    title="Basic Safeguarding",
    date="Nov 2021",
    text="(a) The Contractor shall limit\nsystem access to “authorized users”.",
    url="url",
)


# Always gives the answer it was made with, and counts how many times it's asked
class PretendModel:
    def __init__(self, quote="The Contractor shall limit system access"):
        self.calls = 0
        self.answer = ClauseSummary(summary="Control who can log in.", actions=["Limit access"], quote=quote)

    def invoke(self, prompt):
        self.calls += 1
        return self.answer


# The number, title, and text all make it into the prompt
def test_prompt_is_filled_in():
    prompt = build_prompt(CLAUSE)
    assert "52.204-21 Basic Safeguarding" in prompt
    assert CLAUSE.text in prompt
    assert "{text}" not in prompt


# Line breaks, capital letters, and curly quote marks don't matter
def test_real_quote():
    assert is_real_quote('the contractor shall limit system access to "authorized users"', CLAUSE.text)


def test_invented_quote():
    assert not is_real_quote("The Contractor shall pay a fine", CLAUSE.text)
    assert not is_real_quote("", CLAUSE.text)


def test_good_summary_is_kept():
    model = PretendModel("The Contractor shall limit system access")
    assert summarize_clause(CLAUSE, model).actions == ["Limit access"]


# A made-up quote means the whole summary is thrown out
def test_summary_with_invented_quote_is_thrown_out():
    model = PretendModel("The Contractor shall pay a fine")
    assert summarize_clause(CLAUSE, model) is None

# Helper: builds a quick clause from a solicitation
def make_clause(gate="2 - Not eligible", version_check="Same version"):
    return MergedClause(
        number="52.204-21",
        title="Basic Safeguarding",
        date="Nov 2021",
        alternate_or_deviation=None,
        status="Applies",
        listed_in=["fake.pdf p. 8"],
        mentioned_in=[],
        version_check=version_check,
        gate=gate,
    )


# The second time is free. Changing the prompt asks Claude again.
def test_summary_is_saved(monkeypatch, tmp_path):
    prompt = "Explain {number} {title} {text}"
    prompt_file = tmp_path / "prompt.md"
    prompt_file.write_text(prompt)
    monkeypatch.setattr(summarize, "PROMPT_PATH", str(prompt_file))
    monkeypatch.chdir(tmp_path)  # work in an empty folder, so your real cache isn't used

    model = PretendModel()
    assert get_summary(CLAUSE, model) == get_summary(CLAUSE, model)
    assert model.calls == 1

    prompt_file.write_text(prompt + " in one sentence")
    get_summary(CLAUSE, model)
    assert model.calls == 2


# Only clauses with a gate are sent to Claude, because each one costs money
def test_only_gate_clauses_are_explained(monkeypatch):
    model = PretendModel()
    monkeypatch.setattr(summarize, "fetch_clause", lambda number: CLAUSE)
    monkeypatch.setattr(summarize, "get_summary", lambda clause, model: model.invoke(""))

    result = add_summaries([make_clause(), make_clause(gate=None)], [], model)

    assert result[0].summary == "Control who can log in."
    assert result[1].summary is None
    assert model.calls == 1


# The reader is warned when the summary is about a different version
def test_different_version_gets_a_warning(monkeypatch):
    monkeypatch.setattr(summarize, "fetch_clause", lambda number: CLAUSE)
    monkeypatch.setattr(summarize, "get_summary", lambda clause, model: model.invoke(""))

    clause = add_summaries([make_clause(version_check="Different version")], [], PretendModel())[0]
    assert clause.summary.startswith("Based on the Nov 2021 official version.")


# With no official text, Claude is never asked
def test_no_official_text_is_not_explained(monkeypatch):
    model = PretendModel()
    monkeypatch.setattr(summarize, "fetch_clause", lambda number: None)
    clause = add_summaries([make_clause()], [], model)[0]
    assert clause.summary.startswith("No text found")
    assert model.calls == 0

# The solicitation's own wording is used even when there's an official version
def test_solicitation_wording_comes_first(monkeypatch):
    monkeypatch.setattr(summarize, "fetch_clause", lambda number: CLAUSE)
    text = "52.204-21 Basic Safeguarding (Nov 2021)\nHold prices for 180 days.\n(End of clause)"

    source, note = choose_text(make_clause(version_check="Different version"), [text])

    assert "180 days" in source.text
    assert note == "Based on this solicitation's own wording. "