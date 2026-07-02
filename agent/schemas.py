from enum import Enum

from pydantic import BaseModel


class Claim(BaseModel):
    """The single result we try to reproduce from a paper."""

    paper_id: str
    dataset: str
    method: str
    metric: str
    value: float
    tolerance: float = 0.0
    evidence: str = ""
    notes: str = ""


class Verdict(str, Enum):
    REPRODUCED = "reproduced"
    NOT_REPRODUCED = "not_reproduced"
    ERROR = "error"
