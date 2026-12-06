from __future__ import annotations

from datetime import date, datetime, timezone
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import (
    Article,
    ContentTag,
    DailyContentHistory,
    DuaItem,
    HadithItem,
    QuranItem,
    Tag,
)
from app.schemas.content import ArticleOut, DuaItemOut, HadithItemOut, QuranItemOut

FATWA_KEYWORDS = (
    "halal or haram",
    "is it haram",
    "is it halal",
    "fatwa",
    "ruling on",
    "permissible",
    "haram",
    "makruh",
    "fiqh ruling",
    "জায়েজ",
    "হারাম",
    "হালাল",
    "ফতোয়া",
)


def is_fatwa_or_ruling_query(text: str) -> bool:
    lowered = text.lower()
    return any(kw in lowered for kw in FATWA_KEYWORDS)


def _tags_for(db: Session, content_type: str, content_id: str) -> list[str]:
    rows = (
        db.query(Tag.slug)
        .join(ContentTag, ContentTag.tag_id == Tag.id)
        .filter(ContentTag.content_type == content_type, ContentTag.content_id == content_id)
        .all()
    )
    return [r[0] for r in rows]


def serialize_quran(db: Session, item: QuranItem) -> QuranItemOut:
    out = QuranItemOut.model_validate(item)
    out.tags = _tags_for(db, "quran", item.id)
    return out


def serialize_hadith(db: Session, item: HadithItem) -> HadithItemOut:
    out = HadithItemOut.model_validate(item)
    out.tags = _tags_for(db, "hadith", item.id)
    return out


def serialize_dua(db: Session, item: DuaItem) -> DuaItemOut:
    out = DuaItemOut.model_validate(item)
    out.tags = _tags_for(db, "dua", item.id)
    return out


def serialize_article(db: Session, item: Article) -> ArticleOut:
    out = ArticleOut.model_validate(item)
    out.tags = _tags_for(db, "article", item.id)
    return out


def _pick_rotating_item(db: Session, user_id: str | None, content_type: str, model, today: date):
    published = db.query(model).filter(model.status == "published").order_by(model.created_at.asc(), model.id.asc()).all()
    if not published:
        return None

    if not user_id:
        idx = today.toordinal() % len(published)
        return published[idx]

    existing_today = (
        db.query(DailyContentHistory)
        .filter_by(user_id=user_id, content_type=content_type, shown_date=today)
        .first()
    )
    if existing_today:
        match = next((x for x in published if x.id == existing_today.content_id), None)
        if match:
            return match

    # Find current max cycle
    history = (
        db.query(DailyContentHistory)
        .filter_by(user_id=user_id, content_type=content_type)
        .all()
    )
    max_cycle = max((h.cycle_number for h in history), default=1)
    used_in_cycle = {h.content_id for h in history if h.cycle_number == max_cycle}
    candidates = [item for item in published if item.id not in used_in_cycle]

    if not candidates:
        max_cycle += 1
        candidates = published

    chosen = candidates[0]
    db.add(
        DailyContentHistory(
            user_id=user_id,
            content_type=content_type,
            content_id=chosen.id,
            shown_date=today,
            cycle_number=max_cycle,
        )
    )
    db.commit()
    return chosen


def get_daily_bundle(db: Session, user_id: str | None) -> tuple[QuranItem | None, HadithItem | None, DuaItem | None, date]:
    today = datetime.now(timezone.utc).date()
    ayah = _pick_rotating_item(db, user_id, "quran", QuranItem, today)
    hadith = _pick_rotating_item(db, user_id, "hadith", HadithItem, today)
    dua = _pick_rotating_item(db, user_id, "dua", DuaItem, today)
    return ayah, hadith, dua, today


