# models.py
# Defines what one clause record must contain

from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


class ClauseReference(BaseModel):

    model_config = ConfigDict(extra="forbid")

    # REQUIRED
    number: str = Field(pattern=r"^(252|52)\.2\d\d-\d+$")
    file_name: str
    page: int = Field(ge=1)

    # None - the tool looked and didn't find it
    title: str | None = None
    date: str | None = None
    alternate_or_deviation: str | None = None

    status: Literal["Included", "Mentioned", "Check"] = "Check"