from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, delete, select

from app.api.deps import get_db, require_admin
from app.api.schemas import ContestCreate, ContestOut, ProblemCreate, ProblemOut, ProblemUpdate, TestCaseCreate
from app.models import Contest, ContestProblem, Problem, TestCase, User
from app.services.contests import generate_join_code

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/problems", response_model=list[ProblemOut], dependencies=[Depends(require_admin)])
def list_problems(db: Session = Depends(get_db)):
    problems = db.exec(select(Problem).order_by(Problem.created_at.desc())).all()
    return [
        ProblemOut(
            id=p.id,
            title=p.title,
            description_md=p.description_md,
            sample_input=p.sample_input,
            sample_output=p.sample_output,
        )
        for p in problems
    ]


@router.post("/problems", response_model=ProblemOut, dependencies=[Depends(require_admin)])
def create_problem(payload: ProblemCreate, db: Session = Depends(get_db)):
    p = Problem(
        title=payload.title,
        description_md=payload.description_md,
        sample_input=payload.sample_input,
        sample_output=payload.sample_output,
        updated_at=datetime.utcnow(),
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return ProblemOut(
        id=p.id,
        title=p.title,
        description_md=p.description_md,
        sample_input=p.sample_input,
        sample_output=p.sample_output,
    )


@router.put("/problems/{problem_id}", response_model=ProblemOut, dependencies=[Depends(require_admin)])
def update_problem(problem_id: UUID, payload: ProblemUpdate, db: Session = Depends(get_db)):
    p = db.get(Problem, problem_id)
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")
    if payload.title is not None:
        p.title = payload.title
    if payload.description_md is not None:
        p.description_md = payload.description_md
    if payload.sample_input is not None:
        p.sample_input = payload.sample_input
    if payload.sample_output is not None:
        p.sample_output = payload.sample_output
    p.updated_at = datetime.utcnow()
    db.add(p)
    db.commit()
    db.refresh(p)
    return ProblemOut(
        id=p.id,
        title=p.title,
        description_md=p.description_md,
        sample_input=p.sample_input,
        sample_output=p.sample_output,
    )


@router.delete("/problems/{problem_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_problem(problem_id: UUID, db: Session = Depends(get_db)):
    p = db.get(Problem, problem_id)
    if not p:
        return
    db.exec(delete(TestCase).where(TestCase.problem_id == problem_id))
    db.exec(delete(ContestProblem).where(ContestProblem.problem_id == problem_id))
    db.delete(p)
    db.commit()


@router.post("/problems/{problem_id}/tests", status_code=201, dependencies=[Depends(require_admin)])
def add_testcase(problem_id: UUID, payload: TestCaseCreate, db: Session = Depends(get_db)):
    p = db.get(Problem, problem_id)
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")
    tc = TestCase(
        problem_id=problem_id,
        input_data=payload.input_data,
        expected_output=payload.expected_output,
        is_hidden=payload.is_hidden,
    )
    db.add(tc)
    db.commit()
    return {"ok": True, "id": str(tc.id)}


@router.delete("/tests/{test_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_testcase(test_id: UUID, db: Session = Depends(get_db)):
    tc = db.get(TestCase, test_id)
    if not tc:
        return
    db.delete(tc)
    db.commit()


@router.post("/contests", response_model=ContestOut)
def create_contest(
    payload: ContestCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    if not (3 <= len(payload.problem_ids) <= 5):
        raise HTTPException(status_code=400, detail="Contest must have 3 to 5 problems")
    join_code = generate_join_code(db)
    contest = Contest(
        name=payload.name,
        join_code=join_code,
        duration_seconds=payload.duration_seconds,
        created_by=admin.id,
    )
    db.add(contest)
    db.commit()
    db.refresh(contest)
    for idx, pid in enumerate(payload.problem_ids):
        if not db.get(Problem, pid):
            raise HTTPException(status_code=400, detail=f"Problem not found: {pid}")
        db.add(ContestProblem(contest_id=contest.id, problem_id=pid, order_index=idx))
    db.commit()
    return ContestOut(
        id=contest.id,
        name=contest.name,
        join_code=contest.join_code,
        duration_seconds=contest.duration_seconds,
        starts_at=contest.starts_at,
    )


@router.post("/contests/{contest_id}/start", response_model=ContestOut)
def start_contest(contest_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    contest = db.get(Contest, contest_id)
    if not contest:
        raise HTTPException(status_code=404, detail="Contest not found")
    if contest.starts_at is None:
        contest.starts_at = datetime.utcnow()
        db.add(contest)
        db.commit()
        db.refresh(contest)
    return ContestOut(
        id=contest.id,
        name=contest.name,
        join_code=contest.join_code,
        duration_seconds=contest.duration_seconds,
        starts_at=contest.starts_at,
    )