def search_published_library(
    db: Session,
    query: str | None = None,
    tag_slug: str | None = None,
    mood_tag: str | None = None,
):
    def filter_by_tag(model, ctype: str):
        q = db.query(model).filter(model.status == "published")
        if tag_slug:
            q = (
                q.join(ContentTag, (ContentTag.content_id == model.id) & (ContentTag.content_type == ctype))
                .join(Tag, Tag.id == ContentTag.tag_id)
                .filter(Tag.slug == tag_slug)
            )
        return q

    q_str = (query or "").strip()
    quran_q = filter_by_tag(QuranItem, "quran")
    hadith_q = filter_by_tag(HadithItem, "hadith")
    dua_q = filter_by_tag(DuaItem, "dua")
    art_q = filter_by_tag(Article, "article")

    if q_str:
        like = f"%{q_str}%"
        quran_q = quran_q.filter(
            or_(
                QuranItem.reference.ilike(like),
                QuranItem.surah_name_en.ilike(like),
                QuranItem.translation_en.ilike(like),
                QuranItem.translation_bn.ilike(like),
                QuranItem.arabic_text.ilike(like),
            )
        )
        hadith_q = hadith_q.filter(
            or_(
                HadithItem.reference.ilike(like),
                HadithItem.collection.ilike(like),
                HadithItem.narrator.ilike(like),
                HadithItem.translation_en.ilike(like),
                HadithItem.translation_bn.ilike(like),
            )
        )
        dua_q = dua_q.filter(
            or_(
                DuaItem.title_en.ilike(like),
                DuaItem.title_bn.ilike(like),
                DuaItem.translation_en.ilike(like),
                DuaItem.translation_bn.ilike(like),
                DuaItem.reference.ilike(like),
            )
        )
        art_q = art_q.filter(
            or_(
                Article.title_en.ilike(like),
                Article.title_bn.ilike(like),
                Article.summary_en.ilike(like),
                Article.body_en.ilike(like),
            )
        )

    def _by_mood(items):
        if not mood_tag:
            return items
        return [x for x in items if mood_tag in (x.mood_tags or [])]

    return (
        [serialize_quran(db, x) for x in _by_mood(quran_q.all())],
        [serialize_hadith(db, x) for x in _by_mood(hadith_q.all())],
        [serialize_dua(db, x) for x in _by_mood(dua_q.all())],
        [serialize_article(db, x) for x in _by_mood(art_q.all())],
    )


def infer_topic_from_message(text: str) -> str:
    lowered = text.lower()
    if any(k in lowered for k in ("fail", "bad grade", "low mark", "cgpa", "retake", "ব্যর্থ", "খারাপ রেজাল্ট")):
        return "failure_and_retry"
    if any(k in lowered for k in ("procrastinat", "lazy", "focus", "distract", "আলস্য", "মন বসে না")):
        return "hard_work"
    if any(k in lowered for k in ("time", "late", "deadline", "tomorrow", "tonight", "সময়", "কাল পরীক্ষা")):
        return "time_management"
    if any(k in lowered for k in ("anx", "panic", "stress", "fear", "scared", "worry", "overwhelm", "চিন্তা", "ভয়", "টেনশন")):
        return "anxiety_and_worry"
    if any(k in lowered for k in ("parent", "family", "expectation", "মা", "বাবা", "পরিবার")):
        return "parents_and_family"
    if any(k in lowered for k in ("thank", "grateful", "alhamdulillah", "শুকরিয়া")):
        return "gratitude"
    if any(k in lowered for k in ("study", "exam", "memorize", "understand", "পড়া", "পরীক্ষা", "মুখস্থ")):
        return "seeking_knowledge"
    return "tawakkul"


