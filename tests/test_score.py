# test_score.py
# Checks that score.py does the math correctly.

from eval.score import load_answer_key, score_clauses
from src.models import MergedClause


# Helper: builds a quick merged clause so each test only shows what matters
def make_merged(number, status="Applies"):
    return MergedClause(
        number=number,
        title=None,
        date=None,
        alternate_or_deviation=None,
        status=status,
        listed_in=[],
        mentioned_in=[],
    )


# One of each result: correct, wrong, flagged, and missed
def test_each_result_is_counted():
    clauses = [
        make_merged("52.204-21"),                          # correct
        make_merged("52.204-10"),                          # wrong, not in the yes set
        make_merged("52.233-3", status="Double-Check"),    # flagged
        make_merged("52.202-1", status="Only Referenced"), # missed
    ]
    yes = {"52.204-21", "52.233-3", "52.202-1"}

    score = score_clauses(clauses, yes, judgment=set())

    assert score["correct"] == {"52.204-21"}
    assert score["wrong"] == {"52.204-10"}
    assert score["flagged"] == {"52.233-3"}
    assert score["missed"] == {"52.202-1"}
    assert score["recall"] == 1 / 3     # found 1 of 3 that apply
    assert score["precision"] == 1 / 2  # 1 of 2 finds was right


# A clause the tool never saw at all still counts as missed
def test_unseen_clause_is_missed():
    score = score_clauses([], {"52.204-21"}, judgment=set())
    assert score["missed"] == {"52.204-21"}


# Judgment calls don't help or hurt the score
def test_judgment_calls_are_not_scored():
    clauses = [make_merged("52.204-21"), make_merged("52.217-5")]
    score = score_clauses(clauses, {"52.204-21"}, judgment={"52.217-5"})
    assert score["wrong"] == set()
    assert score["precision"] == 1


# One Yes row is enough, and rows without a clause number are skipped
def test_answer_key_is_read(tmp_path):
    key = tmp_path / "key.csv"
    key.write_text(
        "Clause number,Does this line add the clause?\n"
        "52.204-21,No\n"
        "52.204-21,Yes\n"
        "52.217-5,Judgment call\n"
        "52.204-10,No\n"
        "H001,Yes\n",
        encoding="utf-8",
    )
    assert load_answer_key(str(key)) == ({"52.204-21"}, {"52.217-5"})