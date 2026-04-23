from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel

from app.models import Language, SubmissionStatus


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SignupRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class MeResponse(BaseModel):
    id: UUID
    username: str
    is_admin: bool


class ProblemCreate(BaseModel):
    title: str
    description_md: str
    sample_input: str = ""
    sample_output: str = ""


class ProblemUpdate(BaseModel):
    title: Optional[str] = None
    description_md: Optional[str] = None
    sample_input: Optional[str] = None
    sample_output: Optional[str] = None


class ProblemOut(BaseModel):
    id: UUID
    title: str
    description_md: str
    sample_input: str
    sample_output: str


class TestCaseCreate(BaseModel):
    input_data: str
    expected_output: str
    is_hidden: bool = True


class ContestCreate(BaseModel):
    name: str
    duration_seconds: int
    problem_ids: list[UUID]


class ContestOut(BaseModel):
    id: UUID
    name: str
    join_code: str
    duration_seconds: int
    starts_at: Optional[datetime]


class ContestProblemOut(BaseModel):
    id: UUID
    title: str
    order_index: int


class ContestDetailOut(BaseModel):
    contest: ContestOut
    problems: list[ContestProblemOut]


class RunRequest(BaseModel):
    language: Language
    source_code: str
    stdin: str = ""


class TestResult(BaseModel):
    passed: bool
    stdout: str
    stderr: str
    exit_code: int
    time_ms: int


class RunResponse(BaseModel):
    byte_count: int
    results: list[TestResult]


class SubmitRequest(BaseModel):
    language: Language
    source_code: str


class SubmissionOut(BaseModel):
    id: UUID
    language: Language
    byte_count: int
    status: SubmissionStatus
    stdout: str
    stderr: str
    created_at: datetime


class LeaderboardRow(BaseModel):
    user_id: UUID
    username: str
    solved: int
    total_bytes: int
    per_problem_bytes: dict[UUID, int]


class LeaderboardResponse(BaseModel):
    contest_id: UUID
    language: Optional[Language] = None
    rows: list[LeaderboardRow]