def build_direct_islamic_guidance(topic: str, language: str, hours_until_exam: int | None = None) -> tuple[str, list[str]]:
    """
    Produces short, direct, easy-word, natural Islamic guidance tailored to university students.
    Matches English or Bengali. Never fabricates scripture.
    """
    if language == "bn":
        replies = {
            "anxiety_and_worry": "ভয় পাবেন না। আল্লাহ আপনার সাথে আছেন। এখনই ওযু করে ২ রাকাত সালাতুল হাজত পড়ুন, নিচের দোয়াটি পড়ুন এবং এক সময়ে শুধু একটি ছোট টপিক শুরু করুন।",
            "failure_and_worry": "একটি খারাপ পরীক্ষা আপনার পুরো জীবন ঠিক করে না। চেষ্টা আপনার হাতে, ফলাফল আল্লাহর হাতে। ইস্তিগফার করুন, ভুলগুলো নোট করুন এবং নতুন নিয়তে আবার শুরু করুন।",
            "failure_and_retry": "একটি খারাপ রেজাল্ট আপনার মূল্য কমায় না। প্রচেষ্টা আপনার, আর ফলাফল আল্লাহর হাতে। তাওয়াক্কুল রাখুন, ভুলগুলো দেখুন, এবং আজই নতুন নিয়তে পরের ধাপ শুরু করুন।",
            "hard_work": "অলসতা কাটাতে 'বিসমিল্লাহ' বলে ২৫ মিনিটের একটি ছোট টাইমার দিন। আল্লাহ নিয়মিত অল্প আমলও ভালোবাসেন।",
            "time_management": "সময় কম হলে সব পড়ার চেষ্টা করবেন না। বিসমিল্লাহ বলে শুধু গুরুত্বপূর্ণ প্রশ্ন ও রিভিশন শেষ করুন, বাকিটা আল্লাহর ওপর ছেড়ে দিন।",
            "seeking_knowledge": "পড়ার আগে 'রব্বি যিদনি ইলমা' বলুন। ইখলাস নিয়ে একটানা ২৫ মিনিট পড়ুন, তারপর নামাজ ও হালকা বিশ্রাম নিন।",
            "parents_and_family": "মা-বাবার জন্য দোয়া করুন এবং সুন্দর ব্যবহার রাখুন। আপনার সৎ চেষ্টা আল্লাহ দেখছেন।",
            "gratitude": "আলহামদুলিল্লাহ বলুন। শুকরিয়া মনকে শান্ত করে এবং রিযিক ও বরকত বাড়ায়।",
            "tawakkul": "আপনার কাজ হলো সৎ নিয়তে চেষ্টা করা, আর ফলাফল আল্লাহর হাতে। শান্ত থাকুন এবং এখনই একটি ছোট অধ্যায় শুরু করুন।",
        }
        steps = [
            "ওযু করে ২ মিনিট গভীর শ্বাস নিন এবং 'বিসমিল্লাহ' বলুন।",
            "ফোন দূরে রেখে শুধু ১টি গুরুত্বপূর্ণ টপিক বাছাই করুন।",
            "২৫ মিনিট মনোযোগ দিয়ে পড়ে পরের নামাজের জন্য প্রস্তুত হোন।",
        ]
        return replies.get(topic, replies["tawakkul"]), steps

    urgent_prefix = ""
    if hours_until_exam is not None and hours_until_exam <= 12:
        urgent_prefix = "Your exam is very close, so keep it simple. "

    replies = {
        "anxiety_and_worry": f"{urgent_prefix}Take a breath. Allah sees your effort and does not burden you beyond what you can bear. Make wudu, read the dua below, and study just one small topic right now.",
        "failure_and_retry": "One bad exam does not define you. Your job is honest effort; the result belongs to Allah. Make istighfar, review what went wrong, and start fresh with a clear niyyah.",
        "hard_work": "Beat procrastination by starting small: say Bismillah and do just 25 minutes on one topic. Allah loves steady, sincere effort.",
        "time_management": f"{urgent_prefix}Do not try to read everything. Say Bismillah, focus only on high-priority past questions and key notes, and trust Allah with the rest.",
        "seeking_knowledge": "Before you start, say 'Rabbi zidni ilma' (My Lord, increase me in knowledge). Study for 25 focused minutes with sincerity, then take a short break.",
        "parents_and_family": "Make dua for your parents and keep your heart calm. Do your best honestly — Allah knows how hard you are trying.",
        "gratitude": "Say Alhamdulillah even for small progress today. Gratitude calms the heart and brings barakah to your study time.",
        "tawakkul": f"{urgent_prefix}Do your part with sincere niyyah, and leave the result to Allah. Calm your heart with dhikr and start one small page now.",
    }
    steps = [
        "Make wudu or take 3 slow breaths, and say Bismillah.",
        "Put your phone away and pick just 1 key topic.",
        "Focus for 25 minutes, then pause for prayer or water.",
    ]
    return replies.get(topic, replies["tawakkul"]), steps
