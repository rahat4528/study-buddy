from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import (
    Article,
    AuditLog,
    ContentTag,
    DuaItem,
    FeatureFlag,
    HadithItem,
    Helpline,
    QuranItem,
    StudySession,
    Tag,
    User,
)
from app.schemas.admin import (
    AdminArticleCreate,
    AdminDuaCreate,
    AdminHadithCreate,
    AdminQuranCreate,
    AggregateAnalyticsOut,
    AuditLogOut,
    FeatureFlagOut,
    FeatureFlagUpdate,
    HelplineCreate,
    ReviewTransitionRequest,
)
from app.schemas.content import ArticleOut, ContentPackOut, DuaItemOut, HadithItemOut, QuranItemOut
from app.schemas.wellbeing import HelplineOut
from app.services.audit_service import record_audit, record_content_review
from app.services.content_pack_service import publish_signed_content_pack
from app.services.content_service import serialize_article, serialize_dua, serialize_hadith, serialize_quran

router = APIRouter(prefix="/admin", tags=["Admin Panel (RBAC)"])

CONTENT_MODELS = {
    "quran": QuranItem,
    "hadith": HadithItem,
    "dua": DuaItem,
    "article": Article,
}


def _attach_tags(db: Session, content_type: str, content_id: str, slugs: list[str]) -> None:
    for slug in slugs:
        tag = db.query(Tag).filter_by(slug=slug).first()
        if tag:
            if not db.query(ContentTag).filter_by(content_type=content_type, content_id=content_id, tag_id=tag.id).first():
                db.add(ContentTag(content_type=content_type, content_id=content_id, tag_id=tag.id))


@router.get("/content/{content_type}")
def list_all_content_for_admin(
    content_type: str,
    status_filter: str | None = Query(default=None),
    _staff: User = Depends(require_roles("admin", "content_editor", "reviewer", "scholar_reviewer", "wellbeing_reviewer")),
    db: Session = Depends(get_db),
):
    model = CONTENT_MODELS.get(content_type)
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown content type")
    q = db.query(model)
    if status_filter:
        q = q.filter(model.status == status_filter)
    rows = q.order_by(model.created_at.desc()).all()
    serializers = {"quran": serialize_quran, "hadith": serialize_hadith, "dua": serialize_dua, "article": serialize_article}
    return [serializers[content_type](db, r) for r in rows]


@router.post("/content/quran", response_model=QuranItemOut, status_code=status.HTTP_201_CREATED)
def create_quran_draft(
    payload: AdminQuranCreate,
    staff: User = Depends(require_roles("admin", "content_editor")),
    db: Session = Depends(get_db),
):
    if db.query(QuranItem).filter_by(surah_number=payload.surah_number, ayah_number=payload.ayah_number).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Quran ayah already exists")
    data = payload.model_dump(exclude={"tags"})
    item = QuranItem(**data, status="draft")
    db.add(item)
    db.flush()
    _attach_tags(db, "quran", item.id, payload.tags)
    record_audit(db, staff, "create_content_draft", "quran", item.id, {"reference": item.reference})
    db.commit()
    db.refresh(item)
    return serialize_quran(db, item)


@router.post("/content/hadith", response_model=HadithItemOut, status_code=status.HTTP_201_CREATED)
def create_hadith_draft(
    payload: AdminHadithCreate,
    staff: User = Depends(require_roles("admin", "content_editor")),
    db: Session = Depends(get_db),
):
    if db.query(HadithItem).filter_by(collection=payload.collection, hadith_number=payload.hadith_number).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Hadith already exists")
    data = payload.model_dump(exclude={"tags"})
    item = HadithItem(**data, status="draft")
    db.add(item)
    db.flush()
    _attach_tags(db, "hadith", item.id, payload.tags)
    record_audit(db, staff, "create_content_draft", "hadith", item.id, {"reference": item.reference})
    db.commit()
    db.refresh(item)
    return serialize_hadith(db, item)


