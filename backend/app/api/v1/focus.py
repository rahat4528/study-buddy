from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Profile, QuranItem, StudySession, Subject, User, WeeklyReflection
from app.schemas.focus import (
    DailyMotivationOut,
    FocusStatsOut,
    StudySessionCreate,
    StudySessionOut,
    WeeklyReflectionCreate,
    WeeklyReflectionOut,
)
from app.services.gamification_service import compute_streaks_and_award_badges, gentle_streak_message

router = APIRouter(prefix="/focus", tags=["Focus & Motivation"])


@router.post("/sessions", response_model=StudySessionOut, status_code=status.HTTP_201_CREATED)
def log_study_session(
    payload: StudySessionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.subject_id:
        if not db.query(Subject).filter_by(id=payload.subject_id, user_id=user.id).first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")

    sess = StudySession(
        user_id=user.id,
        subject_id=payload.subject_id,
        duration_minutes=payload.duration_minutes,
        pomodoro_cycles=payload.pomodoro_cycles,
        paused_for_prayer=payload.paused_for_prayer,
        ambient_mode=payload.ambient_mode,
        completed_at=datetime.now(timezone.utc),
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    compute_streaks_and_award_badges(db, user.id)
    return StudySessionOut.model_validate(sess)


@router.get("/sessions", response_model=list[StudySessionOut])
def list_study_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(StudySession).filter_by(user_id=user.id).order_by(StudySession.completed_at.desc()).limit(50).all()
    return [StudySessionOut.model_validate(r) for r in rows]


@router.get("/stats", response_model=FocusStatsOut)
def get_focus_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = db.query(StudySession).filter_by(user_id=user.id).all()
    today = datetime.now(timezone.utc).date()
    total_minutes = sum(s.duration_minutes for s in sessions)
    today_minutes = sum(s.duration_minutes for s in sessions if s.completed_at.date() == today)
    current_streak, longest_streak, badges = compute_streaks_and_award_badges(db, user.id)
    return FocusStatsOut(
        total_sessions=len(sessions),
        total_minutes=total_minutes,
        today_minutes=today_minutes,
        current_streak_days=current_streak,
        longest_streak_days=longest_streak,
        gentle_encouragement=gentle_streak_message(current_streak, today_minutes),
        badges=badges,
    )


@router.get("/motivation", response_model=DailyMotivationOut)
def get_daily_motivation(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter_by(user_id=user.id).first()
    today = datetime.now(timezone.utc).date()
    ayah = db.query(QuranItem).filter(QuranItem.status == "published").first()
    return DailyMotivationOut(
        date=today,
        niyyah_statement=profile.niyyah_statement if profile and profile.niyyah_statement else "I study sincerely to seek beneficial knowledge and serve my community.",
        why_i_study=profile.why_i_study if profile and profile.why_i_study else "To honor my parents, build useful skills, and earn Allah's pleasure.",
        motivation_title="Steady Sincere Effort",
        motivation_message="Results belong to Allah; your duty today is one focused, honest session.",
        arabic_reminder=ayah.arabic_text if ayah else "فَإِنَّ مَعَ الْعُسْرِ يُسْرًا",
        reference=ayah.reference if ayah else "Quran 94:5",
    )


@router.get("/reflections", response_model=list[WeeklyReflectionOut])
def list_reflections(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(WeeklyReflection).filter_by(user_id=user.id).order_by(WeeklyReflection.week_start.desc()).all()
    return [WeeklyReflectionOut.model_validate(r) for r in rows]


@router.post("/reflections", response_model=WeeklyReflectionOut, status_code=status.HTTP_201_CREATED)
def create_reflection(
    payload: WeeklyReflectionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ref = WeeklyReflection(user_id=user.id, **payload.model_dump())
    db.add(ref)
    db.commit()
    db.refresh(ref)
    compute_streaks_and_award_badges(db, user.id)
    return WeeklyReflectionOut.model_validate(ref)
