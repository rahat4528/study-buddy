from __future__ import annotations

from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.models import Exam, PlanItem, Subject, Topic
from app.schemas.planner import BlockedWindow, WeeklySummaryOut

SPACED_INTERVALS_DAYS = [1, 3, 7, 14, 30]


def _to_minutes(hhmm: str) -> int:
    hh, mm = hhmm.split(":")
    return int(hh) * 60 + int(mm)


def _to_hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start < b_end and b_start < a_end


def _default_blocked_windows(ramadan_mode: bool) -> list[BlockedWindow]:
    windows = [
        BlockedWindow(label="Fajr", start_time="04:45", end_time="05:30"),
        BlockedWindow(label="Dhuhr", start_time="12:15", end_time="12:45"),
        BlockedWindow(label="Jumuah", start_time="12:15", end_time="13:45", day_of_week=4),
        BlockedWindow(label="Asr", start_time="15:45", end_time="16:15"),
        BlockedWindow(label="Maghrib", start_time="18:00", end_time="18:30"),
        BlockedWindow(label="Isha", start_time="19:30", end_time="20:05"),
    ]
    if ramadan_mode:
        windows.extend([
            BlockedWindow(label="Suhoor", start_time="04:00", end_time="04:45"),
            BlockedWindow(label="Iftar", start_time="18:00", end_time="18:45"),
            BlockedWindow(label="Taraweeh", start_time="20:05", end_time="21:30"),
        ])
    return windows


def generate_weekly_plan(
    db: Session,
    user_id: str,
    week_start: date,
    daily_study_hours: float,
    ramadan_mode: bool,
    blocked_windows: list[BlockedWindow],
) -> list[PlanItem]:
    week_end = week_start + timedelta(days=6)
    (
        db.query(PlanItem)
        .filter(
            PlanItem.user_id == user_id,
            PlanItem.scheduled_date >= week_start,
            PlanItem.scheduled_date <= week_end,
            PlanItem.status == "planned",
        )
        .delete(synchronize_session=False)
    )

    subjects = {s.id: s for s in db.query(Subject).filter_by(user_id=user_id).all()}
    topics = (
        db.query(Topic)
        .join(Subject, Subject.id == Topic.subject_id)
        .filter(Subject.user_id == user_id, Topic.completed.is_(False))
        .all()
    )
    exams = db.query(Exam).filter(Exam.user_id == user_id, Exam.exam_date >= week_start).all()
    soonest_exam_by_subject: dict[str, int] = {}
    for ex in exams:
        if ex.subject_id:
            days = max(1, (ex.exam_date - week_start).days)
            if ex.subject_id not in soonest_exam_by_subject or days < soonest_exam_by_subject[ex.subject_id]:
                soonest_exam_by_subject[ex.subject_id] = days

    def topic_score(t: Topic) -> float:
        days = soonest_exam_by_subject.get(t.subject_id, 30)
        return (t.priority * 2.0) + t.difficulty + (30.0 / days)

    ranked_topics = sorted(topics, key=topic_score, reverse=True)
    if not ranked_topics and subjects:
        ranked_units = [(s.id, None, f"{s.name} — Core Review", False) for s in subjects.values()]
    elif ranked_topics:
        ranked_units = []
        for t in ranked_topics:
            subj_name = subjects[t.subject_id].name if t.subject_id in subjects else "Study"
            is_rev = t.next_revision_date is not None and t.next_revision_date <= week_end
            ranked_units.append((t.subject_id, t.id, f"{subj_name}: {t.title}", is_rev))
    else:
        ranked_units = [(None, None, "Focused Study & Revision Block", False)]

    effective_blocked = blocked_windows if blocked_windows else _default_blocked_windows(ramadan_mode)
    target_minutes_per_day = int(daily_study_hours * 60)
    block_minutes = 45
    day_start_min = 6 * 60 if not ramadan_mode else 5 * 60 + 30
    day_end_min = 22 * 60 if not ramadan_mode else 23 * 60

    created_items: list[PlanItem] = []
    unit_idx = 0

    for day_offset in range(7):
        cur_date = week_start + timedelta(days=day_offset)
        dow = cur_date.weekday()
        day_blocked = [
            (_to_minutes(w.start_time), _to_minutes(w.end_time))
            for w in effective_blocked
            if w.day_of_week is None or w.day_of_week == dow
        ]

        scheduled_today = 0
        cursor = day_start_min
        order_idx = 0

        while scheduled_today + block_minutes <= target_minutes_per_day and cursor + block_minutes <= day_end_min:
            slot_end = cursor + block_minutes
            conflict = next((b for b in day_blocked if _overlaps(cursor, slot_end, b[0], b[1])), None)
            if conflict:
                cursor = max(cursor + 15, conflict[1] + 5)
                continue

            subj_id, topic_id, title, is_rev = ranked_units[unit_idx % len(ranked_units)]
            unit_idx += 1

            ramadan_slot = None
            if ramadan_mode:
                ramadan_slot = "after_fajr" if cursor < 12 * 60 else ("afternoon" if cursor < 18 * 60 else "post_taraweeh")

            item = PlanItem(
                user_id=user_id,
                subject_id=subj_id,
                topic_id=topic_id,
                title=title,
                scheduled_date=cur_date,
                start_time=_to_hhmm(cursor),
                duration_minutes=block_minutes,
                status="planned",
                is_revision=is_rev,
                ramadan_slot=ramadan_slot,
                sort_order=order_idx,
            )
            db.add(item)
            created_items.append(item)
            order_idx += 1
            scheduled_today += block_minutes
            cursor = slot_end + 15

    db.commit()
    for item in created_items:
        db.refresh(item)
    return created_items


