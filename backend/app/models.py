from __future__ import annotations

import enum
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlmodel import Field, SQLModel


class Language(str, enum.Enum):
    python = "python"
    javascript = "javascript"
    c = "c"


class SubmissionStatus(str, enum.Enum):
    queued = "queued"
    running = "running"
    accepted = "accepted"
    wrong_answer = "wrong_answer"
    runtime_error = "runtime_error"
    time_limit = "time_limit"
    compile_error = "compile_error"


class User(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    username: str = Field(index=True, unique=True)
    password_hash: str
    is_admin: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Problem(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    title: str
    description_md: str
    sample_input: str = ""
    sample_output: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class TestCase(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    problem_id: UUID = Field(foreign_key="problem.id", index=True)
    input_data: str
    expected_output: str
    is_hidden: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Contest(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    name: str
    join_code: str = Field(index=True, unique=True)
    duration_seconds: int
    starts_at: Optional[datetime] = Field(default=None, index=True)
    created_by: UUID = Field(foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ContestProblem(SQLModel, table=True):
    contest_id: UUID = Field(foreign_key="contest.id", primary_key=True)
    problem_id: UUID = Field(foreign_key="problem.id", primary_key=True)
    order_index: int = Field(default=0, index=True)


class ContestParticipant(SQLModel, table=True):
    contest_id: UUID = Field(foreign_key="contest.id", primary_key=True)
    user_id: UUID = Field(foreign_key="user.id", primary_key=True)
    joined_at: datetime = Field(default_factory=datetime.utcnow)


class Submission(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    contest_id: UUID = Field(foreign_key="contest.id", index=True)
    problem_id: UUID = Field(foreign_key="problem.id", index=True)
    user_id: UUID = Field(foreign_key="user.id", index=True)

    language: Language
    source_code: str
    byte_count: int

    status: SubmissionStatus = Field(default=SubmissionStatus.queued, index=True)
    stdout: str = ""
    stderr: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

