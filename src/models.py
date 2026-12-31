# models.py
# Defines what one clause record must contain

from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


class ClauseReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # REQUIRED
    number: str = Field(pattern=r"^\d{0,2}52\.2\d\d-\d+$")
    file_name: str
    page: int = Field(ge=1)

    # None - the tool looked and didn't find it
    title: str | None = None
    date: str | None = None
    alternate_or_deviation: str | None = None
    status: Literal["Applies", "Only Referenced", "Double-Check"] = "Double-Check"

# One clause version across the whole solicitation, after repeats are merged
class MergedClause(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: str
    title: str | None
    date: str | None
    alternate_or_deviation: str | None
    status: Literal["Applies", "Only Referenced", "Double-Check"]

    listed_in: list[str]     # places it was labeled Applies or Double-Check
    mentioned_in: list[str]  # places it was only mentioned
    
    # Filled in later by versions.py
    official_date: str | None = None
    version_check: Literal[
        "Same version", "Different version", "Not available", "Not checked"
    ] = "Not checked"

    # Filled in later by risk.py, only for clauses on the high-impact list
    gate: str | None = None
    check: str | None = None
    
    # Filled in later by summarize.py, only when --explain is used
    summary: str | None = None
    actions: list[str] = []

# The official published version of one clause
class OfficialClause(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: str
    title: str
    date: str | None  # None when the official file has no date
    text: str
    url: str          # where the text came from, so a person can check it

# One entry in config/high_impact_clauses.yaml
class HighImpactClause(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: str = Field(pattern=r"^\d{0,2}52\.2\d\d-\d+$")
    old_numbers: list[str] = []
    gate: str
    check: str


# What the AI has to return for one clause
class ClauseSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str
    actions: list[str]
    quote: str  # copied from the clause, so the code can check that it's real