def recover_missed_sessions(db: Session, user_id: str, from_date: date) -> list[PlanItem]:
    missed = (
        db.query(PlanItem)
        .filter(PlanItem.user_id == user_id, PlanItem.status == "missed")
        .order_by(PlanItem.scheduled_date.asc(), PlanItem.sort_order.asc())
        .all()
    )
    recovered: list[PlanItem] = []
    for idx, item in enumerate(missed):
        target_day = from_date + timedelta(days=(idx // 2) + 1)
        new_item = PlanItem(
            user_id=user_id,
            subject_id=item.subject_id,
            topic_id=item.topic_id,
            title=f"[Recovery] {item.title}" if not item.title.startswith("[Recovery]") else item.title,
            scheduled_date=target_day,
            start_time="16:30" if idx % 2 == 0 else "20:15",
            duration_minutes=item.duration_minutes,
            status="planned",
            is_revision=True,
            sort_order=idx,
        )
        item.status = "recovered"
        db.add(new_item)
        recovered.append(new_item)
    db.commit()
    for r in recovered:
        db.refresh(r)
    return recovered


def schedule_spaced_revision(db: Session, topic: Topic, mastered_today: bool = True) -> Topic:
    """Advances spaced revision stage (1 -> 3 -> 7 -> 14 -> 30 days)."""
    if mastered_today:
        topic.revision_stage = min(len(SPACED_INTERVALS_DAYS) - 1, topic.revision_stage + 1)
    else:
        topic.revision_stage = 0
    interval = SPACED_INTERVALS_DAYS[topic.revision_stage]
    topic.next_revision_date = date.today() + timedelta(days=interval)
    db.commit()
    db.refresh(topic)
    return topic


def build_weekly_summary(db: Session, user_id: str, week_start: date) -> WeeklySummaryOut:
    week_end = week_start + timedelta(days=6)
    items = (
        db.query(PlanItem)
        .filter(PlanItem.user_id == user_id, PlanItem.scheduled_date >= week_start, PlanItem.scheduled_date <= week_end)
        .all()
    )
    total = len(items)
    completed = sum(1 for i in items if i.status == "completed")
    missed = sum(1 for i in items if i.status == "missed")
    planned_mins = sum(i.duration_minutes for i in items)
    completed_mins = sum(i.duration_minutes for i in items if i.status == "completed")
    rate = round((completed / total) * 100.0, 1) if total > 0 else 0.0

    if total == 0:
        msg = "No sessions scheduled this week yet. Start with one small block and say Bismillah."
    elif rate >= 75:
        msg = "Alhamdulillah — strong consistency this week. Remember to rest well too."
    else:
        msg = "Every sincere step counts. Use missed-session recovery to pick up gently next week."

    return WeeklySummaryOut(
        week_start=week_start,
        total_planned=total,
        completed=completed,
        missed=missed,
        planned_minutes=planned_mins,
        completed_minutes=completed_mins,
        completion_rate=rate,
        gentle_message=msg,
    )
