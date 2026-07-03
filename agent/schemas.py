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


class RunResult(BaseModel):
    """What came back from one sandboxed pipeline run."""

    exit_code: int
    stdout: str = ""
    stderr: str = ""
    result: dict | None = None
    run_dir: str = ""


class Attempt(BaseModel):
    n: int
    exit_code: int
    recovered: float | None = None
    verdict: Verdict
    run_dir: str = ""


class RunRecord(BaseModel):
    """One full reproduction: extraction, every attempt, final verdict."""

    paper_id: str
    extracted: Claim
    extraction_match: bool
    target_value: float
    tolerance: float
    attempts: list[Attempt] = []
    verdict: Verdict
    started: str
    seconds: float