@router.post("/content/dua", response_model=DuaItemOut, status_code=status.HTTP_201_CREATED)
def create_dua_draft(
    payload: AdminDuaCreate,
    staff: User = Depends(require_roles("admin", "content_editor")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude={"tags"})
    item = DuaItem(**data, status="draft")
    db.add(item)
    db.flush()
    _attach_tags(db, "dua", item.id, payload.tags)
    record_audit(db, staff, "create_content_draft", "dua", item.id, {"reference": item.reference})
    db.commit()
    db.refresh(item)
    return serialize_dua(db, item)


@router.post("/content/article", response_model=ArticleOut, status_code=status.HTTP_201_CREATED)
def create_article_draft(
    payload: AdminArticleCreate,
    staff: User = Depends(require_roles("admin", "content_editor")),
    db: Session = Depends(get_db),
):
    if db.query(Article).filter_by(slug=payload.slug).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Article slug already exists")
    data = payload.model_dump(exclude={"tags"})
    item = Article(**data, status="draft")
    db.add(item)
    db.flush()
    _attach_tags(db, "article", item.id, payload.tags)
    record_audit(db, staff, "create_content_draft", "article", item.id, {"slug": item.slug})
    db.commit()
    db.refresh(item)
    return serialize_article(db, item)


@router.post("/content/{content_type}/{content_id}/review")
def transition_content_status(
    content_type: str,
    content_id: str,
    payload: ReviewTransitionRequest,
    staff: User = Depends(require_roles("admin", "reviewer", "scholar_reviewer", "wellbeing_reviewer")),
    db: Session = Depends(get_db),
):
    model = CONTENT_MODELS.get(content_type)
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown content type")

    # Rule 6: Islamic scholar reviews Quran/Hadith/Dua; licensed counselor reviews wellbeing articles
    if content_type in ("quran", "hadith", "dua") and staff.role == "wellbeing_reviewer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Religious content requires a qualified scholar_reviewer or admin.",
        )
    if content_type == "article" and staff.role == "scholar_reviewer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Wellbeing articles require a wellbeing_reviewer or admin.",
        )

    item = db.query(model).filter_by(id=content_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found")

    old_status = item.status
    # Enforce workflow: draft -> reviewed -> published (reviewer/admin may not publish without a verifier)
    valid_transitions = {
        "draft": {"reviewed", "draft"},
        "reviewed": {"published", "draft", "reviewed"},
        "published": {"draft", "reviewed", "published"},
    }
    if payload.to_status not in valid_transitions.get(old_status, set()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid workflow transition from {old_status} to {payload.to_status}. Items must pass through 'reviewed' before 'published'.",
        )

    verifier = payload.verified_by.strip() or staff.email
    item.status = payload.to_status
    item.verified_by = verifier
    item.reviewed_at = datetime.now(timezone.utc)

    record_content_review(db, content_type, content_id, staff, verifier, old_status, payload.to_status, payload.notes)
    record_audit(
        db,
        staff,
        "review_content_transition",
        content_type,
        content_id,
        {"from": old_status, "to": payload.to_status, "verified_by": verifier},
    )
    db.commit()
    return {"id": content_id, "content_type": content_type, "from_status": old_status, "to_status": payload.to_status, "verified_by": verifier}


@router.delete("/content/{content_type}/{content_id}")
def delete_content_item(
    content_type: str,
    content_id: str,
    staff: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    model = CONTENT_MODELS.get(content_type)
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown content type")
    item = db.query(model).filter_by(id=content_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found")
    db.delete(item)
    record_audit(db, staff, "delete_content", content_type, content_id, {})
    db.commit()
    return {"deleted": True}


@router.get("/helplines", response_model=list[HelplineOut])
def admin_list_helplines(
    _staff: User = Depends(require_roles("admin", "reviewer", "scholar_reviewer", "wellbeing_reviewer")),
    db: Session = Depends(get_db),
):
    return [HelplineOut.model_validate(h) for h in db.query(Helpline).order_by(Helpline.country_code.asc()).all()]


@router.post("/helplines", response_model=HelplineOut, status_code=status.HTTP_201_CREATED)
def admin_create_helpline(
    payload: HelplineCreate,
    staff: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump()
    data["country_code"] = data["country_code"].upper()
    row = Helpline(**data)
    db.add(row)
    db.flush()
    record_audit(db, staff, "create_helpline", "helpline", row.id, {"country_code": row.country_code, "name": row.name})
    db.commit()
    db.refresh(row)
    return HelplineOut.model_validate(row)


@router.patch("/helplines/{helpline_id}", response_model=HelplineOut)
def admin_update_helpline(
    helpline_id: str,
    payload: HelplineCreate,
    staff: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    row = db.query(Helpline).filter_by(id=helpline_id).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Helpline not found")
    for k, v in payload.model_dump().items():
        setattr(row, k, v.upper() if k == "country_code" else v)
    record_audit(db, staff, "update_helpline", "helpline", row.id, {"name": row.name})
    db.commit()
    db.refresh(row)
    return HelplineOut.model_validate(row)


@router.delete("/helplines/{helpline_id}")
def admin_delete_helpline(
    helpline_id: str,
    staff: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    row = db.query(Helpline).filter_by(id=helpline_id).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Helpline not found")
    db.delete(row)
    record_audit(db, staff, "delete_helpline", "helpline", helpline_id, {})
    db.commit()
    return {"deleted": True}


@router.get("/feature-flags", response_model=list[FeatureFlagOut])
def list_feature_flags(
    _staff: User = Depends(require_roles("admin", "content_editor", "reviewer", "scholar_reviewer", "wellbeing_reviewer")),
    db: Session = Depends(get_db),
):
    return [FeatureFlagOut.model_validate(f) for f in db.query(FeatureFlag).order_by(FeatureFlag.key.asc()).all()]


@router.patch("/feature-flags/{key}", response_model=FeatureFlagOut)
def update_feature_flag(
    key: str,
    payload: FeatureFlagUpdate,
    staff: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    flag = db.query(FeatureFlag).filter_by(key=key).first()
    if not flag:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feature flag not found")
    flag.enabled = payload.enabled
    if payload.description is not None:
        flag.description = payload.description
    flag.updated_by = staff.id
    record_audit(db, staff, "toggle_feature_flag", "feature_flag", flag.key, {"enabled": flag.enabled})
    db.commit()
    db.refresh(flag)
    return FeatureFlagOut.model_validate(flag)


@router.post("/content-packs/publish", response_model=ContentPackOut, status_code=status.HTTP_201_CREATED)
def admin_publish_content_pack(
    staff: User = Depends(require_roles("admin", "reviewer", "scholar_reviewer")),
    db: Session = Depends(get_db),
):
    pack = publish_signed_content_pack(db, published_by=staff.email)
    record_audit(
        db,
        staff,
        "publish_content_pack",
        "content_pack",
        pack.id,
        {"version": pack.version, "sha256_checksum": pack.sha256_checksum},
    )
    db.commit()
    return ContentPackOut.model_validate(pack)


@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    _staff: User = Depends(require_roles("admin", "reviewer", "scholar_reviewer", "wellbeing_reviewer")),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [AuditLogOut.model_validate(r) for r in rows]


@router.get("/analytics", response_model=AggregateAnalyticsOut)
def get_aggregate_analytics(
    _staff: User = Depends(require_roles("admin", "content_editor", "reviewer", "scholar_reviewer", "wellbeing_reviewer")),
    db: Session = Depends(get_db),
):
    """Anonymous aggregate counts only. Zero individual journal or mood records."""
    total_users = db.query(User).count()
    total_sessions = db.query(StudySession).count()
    total_minutes = db.query(func.coalesce(func.sum(StudySession.duration_minutes), 0)).scalar() or 0

    pub_q = db.query(QuranItem).filter_by(status="published").count()
    pub_h = db.query(HadithItem).filter_by(status="published").count()
    pub_d = db.query(DuaItem).filter_by(status="published").count()
    pub_a = db.query(Article).filter_by(status="published").count()

    pending = (
        db.query(QuranItem).filter(QuranItem.status != "published").count()
        + db.query(HadithItem).filter(HadithItem.status != "published").count()
        + db.query(DuaItem).filter(DuaItem.status != "published").count()
        + db.query(Article).filter(Article.status != "published").count()
    )

    topic_rows = (
        db.query(Tag.name_en, func.count(ContentTag.id))
        .outerjoin(ContentTag, ContentTag.tag_id == Tag.id)
        .group_by(Tag.id, Tag.name_en)
        .order_by(func.count(ContentTag.id).desc())
        .limit(8)
        .all()
    )

    return AggregateAnalyticsOut(
        total_users=total_users,
        total_study_sessions=total_sessions,
        total_study_minutes=int(total_minutes),
        published_quran=pub_q,
        published_hadith=pub_h,
        published_duas=pub_d,
        published_articles=pub_a,
        pending_review_count=pending,
        popular_topics=[{"topic": name, "item_count": count} for name, count in topic_rows],
    )
