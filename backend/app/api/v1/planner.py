from __future__ import annotations

from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Exam, PlanItem, Subject, Topic, User
from app.schemas.planner import (
    ExamCreate,
    ExamOut,
    PlanItemOut,
    PlanItemUpdate,
    SubjectCreate,
    SubjectOut,
    TopicCreate,
    TopicOut,
    TopicUpdate,
    WeeklyPlanGenerateRequest,
    WeeklySummaryOut,
)
from app.services.planner_service import (
    build_weekly_summary,
    generate_weekly_plan,
    recover_missed_sessions,
    schedule_spaced_revision,
)

router = APIRouter(prefix="/planner", tags=["Study Planner"])


@router.get("/subjects", response_model=list[SubjectOut])
def list_subjects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [SubjectOut.model_validate(s) for s in db.query(Subject).filter_by(user_id=user.id).all()]


@router.post("/subjects", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
def create_subject(payload: SubjectCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subj = Subject(user_id=user.id, **payload.model_dump())
    db.add(subj)
    db.commit()
    db.refresh(subj)
    return SubjectOut.model_validate(subj)


@router.delete("/subjects/{subject_id}")
def delete_subject(subject_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subj = db.query(Subject).filter_by(id=subject_id, user_id=user.id).first()
    if not subj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")
    db.delete(subj)
    db.commit()
    return {"deleted": True}


@router.get("/topics", response_model=list[TopicOut])
def list_topics(
    subject_id: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Topic).join(Subject, Subject.id == Topic.subject_id).filter(Subject.user_id == user.id)
    if subject_id:
        q = q.filter(Topic.subject_id == subject_id)
    return [TopicOut.model_validate(t) for t in q.all()]


@router.post("/topics", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(payload: TopicCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subj = db.query(Subject).filter_by(id=payload.subject_id, user_id=user.id).first()
    if not subj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")
    topic = Topic(**payload.model_dump())
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return TopicOut.model_validate(topic)


@router.patch("/topics/{topic_id}", response_model=TopicOut)
def update_topic(topic_id: str, payload: TopicUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    topic = (
        db.query(Topic)
        .join(Subject, Subject.id == Topic.subject_id)
        .filter(Topic.id == topic_id, Subject.user_id == user.id)
        .first()
    )
    if not topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(topic, k, v)
    db.commit()
    db.refresh(topic)
    return TopicOut.model_validate(topic)


@router.post("/topics/{topic_id}/spaced-revision", response_model=TopicOut)
def advance_spaced_revision(
    topic_id: str,
    mastered_today: bool = True,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic = (
        db.query(Topic)
        .join(Subject, Subject.id == Topic.subject_id)
        .filter(Topic.id == topic_id, Subject.user_id == user.id)
        .first()
    )
    if not topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")
    updated = schedule_spaced_revision(db, topic, mastered_today=mastered_today)
    return TopicOut.model_validate(updated)


@router.get("/exams", response_model=list[ExamOut])
def list_exams(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    today = date.today()
    rows = db.query(Exam).filter_by(user_id=user.id).order_by(Exam.exam_date.asc()).all()
    out: list[ExamOut] = []
    for e in rows:
        item = ExamOut.model_validate(e)
        item.days_remaining = (e.exam_date - today).days
        out.append(item)
    return out


@router.post("/exams", response_model=ExamOut, status_code=status.HTTP_201_CREATED)
def create_exam(payload: ExamCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.subject_id:
        subj = db.query(Subject).filter_by(id=payload.subject_id, user_id=user.id).first()
        if not subj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")
    exam = Exam(user_id=user.id, **payload.model_dump())
    db.add(exam)
    db.commit()
    db.refresh(exam)
    out = ExamOut.model_validate(exam)
    out.days_remaining = (exam.exam_date - date.today()).days
    return out


@router.delete("/exams/{exam_id}")
def delete_exam(exam_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exam = db.query(Exam).filter_by(id=exam_id, user_id=user.id).first()
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exam not found")
    db.delete(exam)
    db.commit()
    return {"deleted": True}


@router.get("/plan", response_model=list[PlanItemOut])
def get_weekly_plan(
    week_start: date = Query(default_factory=date.today),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    week_end = week_start + timedelta(days=6)
    items = (
        db.query(PlanItem)
        .filter(PlanItem.user_id == user.id, PlanItem.scheduled_date >= week_start, PlanItem.scheduled_date <= week_end)
        .order_by(PlanItem.scheduled_date.asc(), PlanItem.sort_order.asc())
        .all()
    )
    return [PlanItemOut.model_validate(i) for i in items]


@router.post("/plan/generate", response_model=list[PlanItemOut])
def generate_plan(
    payload: WeeklyPlanGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = generate_weekly_plan(
        db=db,
        user_id=user.id,
        week_start=payload.week_start,
        daily_study_hours=payload.daily_study_hours,
        ramadan_mode=payload.ramadan_mode,
        blocked_windows=payload.blocked_windows,
    )
    return [PlanItemOut.model_validate(i) for i in items]


@router.patch("/plan/{item_id}", response_model=PlanItemOut)
def update_plan_item(
    item_id: str,
    payload: PlanItemUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(PlanItem).filter_by(id=item_id, user_id=user.id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan item not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return PlanItemOut.model_validate(item)


@router.post("/plan/recover-missed", response_model=list[PlanItemOut])
def recover_missed(
    from_date: date = Query(default_factory=date.today),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = recover_missed_sessions(db, user.id, from_date)
    return [PlanItemOut.model_validate(i) for i in items]


@router.get("/summary", response_model=WeeklySummaryOut)
def weekly_summary(
    week_start: date = Query(default_factory=date.today),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return build_weekly_summary(db, user.id, week_start)
