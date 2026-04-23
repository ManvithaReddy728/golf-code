from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.api.deps import get_current_user, get_db
from app.api.schemas import RunRequest, RunResponse, SubmissionOut, SubmitRequest, TestResult
from app.models import (
    Contest,
    ContestParticipant,
    Language,
    Problem,
    Submission,
    SubmissionStatus,
    TestCase,
    User,
)
from app.services.bytes import utf8_len
from app.services.judge import judge_io
from app.services.ws_hub import hub

router = APIRouter(prefix="/api", tags=["submissions"])


def _ensure_can_submit(db: Session, contest_id: UUID, problem_id: UUID, user: User):
    contest = db.get(Contest, contest_id)
    if not contest:
        raise HTTPException(status_code=404, detail="Contest not found")
    if not db.get(Problem, problem_id):
        raise HTTPException(status_code=404, detail="Problem not found")
    if not db.get(ContestParticipant, (contest_id, user.id)):
        raise HTTPException(status_code=403, detail="Join contest first")
    return contest


@router.post("/contests/{contest_id}/problems/{problem_id}/run", response_model=RunResponse)
def run_against_sample(
    contest_id: UUID,
    problem_id: UUID,
    payload: RunRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _ensure_can_submit(db, contest_id, problem_id, user)

    p = db.get(Problem, problem_id)
    tests = [(payload.stdin, p.sample_output)] if payload.stdin else [(p.sample_input, p.sample_output)]
    accepted, results, _status = judge_io(payload.language, payload.source_code, tests)

    return RunResponse(
        byte_count=utf8_len(payload.source_code),
        results=[
            TestResult(
                passed=r.passed if accepted else r.passed,
                stdout=r.stdout,
                stderr=r.stderr,
                exit_code=r.exit_code,
                time_ms=r.time_ms,
            )
            for r in results
        ],
    )


@router.post("/contests/{contest_id}/problems/{problem_id}/submit", response_model=SubmissionOut)
def submit(
    contest_id: UUID,
    problem_id: UUID,
    payload: SubmitRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    contest = _ensure_can_submit(db, contest_id, problem_id, user)
    if contest.starts_at is None:
        raise HTTPException(status_code=400, detail="Contest not started")

    tests = db.exec(
        select(TestCase).where(TestCase.problem_id == problem_id, TestCase.is_hidden == True)  # noqa: E712
    ).all()
    if not tests:
        raise HTTPException(status_code=400, detail="Problem has no hidden tests configured")

    test_pairs = [(t.input_data, t.expected_output) for t in tests]
    accepted, results, status_str = judge_io(payload.language, payload.source_code, test_pairs)

    status = SubmissionStatus(status_str)
    byte_count = utf8_len(payload.source_code)
    last = results[-1] if results else None
    sub = Submission(
        contest_id=contest_id,
        problem_id=problem_id,
        user_id=user.id,
        language=payload.language,
        source_code=payload.source_code,
        byte_count=byte_count,
        status=status,
        stdout=last.stdout if last else "",
        stderr=last.stderr if last else "",
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    # push leaderboard updates when submission accepted
    if accepted:
        hub.enqueue_leaderboard_broadcast(contest_id)

    return SubmissionOut(
        id=sub.id,
        language=sub.language,
        byte_count=sub.byte_count,
        status=sub.status,
        stdout=sub.stdout,
        stderr=sub.stderr,
        created_at=sub.created_at,
    )


@router.get("/contests/{contest_id}/my-submissions", response_model=list[SubmissionOut])
def my_submissions(
    contest_id: UUID,
    problem_id: UUID | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not db.get(ContestParticipant, (contest_id, user.id)):
        raise HTTPException(status_code=403, detail="Join contest first")
    stmt = select(Submission).where(Submission.contest_id == contest_id, Submission.user_id == user.id)
    if problem_id:
        stmt = stmt.where(Submission.problem_id == problem_id)
    subs = db.exec(stmt.order_by(Submission.created_at.desc())).all()
    return [
        SubmissionOut(
            id=s.id,
            language=s.language,
            byte_count=s.byte_count,
            status=s.status,
            stdout=s.stdout,
            stderr=s.stderr,
            created_at=s.created_at,
        )
        for s in subs
    ]

