from __future__ import annotations

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.models import StudySession, UserBadge, WeeklyReflection


def compute_streaks_and_award_badges(db: Session, user_id: str) -> tuple[int, int, list[str]]:
    sessions = (
        db.query(StudySession)
        .filter(StudySession.user_id == user_id)
        .order_by(StudySession.completed_at.asc())
        .all()
    )
    days = sorted({s.completed_at.date() for s in sessions})

    longest = 0
    current = 0
    if days:
        run = 1
        longest = 1
        for i in range(1, len(days)):
            if (days[i] - days[i - 1]).days == 1:
                run += 1
                longest = max(longest, run)
            else:
                run = 1

        today = datetime.now(timezone.utc).date()
        if days[-1] in (today, today - timedelta(days=1)):
            current = 1
            for i in range(len(days) - 1, 0, -1):
                if (days[i] - days[i - 1]).days == 1:
                    current += 1
                else:
                    break

    total_minutes = sum(s.duration_minutes for s in sessions)
    has_reflection = db.query(WeeklyReflection).filter_by(user_id=user_id).first() is not None
    has_fajr_session = any(s.completed_at.hour < 8 for s in sessions)

    earned_keys = {b.badge_key for b in db.query(UserBadge).filter_by(user_id=user_id).all()}
    candidates: list[str] = []
    if len(sessions) >= 1:
        candidates.append("first_step")
    if longest >= 3:
        candidates.append("steady_seeker_3d")
    if longest >= 7:
        candidates.append("consistent_believer_7d")
    if total_minutes >= 300:
        candidates.append("five_hour_scholar")
    if has_fajr_session:
        candidates.append("early_barakah")
    if has_reflection:
        candidates.append("weekly_reflector")

    added = False
    for key in candidates:
        if key not in earned_keys:
            db.add(UserBadge(user_id=user_id, badge_key=key))
            earned_keys.add(key)
            added = True
    if added:
        db.commit()

    return current, longest, sorted(earned_keys)


def gentle_streak_message(current_streak: int, today_minutes: int) -> str:
    if today_minutes > 0 and current_streak >= 3:
        return f"MashAllah! {current_streak} steady days. Keep your pace calm and sincere."
    if today_minutes > 0:
        return "Alhamdulillah, you showed up today. Even short sincere study brings barakah."
    return "A fresh day is a mercy from Allah. Begin with 25 calm minutes whenever you are ready."
