from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.api.deps import get_current_user, get_db
from app.api.schemas import LeaderboardResponse
from app.models import ContestParticipant, Language, User
from app.services.leaderboard import compute_leaderboard

router = APIRouter(prefix="/api/contests", tags=["leaderboard"])


@router.get("/{contest_id}/leaderboard", response_model=LeaderboardResponse)
def leaderboard(
    contest_id: UUID,
    language: Language | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not db.get(ContestParticipant, (contest_id, user.id)):
        raise HTTPException(status_code=403, detail="Join contest first")
    rows = compute_leaderboard(db, contest_id, language=language)
    return LeaderboardResponse(
        contest_id=contest_id,
        language=language,
        rows=[
            {
                "user_id": r["user_id"],
                "username": r["username"],
                "solved": r["solved"],
                "total_bytes": r["total_bytes"],
                "per_problem_bytes": r["per_problem_bytes"],
            }
            for r in rows
        ],
    )

