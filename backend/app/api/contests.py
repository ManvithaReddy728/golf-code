from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.api.deps import get_current_user, get_db
from app.api.schemas import ContestDetailOut, ContestOut, ContestProblemOut
from app.models import Contest, ContestParticipant, ContestProblem, Problem, User

router = APIRouter(prefix="/api/contests", tags=["contests"])


@router.get("/by-code/{join_code}", response_model=ContestOut)
def get_by_code(join_code: str, db: Session = Depends(get_db)):
    contest = db.exec(select(Contest).where(Contest.join_code == join_code.upper())).first()
    if not contest:
        raise HTTPException(status_code=404, detail="Contest not found")
    return ContestOut(
        id=contest.id,
        name=contest.name,
        join_code=contest.join_code,
        duration_seconds=contest.duration_seconds,
        starts_at=contest.starts_at,
    )


@router.post("/{contest_id}/join")
def join_contest(
    contest_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    contest = db.get(Contest, contest_id)
    if not contest:
        raise HTTPException(status_code=404, detail="Contest not found")
    existing = db.get(ContestParticipant, (contest_id, user.id))
    if not existing:
        db.add(ContestParticipant(contest_id=contest_id, user_id=user.id))
        db.commit()
    return {"ok": True}


@router.get("/{contest_id}", response_model=ContestDetailOut)
def contest_detail(
    contest_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    contest = db.get(Contest, contest_id)
    if not contest:
        raise HTTPException(status_code=404, detail="Contest not found")
    if not db.get(ContestParticipant, (contest_id, user.id)):
        raise HTTPException(status_code=403, detail="Join contest first")

    cps = db.exec(
        select(ContestProblem, Problem)
        .where(ContestProblem.contest_id == contest_id)
        .join(Problem, Problem.id == ContestProblem.problem_id)
        .order_by(ContestProblem.order_index.asc())
    ).all()
    problems = [
        ContestProblemOut(id=p.id, title=p.title, order_index=cp.order_index) for (cp, p) in cps
    ]
    return ContestDetailOut(
        contest=ContestOut(
            id=contest.id,
            name=contest.name,
            join_code=contest.join_code,
            duration_seconds=contest.duration_seconds,
            starts_at=contest.starts_at,
        ),
        problems=problems,
    )


@router.get("/{contest_id}/timer")
def contest_timer(
    contest_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    contest = db.get(Contest, contest_id)
    if not contest:
        raise HTTPException(status_code=404, detail="Contest not found")
    if not db.get(ContestParticipant, (contest_id, user.id)):
        raise HTTPException(status_code=403, detail="Join contest first")

    now = datetime.now(timezone.utc)
    starts_at = contest.starts_at.replace(tzinfo=timezone.utc) if contest.starts_at else None
    ends_at = (starts_at.timestamp() + contest.duration_seconds) if starts_at else None
    return {
        "server_now_ms": int(now.timestamp() * 1000),
        "starts_at_ms": int(starts_at.timestamp() * 1000) if starts_at else None,
        "ends_at_ms": int(ends_at * 1000) if ends_at else None,
    }

