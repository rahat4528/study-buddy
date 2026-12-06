from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.encryption import decrypt_journal_text
from app.models import (
    EncryptedBlob,
    Exam,
    Favorite,
    JournalEntry,
    MoodCheckin,
    PlanItem,
    Profile,
    StudySession,
    Subject,
    Topic,
    User,
    UserBadge,
    WeeklyReflection,
)
from app.schemas.profile import (
    AccountExportResponse,
    DeleteAccountResponse,
    ProfileOut,
    ProfileUpdateRequest,
)

router = APIRouter(tags=["Profile & Account"])


@router.get("/profile", response_model=ProfileOut)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter_by(user_id=user.id).first()
    if not profile:
        profile = Profile(user_id=user.id, display_name="Student")
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return ProfileOut.model_validate(profile)


@router.patch("/profile", response_model=ProfileOut)
def update_profile(payload: ProfileUpdateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter_by(user_id=user.id).first()
    if not profile:
        profile = Profile(user_id=user.id)
        db.add(profile)
        db.flush()

    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "country_code" and value:
            value = value.upper()
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return ProfileOut.model_validate(profile)


@router.get("/account/export", response_model=AccountExportResponse)
def export_my_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter_by(user_id=user.id).first()
    subjects = db.query(Subject).filter_by(user_id=user.id).all()
    topics = db.query(Topic).join(Subject, Subject.id == Topic.subject_id).filter(Subject.user_id == user.id).all()
    exams = db.query(Exam).filter_by(user_id=user.id).all()
    plan_items = db.query(PlanItem).filter_by(user_id=user.id).all()
    sessions = db.query(StudySession).filter_by(user_id=user.id).all()
    moods = db.query(MoodCheckin).filter_by(user_id=user.id).all()
    journals = db.query(JournalEntry).filter_by(user_id=user.id).all()
    blobs = db.query(EncryptedBlob).filter_by(user_id=user.id).all()
    favorites = db.query(Favorite).filter_by(user_id=user.id).all()
    reflections = db.query(WeeklyReflection).filter_by(user_id=user.id).all()
    badges = db.query(UserBadge).filter_by(user_id=user.id).all()

    return AccountExportResponse(
        exported_at=datetime.now(timezone.utc),
        user={"id": user.id, "email": user.email, "role": user.role, "created_at": user.created_at.isoformat()},
        profile=ProfileOut.model_validate(profile).model_dump(mode="json") if profile else None,
        subjects=[{"id": s.id, "name": s.name, "difficulty": s.difficulty, "priority": s.priority} for s in subjects],
        topics=[{"id": t.id, "subject_id": t.subject_id, "title": t.title, "completed": t.completed, "revision_stage": t.revision_stage} for t in topics],
        exams=[{"id": e.id, "title": e.title, "exam_date": e.exam_date.isoformat(), "notes": e.notes} for e in exams],
        plan_items=[{"id": p.id, "title": p.title, "scheduled_date": p.scheduled_date.isoformat(), "start_time": p.start_time, "duration_minutes": p.duration_minutes, "status": p.status} for p in plan_items],
        study_sessions=[{"id": s.id, "duration_minutes": s.duration_minutes, "pomodoro_cycles": s.pomodoro_cycles, "completed_at": s.completed_at.isoformat()} for s in sessions],
        mood_checkins=[{"id": m.id, "mood_score": m.mood_score, "emotion_label": m.emotion_label, "stress_level": m.stress_level, "note": m.note, "created_at": m.created_at.isoformat()} for m in moods],
        journal_entries=[
            {
                "id": j.id,
                "prompt_type": j.prompt_type,
                "title": decrypt_journal_text(j.encrypted_title) if j.encrypted_title else "",
                "content": decrypt_journal_text(j.encrypted_content),
                "created_at": j.created_at.isoformat(),
            }
            for j in journals
        ],
        encrypted_blobs=[
            {
                "id": b.id,
                "blob_key": b.blob_key,
                "alg": b.alg,
                "nonce_b64": b.nonce_b64,
                "ciphertext_b64": b.ciphertext_b64,
                "updated_at": b.updated_at.isoformat(),
            }
            for b in blobs
        ],
        favorites=[{"id": f.id, "content_type": f.content_type, "content_id": f.content_id} for f in favorites],
        weekly_reflections=[{"id": r.id, "week_start": r.week_start.isoformat(), "wins": r.wins, "challenges": r.challenges, "gratitude_note": r.gratitude_note, "next_week_niyyah": r.next_week_niyyah} for r in reflections],
        badges=[{"badge_key": b.badge_key, "earned_at": b.earned_at.isoformat()} for b in badges],
    )


@router.delete("/account", response_model=DeleteAccountResponse)
def delete_my_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == "admin":
        admin_count = db.query(User).filter(User.role == "admin", User.is_active.is_(True)).count()
        if admin_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete the sole active administrator account.",
            )
    db.delete(user)
    db.commit()
    return DeleteAccountResponse(deleted=True, message="Your account and all personal data have been permanently deleted.")
