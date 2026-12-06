from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.core.database import get_db
from app.models import Article, ContentPack, DuaItem, Favorite, HadithItem, QuranItem, Tag, User
from app.schemas.content import (
    ArticleOut,
    ContentPackOut,
    DailyContentResponse,
    DuaItemOut,
    FavoriteCreateRequest,
    FavoriteOut,
    LibraryResponse,
    TagOut,
)
from app.services.content_service import (
    get_daily_bundle,
    search_published_library,
    serialize_article,
    serialize_dua,
    serialize_hadith,
    serialize_quran,
)

router = APIRouter(prefix="/content", tags=["Islamic Content & Library"])


@router.get("/daily", response_model=DailyContentResponse)
def get_daily_content(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    ayah, hadith, dua, today = get_daily_bundle(db, user.id if user else None)
    return DailyContentResponse(
        date=today,
        ayah=serialize_quran(db, ayah) if ayah else None,
        hadith=serialize_hadith(db, hadith) if hadith else None,
        dua=serialize_dua(db, dua) if dua else None,
    )


@router.get("/library", response_model=LibraryResponse)
def get_library(
    q: str | None = Query(default=None, max_length=120),
    tag: str | None = Query(default=None, max_length=64),
    mood: str | None = Query(default=None, max_length=32),
    db: Session = Depends(get_db),
):
    tags = [TagOut.model_validate(t) for t in db.query(Tag).order_by(Tag.name_en.asc()).all()]
    quran_items, hadith_items, dua_items, articles = search_published_library(db, query=q, tag_slug=tag, mood_tag=mood)
    return LibraryResponse(
        tags=tags,
        quran_items=quran_items,
        hadith_items=hadith_items,
        dua_items=dua_items,
        articles=articles,
    )


@router.get("/duas", response_model=list[DuaItemOut])
def get_duas_hub(
    category: str | None = Query(default=None, max_length=64),
    db: Session = Depends(get_db),
):
    q = db.query(DuaItem).filter(DuaItem.status == "published")
    if category:
        q = q.filter(DuaItem.category == category)
    return [serialize_dua(db, d) for d in q.order_by(DuaItem.category.asc()).all()]


@router.get("/articles", response_model=list[ArticleOut])
def get_articles(
    category: str | None = Query(default=None, max_length=64),
    db: Session = Depends(get_db),
):
    q = db.query(Article).filter(Article.status == "published")
    if category:
        q = q.filter(Article.category == category)
    return [serialize_article(db, a) for a in q.all()]


@router.get("/pack/latest", response_model=ContentPackOut)
def get_latest_content_pack(db: Session = Depends(get_db)):
    pack = db.query(ContentPack).filter_by(is_active=True).order_by(ContentPack.version.desc()).first()
    if not pack:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No published content pack available yet")
    return ContentPackOut.model_validate(pack)


@router.get("/favorites", response_model=list[FavoriteOut])
def list_favorites(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Favorite).filter_by(user_id=user.id).order_by(Favorite.created_at.desc()).all()
    return [FavoriteOut.model_validate(r) for r in rows]


@router.post("/favorites", response_model=FavoriteOut, status_code=status.HTTP_201_CREATED)
def add_favorite(
    payload: FavoriteCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    model_map = {"quran": QuranItem, "hadith": HadithItem, "dua": DuaItem, "article": Article}
    target = db.query(model_map[payload.content_type]).filter_by(id=payload.content_id, status="published").first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Published content item not found")

    existing = (
        db.query(Favorite)
        .filter_by(user_id=user.id, content_type=payload.content_type, content_id=payload.content_id)
        .first()
    )
    if existing:
        return FavoriteOut.model_validate(existing)

    fav = Favorite(user_id=user.id, content_type=payload.content_type, content_id=payload.content_id)
    db.add(fav)
    db.commit()
    db.refresh(fav)
    return FavoriteOut.model_validate(fav)


@router.delete("/favorites/{content_type}/{content_id}")
def remove_favorite(
    content_type: str,
    content_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(Favorite)
        .filter_by(user_id=user.id, content_type=content_type, content_id=content_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Favorite not found")
    db.delete(row)
    db.commit()
    return {"deleted": True}
