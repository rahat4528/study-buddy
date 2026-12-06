from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session

from app.models import AuditLog, ContentReview, User


def record_audit(
    db: Session,
    actor: User | None,
    action: str,
    target_type: str,
    target_id: str,
    details: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_id=actor.id if actor else None,
            actor_email=actor.email if actor else "system",
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details or {},
        )
    )


def record_content_review(
    db: Session,
    content_type: str,
    content_id: str,
    reviewer: User,
    reviewer_name: str,
    from_status: str,
    to_status: str,
    notes: str = "",
) -> None:
    db.add(
        ContentReview(
            content_type=content_type,
            content_id=content_id,
            reviewer_id=reviewer.id,
            reviewer_name=reviewer_name,
            reviewer_role=reviewer.role,
            from_status=from_status,
            to_status=to_status,
            notes=notes,
        )
    )
