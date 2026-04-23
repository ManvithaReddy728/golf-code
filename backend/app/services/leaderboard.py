from __future__ import annotations

from collections import defaultdict
from uuid import UUID

from sqlmodel import Session, select

from app.models import Language, Submission, SubmissionStatus, User


def compute_leaderboard(db: Session, contest_id: UUID, language: Language | None = None):
    stmt = select(Submission).where(
        Submission.contest_id == contest_id, Submission.status == SubmissionStatus.accepted
    )
    if language is not None:
        stmt = stmt.where(Submission.language == language)
    submissions = db.exec(stmt).all()

    # best[user_id][problem_id] = best_byte_count
    best: dict[UUID, dict[UUID, int]] = defaultdict(dict)
    for s in submissions:
        cur = best[s.user_id].get(s.problem_id)
        if cur is None or s.byte_count < cur:
            best[s.user_id][s.problem_id] = s.byte_count

    users = db.exec(select(User).where(User.id.in_(list(best.keys())))).all() if best else []
    user_by_id = {u.id: u for u in users}

    rows = []
    for user_id, per_prob in best.items():
        solved = len(per_prob)
        total = sum(per_prob.values())
        u = user_by_id.get(user_id)
        rows.append(
            {
                "user_id": user_id,
                "username": u.username if u else str(user_id),
                "solved": solved,
                "total_bytes": total,
                "per_problem_bytes": per_prob,
            }
        )

    rows.sort(key=lambda r: (-r["solved"], r["total_bytes"], r["username"]))
    return rows

