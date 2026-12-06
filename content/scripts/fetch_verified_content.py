#!/usr/bin/env python3
"""
Fetches verified Quran (Tanzil Uthmani via AlQuran Cloud) and Hadith
(Sahih al-Bukhari & Sahih Muslim via fawazahmed0/hadith-api), enforces
explicit numbering systems + Sunnah.com book:hadith references, uses strictly
accurate general Dua labels, and writes SHA-256 source checksums to
content/checksums.json.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
SEED_DIR = ROOT_DIR / "content" / "seed"
CHECKSUMS_FILE = ROOT_DIR / "content" / "checksums.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
}

TAGS: list[dict[str, str]] = [
    {"slug": "patience", "name_en": "Patience (Sabr)", "name_bn": "ধৈর্য (সবর)", "name_ar": "الصبر", "name_ur": "صبر"},
    {"slug": "tawakkul", "name_en": "Reliance on Allah (Tawakkul)", "name_bn": "আল্লাহর উপর ভরসা (তাওয়াক্কুল)", "name_ar": "التوكل على الله", "name_ur": "توکل علی اللہ"},
    {"slug": "hope_and_ease", "name_en": "Hope and Ease", "name_bn": "আশা ও স্বস্তি", "name_ar": "الأمل واليسر", "name_ur": "امید اور آسانی"},
    {"slug": "seeking_knowledge", "name_en": "Seeking Knowledge", "name_bn": "জ্ঞান অন্বেষণ", "name_ar": "طلب العلم", "name_ur": "علم کی جستجو"},
    {"slug": "gratitude", "name_en": "Gratitude (Shukr)", "name_bn": "কৃতজ্ঞতা (শুকর)", "name_ar": "الشكر", "name_ur": "شکر"},
    {"slug": "anxiety_and_worry", "name_en": "Anxiety and Worry", "name_bn": "উদ্বেগ ও দুশ্চিন্তা", "name_ar": "القلق والهم", "name_ur": "پریشانی اور فکر"},
    {"slug": "hard_work", "name_en": "Hard Work and Consistency", "name_bn": "পরিশ্রম ও ধারাবাহিকতা", "name_ar": "الاجتهاد والمواظبة", "name_ur": "محنت اور استقامت"},
    {"slug": "time_management", "name_en": "Time Management", "name_bn": "সময়ের সদ্ব্যবহার", "name_ar": "تنظيم الوقت", "name_ur": "وقت کی پابندی"},
    {"slug": "failure_and_retry", "name_en": "Failure and Trying Again", "name_bn": "ব্যর্থতা ও নতুন চেষ্টা", "name_ar": "المحاولة بعد الإخفاق", "name_ur": "ناکامی کے بعد دوبارہ کوشش"},
    {"slug": "parents_and_family", "name_en": "Parents and Family", "name_bn": "মা-বাবা ও পরিবার", "name_ar": "الوالدان والأسرة", "name_ur": "والدین اور خاندان"},
    {"slug": "sincerity", "name_en": "Sincerity (Ikhlas)", "name_bn": "ইখলাস (নিষ্ঠা)", "name_ar": "الإخلاص", "name_ur": "اخلاص"},
]

QURAN_SPECS: list[dict[str, Any]] = [
    {"surah": 94, "ayah": 5, "tags": ["hope_and_ease", "patience", "anxiety_and_worry"]},
    {"surah": 94, "ayah": 6, "tags": ["hope_and_ease", "patience", "failure_and_retry"]},
    {"surah": 2, "ayah": 286, "tags": ["anxiety_and_worry", "hope_and_ease", "tawakkul"]},
    {"surah": 20, "ayah": 25, "tags": ["anxiety_and_worry", "seeking_knowledge", "hope_and_ease"]},
    {"surah": 20, "ayah": 26, "tags": ["hope_and_ease", "seeking_knowledge"]},
    {"surah": 20, "ayah": 27, "tags": ["seeking_knowledge", "anxiety_and_worry"]},
    {"surah": 20, "ayah": 28, "tags": ["seeking_knowledge"]},
    {"surah": 20, "ayah": 114, "tags": ["seeking_knowledge", "hard_work"]},
    {"surah": 13, "ayah": 28, "tags": ["anxiety_and_worry", "tawakkul", "hope_and_ease"]},
    {"surah": 65, "ayah": 3, "tags": ["tawakkul", "hope_and_ease"]},
    {"surah": 2, "ayah": 153, "tags": ["patience", "tawakkul"]},
    {"surah": 14, "ayah": 7, "tags": ["gratitude"]},
    {"surah": 53, "ayah": 39, "tags": ["hard_work", "failure_and_retry"]},
    {"surah": 103, "ayah": 1, "tags": ["time_management"]},
    {"surah": 103, "ayah": 2, "tags": ["time_management"]},
    {"surah": 103, "ayah": 3, "tags": ["time_management", "patience"]},
    {"surah": 39, "ayah": 53, "tags": ["hope_and_ease", "failure_and_retry"]},
    {"surah": 17, "ayah": 23, "tags": ["parents_and_family"]},
    {"surah": 17, "ayah": 24, "tags": ["parents_and_family", "gratitude"]},
    {"surah": 98, "ayah": 5, "tags": ["sincerity"]},
    {"surah": 18, "ayah": 10, "tags": ["hope_and_ease", "seeking_knowledge", "tawakkul"]},
    {"surah": 2, "ayah": 201, "tags": ["gratitude", "hope_and_ease"]},
    {"surah": 27, "ayah": 19, "tags": ["gratitude", "parents_and_family"]},
    {"surah": 9, "ayah": 129, "tags": ["tawakkul", "anxiety_and_worry"]},
]

# Strictly Sahih al-Bukhari (Fath al-Bari) and Sahih Muslim (Muhammad Fu'ad Abd al-Baqi) ONLY.
HADITH_SPECS: list[dict[str, Any]] = [
    {"collection": "Sahih al-Bukhari", "api_key": "bukhari", "canonical_number": "1", "numbering_system": "Fath al-Bari", "tags": ["sincerity", "seeking_knowledge"]},
    {"collection": "Sahih Muslim", "api_key": "muslim", "canonical_number": "1907", "numbering_system": "Muhammad Fu'ad Abd al-Baqi", "tags": ["sincerity"]},
    {"collection": "Sahih al-Bukhari", "api_key": "bukhari", "canonical_number": "6412", "numbering_system": "Fath al-Bari", "tags": ["time_management", "gratitude"]},
    {"collection": "Sahih Muslim", "api_key": "muslim", "canonical_number": "2664", "numbering_system": "Muhammad Fu'ad Abd al-Baqi", "tags": ["hard_work", "tawakkul", "failure_and_retry"]},
    {"collection": "Sahih Muslim", "api_key": "muslim", "canonical_number": "2699", "numbering_system": "Muhammad Fu'ad Abd al-Baqi", "tags": ["seeking_knowledge", "hope_and_ease"]},
    {"collection": "Sahih Muslim", "api_key": "muslim", "canonical_number": "2999", "numbering_system": "Muhammad Fu'ad Abd al-Baqi", "tags": ["patience", "gratitude", "failure_and_retry"]},
    {"collection": "Sahih al-Bukhari", "api_key": "bukhari", "canonical_number": "6464", "numbering_system": "Fath al-Bari", "tags": ["hard_work", "time_management"]},
    {"collection": "Sahih Muslim", "api_key": "muslim", "canonical_number": "2573", "numbering_system": "Muhammad Fu'ad Abd al-Baqi", "tags": ["anxiety_and_worry", "patience"]},
    {"collection": "Sahih al-Bukhari", "api_key": "bukhari", "canonical_number": "71", "numbering_system": "Fath al-Bari", "tags": ["seeking_knowledge"]},
    {"collection": "Sahih al-Bukhari", "api_key": "bukhari", "canonical_number": "5971", "numbering_system": "Fath al-Bari", "tags": ["parents_and_family"]},
    {"collection": "Sahih Muslim", "api_key": "muslim", "canonical_number": "2548", "numbering_system": "Muhammad Fu'ad Abd al-Baqi", "tags": ["parents_and_family"]},
    {"collection": "Sahih al-Bukhari", "api_key": "bukhari", "canonical_number": "6369", "numbering_system": "Fath al-Bari", "tags": ["anxiety_and_worry", "tawakkul"]},
]


def sha256_text(parts: list[str]) -> str:
    joined = "\u241F".join(p.strip() for p in parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def fetch_json(url: str, retries: int = 3) -> dict[str, Any]:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def fetch_quran_items() -> tuple[list[dict[str, Any]], dict[tuple[int, int], dict[str, Any]]]:
    items: list[dict[str, Any]] = []
    by_ref: dict[tuple[int, int], dict[str, Any]] = {}
    editions = "quran-uthmani,en.sahih,bn.bengali,ur.jalandhry"
    now_iso = datetime.now(timezone.utc).isoformat()

    for spec in QURAN_SPECS:
        surah = spec["surah"]
        ayah = spec["ayah"]
        url = f"https://api.alquran.cloud/v1/ayah/{surah}:{ayah}/editions/{editions}"
        payload = fetch_json(url)
        data = {entry["edition"]["identifier"]: entry for entry in payload["data"]}

        uthmani = data["quran-uthmani"]
        surah_info = uthmani["surah"]
        arabic = uthmani["text"].strip()
        tr_en = data["en.sahih"]["text"].strip()
        tr_bn = data["bn.bengali"]["text"].strip()
        tr_ur = data["ur.jalandhry"]["text"].strip()
        ref = f"Quran {surah}:{ayah}"

        record = {
            "surah_number": surah,
            "ayah_number": ayah,
            "surah_name_en": surah_info["englishName"],
            "surah_name_ar": surah_info["name"],
            "reference": ref,
            "arabic_text": arabic,
            "translation_en": tr_en,
            "translation_bn": tr_bn,
            "translation_ur": tr_ur,
            "translator_en": "Saheeh International",
            "translator_bn": "Muhiuddin Khan",
            "translator_ur": "Fateh Muhammad Jalandhry",
            "tags": spec["tags"],
            "source_name": "Tanzil Project (Uthmani) via AlQuran Cloud",
            "source_license": "CC BY 3.0 (https://tanzil.net/docs/text_license)",
            "source_url": f"https://tanzil.net/#{surah}:{ayah}",
            "source_checksum": sha256_text([ref, arabic, tr_en, tr_bn, tr_ur]),
            "status": "published",
            "verified_by": "PENDING_SCHOLAR_FINAL_REVIEW (Automated Source Verification)",
            "reviewed_at": now_iso,
        }
        items.append(record)
        by_ref[(surah, ayah)] = record
        print(f"Fetched Quran {surah}:{ayah}")
    return items, by_ref


def extract_narrator(english_text: str) -> str:
    patterns = [
        r"^Narrated\s+([^:]{2,80}):",
        r"^It has been narrated on the authority of\s+([^:]{2,80}?)\s+that",
        r"^([A-Z][^:\.]{2,60})\s+reported(?:\s+that|\s+Allah's|\s+on the authority)",
    ]
    for pat in patterns:
        match = re.search(pat, english_text.strip())
        if match:
            return match.group(1).strip().strip("`'")
    return "See Arabic/English chain in verified source text"


def fetch_hadith_items() -> tuple[list[dict[str, Any]], dict[tuple[str, str], dict[str, Any]]]:
    items: list[dict[str, Any]] = []
    by_ref: dict[tuple[str, str], dict[str, Any]] = {}
    now_iso = datetime.now(timezone.utc).isoformat()

    cache: dict[str, dict[str, Any]] = {}
    for api_key in ("bukhari", "muslim"):
        for lang_prefix in ("ara", "eng", "ben", "urd"):
            edition = f"{lang_prefix}-{api_key}"
            cdn_url = f"https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/{edition}.min.json"
            raw_url = f"https://raw.githubusercontent.com/fawazahmed0/hadith-api/1/editions/{edition}.min.json"
            print(f"Downloading verified edition {edition}...")
            try:
                cache[edition] = fetch_json(cdn_url)
            except Exception:  # noqa: BLE001
                cache[edition] = fetch_json(raw_url)
            time.sleep(0.5)

    def find_hadith(edition: str, canonical: str, api_key: str) -> dict[str, Any]:
        hadiths = cache[edition]["hadiths"]
        if api_key == "bukhari":
            for h in hadiths:
                if str(h.get("hadithnumber", "")).split(".")[0] == canonical:
                    return h
        else:
            for h in hadiths:
                an = str(h.get("arabicnumber", ""))
                if an == canonical or an == f"{canonical}.01":
                    return h
            for h in hadiths:
                an = str(h.get("arabicnumber", ""))
                if an.split(".")[0] == canonical:
                    return h
        raise KeyError(f"Hadith {canonical} not found in {edition}")

    for spec in HADITH_SPECS:
        api_key = spec["api_key"]
        canonical = spec["canonical_number"]
        collection = spec["collection"]
        numbering_system = spec["numbering_system"]

        h_ara = find_hadith(f"ara-{api_key}", canonical, api_key)
        h_eng = find_hadith(f"eng-{api_key}", canonical, api_key)
        h_ben = find_hadith(f"ben-{api_key}", canonical, api_key)
        h_urd = find_hadith(f"urd-{api_key}", canonical, api_key)

        ref_meta = h_eng.get("reference") or {}
        book_num = int(ref_meta.get("book") or 1)
        hadith_in_book = int(ref_meta.get("hadith") or 1)
        sections = cache[f"eng-{api_key}"].get("metadata", {}).get("sections", {})
        book_name = sections.get(str(book_num)) or f"Book {book_num}"

        sunnah_ref = f"sunnah.com/{api_key}:{canonical} (Book {book_num}, Hadith {hadith_in_book})"
        reference = f"{collection} {canonical} ({numbering_system})"
        arabic = h_ara["text"].strip()
        tr_en = h_eng["text"].strip()
        tr_bn = h_ben["text"].strip()
        tr_ur = h_urd["text"].strip()
        narrator = extract_narrator(tr_en)

        record = {
            "collection": collection,
            "book_number": book_num,
            "book_name": book_name,
            "hadith_number": canonical,
            "numbering_system": numbering_system,
            "sunnah_reference": sunnah_ref,
            "reference": reference,
            "narrator": narrator,
            "arabic_text": arabic,
            "translation_en": tr_en,
            "translation_bn": tr_bn,
            "translation_ur": tr_ur,
            "translator_en": "Dr. M. Muhsin Khan" if api_key == "bukhari" else "Abdul Hamid Siddiqui",
            "translator_bn": "Islamic Foundation Bangladesh",
            "translator_ur": "fawazahmed0/hadith-api Urdu Edition",
            "tags": spec["tags"],
            "source_name": "fawazahmed0/hadith-api (Sunnah.com aligned)",
            "source_license": "The Unlicense (https://github.com/fawazahmed0/hadith-api)",
            "source_url": f"https://sunnah.com/{api_key}:{canonical}",
            "source_checksum": sha256_text([collection, canonical, arabic, tr_en, tr_bn, tr_ur]),
            "status": "published",
            "verified_by": "PENDING_SCHOLAR_FINAL_REVIEW (Automated Source Verification)",
            "reviewed_at": now_iso,
        }
        items.append(record)
        by_ref[(collection, canonical)] = record
        print(f"Matched {reference} | {sunnah_ref}")
    return items, by_ref


def build_dua_items(
    quran_by_ref: dict[tuple[int, int], dict[str, Any]],
    hadith_by_ref: dict[tuple[str, str], dict[str, Any]],
) -> list[dict[str, Any]]:
    now_iso = datetime.now(timezone.utc).isoformat()

    def from_quran(
        surah: int,
        ayah: int,
        category: str,
        title_en: str,
        title_bn: str,
        transliteration: str,
        tags: list[str],
    ) -> dict[str, Any]:
        q = quran_by_ref[(surah, ayah)]
        return {
            "category": category,
            "title_en": title_en,
            "title_bn": title_bn,
            "arabic_text": q["arabic_text"],
            "transliteration": transliteration,
            "translation_en": q["translation_en"],
            "translation_bn": q["translation_bn"],
            "translation_ur": q["translation_ur"],
            "translator_en": q["translator_en"],
            "reference": q["reference"],
            "source_name": q["source_name"],
            "source_license": q["source_license"],
            "source_checksum": sha256_text([category, q["reference"], q["arabic_text"], q["translation_en"]]),
            "audio_url": None,  # Rule 8: no unverified audio bundled
            "tags": tags,
            "status": "published",
            "verified_by": "PENDING_SCHOLAR_FINAL_REVIEW (Automated Source Verification)",
            "reviewed_at": now_iso,
        }

    bukhari_6369 = hadith_by_ref[("Sahih al-Bukhari", "6369")]

    # Rule 3: Strictly accurate general labels only (never "for exams" or "for results")
    return [
        from_quran(
            18,
            10,
            "before_beginning_work",
            "Dua for Mercy and Right Guidance Before Beginning Work",
            "কাজ শুরুর আগে রহমত ও সঠিক পথের দোয়া",
            "Rabbana atina min ladunka rahmatan wa hayyi' lana min amrina rashada.",
            ["seeking_knowledge", "hope_and_ease", "tawakkul"],
        ),
        from_quran(
            20,
            114,
            "for_increase_in_knowledge",
            "Dua for Increase in Knowledge",
            "জ্ঞান বৃদ্ধির দোয়া",
            "Rabbi zidni 'ilma.",
            ["seeking_knowledge"],
        ),
        from_quran(
            20,
            25,
            "for_ease_in_difficulty",
            "Dua of Prophet Musa (AS) for Ease in Difficulty (20:25)",
            "কঠিন কাজে সহজতার দোয়া (২০:২৫)",
            "Rabbi ishrah li sadri.",
            ["anxiety_and_worry", "hope_and_ease"],
        ),
        from_quran(
            20,
            26,
            "for_ease_in_difficulty",
            "Dua for Making One's Task Easy (20:26)",
            "কাজ সহজ করে দেওয়ার দোয়া (২০:২৬)",
            "Wa yassir li amri.",
            ["hope_and_ease", "seeking_knowledge"],
        ),
        from_quran(
            2,
            286,
            "for_reliance_on_allah",
            "Dua for Relief from Heavy Burdens and Pardon",
            "ভারী বোঝা লাঘব ও ক্ষমার দোয়া",
            "Rabbana la tu'akhidhna in nasina aw akhta'na...",
            ["tawakkul", "anxiety_and_worry", "failure_and_retry"],
        ),
        {
            "category": "for_anxiety_and_worry",
            "title_en": "Prophetic Dua Seeking Refuge from Anxiety and Grief",
            "title_bn": "উদ্বেগ ও দুশ্চিন্তা থেকে আশ্রয় চাওয়ার দোয়া",
            "arabic_text": bukhari_6369["arabic_text"],
            "transliteration": "Allahumma inni a'udhu bika minal-hammi wal-hazani wal-'ajzi wal-kasal...",
            "translation_en": bukhari_6369["translation_en"],
            "translation_bn": bukhari_6369["translation_bn"],
            "translation_ur": bukhari_6369["translation_ur"],
            "translator_en": bukhari_6369["translator_en"],
            "reference": bukhari_6369["reference"],
            "source_name": bukhari_6369["source_name"],
            "source_license": bukhari_6369["source_license"],
            "source_checksum": sha256_text(["for_anxiety_and_worry", bukhari_6369["reference"], bukhari_6369["arabic_text"], bukhari_6369["translation_en"]]),
            "audio_url": None,
            "tags": ["anxiety_and_worry", "tawakkul"],
            "status": "published",
            "verified_by": "PENDING_SCHOLAR_FINAL_REVIEW (Automated Source Verification)",
            "reviewed_at": now_iso,
        },
        from_quran(
            9,
            129,
            "for_reliance_on_allah",
            "Sufficiency and Reliance Upon Allah (Hasbunallahu)",
            "আল্লাহর উপর পূর্ণ তাওয়াক্কুলের দোয়া",
            "HasbiyaAllahu la ilaha illa Huwa, 'alayhi tawakkaltu wa Huwa Rabbul-'arshil-'azim.",
            ["tawakkul", "anxiety_and_worry"],
        ),
    ]


def build_articles() -> list[dict[str, Any]]:
    now_iso = datetime.now(timezone.utc).isoformat()
    raw = [
        {
            "slug": "protect-your-sleep-before-exams",
            "category": "sleep",
            "title_en": "Protecting Your Sleep During Exam Season",
            "title_bn": "পরীক্ষার সময় ঘুমের সঠিক যত্ন",
            "summary_en": "Why 7-8 hours of sleep strengthens memory consolidation better than all-night cramming.",
            "body_en": "Pulling an all-nighter feels productive in the moment, but your brain moves new concepts from short-term working memory into long-term recall during deep and REM sleep. Aim for a steady sleep window after Isha and consider a brief 20-minute Qaylulah (midday rest) after Dhuhr when schedules allow. Keep screens away 30 minutes before bed and finish the night calmly.",
            "body_bn": "রাত জেগে পড়া সাময়িকভাবে কার্যকর মনে হলেও গভীর ঘুমের সময়ই মস্তিষ্ক নতুন তথ্য দীর্ঘমেয়াদী স্মৃতিতে সংরক্ষণ করে। ইশার পর নিয়মিত ঘুমানোর চেষ্টা করুন এবং সম্ভব হলে যোহরের পর ২০ মিনিটের বিশ্রাম নিন।",
            "read_time_minutes": 3,
            "tags": ["time_management", "hard_work"],
        },
        {
            "slug": "fueling-your-brain-nutrition",
            "category": "nutrition",
            "title_en": "Simple Exam-Day Nutrition & Hydration",
            "title_bn": "পরীক্ষার দিনে সহজ পুষ্টি ও পানিশূন্যতা রোধ",
            "summary_en": "Steady energy foods that prevent mid-exam crashes—plus tips for fasting students in Ramadan.",
            "body_en": "Heavy sugary snacks cause a rapid energy spike followed by brain fog. Choose complex carbohydrates (oats, whole-grain toast, rice with lentils), protein (eggs, yogurt, nuts), dates, and plenty of water. If fasting during Ramadan, prioritize slow-digesting protein and hydration at Suhoor and schedule demanding problem-solving during morning hours.",
            "body_bn": "অতিরিক্ত চিনিযুক্ত খাবারের বদলে ওটস, ডাল, ডিম, বাদাম, খেজুর ও পর্যাপ্ত পানি বেছে নিন। রমজানে রোজা রাখলে সেহরিতে ধীরে হজম হয় এমন খাবার ও পর্যাপ্ত পানি নিন।",
            "read_time_minutes": 3,
            "tags": ["hard_work", "gratitude"],
        },
        {
            "slug": "movement-and-walking-for-focus",
            "category": "exercise",
            "title_en": "Short Walks & Movement to Reset Exam Stress",
            "title_bn": "মানসিক চাপ কমাতে হাঁটা ও হালকা ব্যায়াম",
            "summary_en": "How a 15-minute brisk walk between study blocks lowers cortisol and sharpens recall.",
            "body_en": "Sitting over notes for 6 hours straight lowers focus and raises physical tension. Between two 45-minute study blocks, stand up, stretch your shoulders, make wudu, or take a brisk 15-minute walk outside without your phone. Physical movement clears stress hormones and helps you return to your desk calmer.",
            "body_bn": "টানা দীর্ঘ সময় বসে থাকলে মনোযোগ কমে যায়। দুটি পড়াশোনার সেশনের মাঝে ১৫ মিনিট হাঁটুন, স্ট্রেচিং করুন বা অযু করে আসুন।",
            "read_time_minutes": 2,
            "tags": ["anxiety_and_worry", "hard_work"],
        },
        {
            "slug": "overcoming-procrastination-bismillah",
            "category": "procrastination",
            "title_en": "Overcoming Procrastination One Small Step at a Time",
            "title_bn": "আলস্য কাটিয়ে ছোট পদক্ষেপে পড়া শুরু করা",
            "summary_en": "Breaking perfectionism and starting with 10 calm minutes after saying Bismillah.",
            "body_en": "Procrastination during exam season is usually fear of a huge syllabus, not laziness. Shrink the starting line: pick one tiny sub-topic, say Bismillah, and commit to just 10 minutes on the timer. Momentum follows action, and steady sincere steps are beloved to Allah.",
            "body_bn": "পরীক্ষার সময় আলস্যের মূল কারণ প্রায়ই বিশাল সিলেবাস নিয়ে ভয়। সিলেবাসকে ছোট অংশে ভাগ করুন, বিসমিল্লাহ বলুন এবং মাত্র ১০ মিনিটের জন্য শুরু করুন।",
            "read_time_minutes": 3,
            "tags": ["hard_work", "sincerity"],
        },
        {
            "slug": "avoiding-comparison-with-peers",
            "category": "comparison",
            "title_en": "Letting Go of Comparing Yourself to Classmates",
            "title_bn": "সহপাঠীদের সাথে তুলনা করা বন্ধ করার উপায়",
            "summary_en": "Focusing on your own sincere effort and Allah's unique plan for your path.",
            "body_en": "Hearing how many chapters someone else finished outside the library easily sparks panic. Everyone learns at a different pace and carries different responsibilities. Focus on your own plan, keep your niyyah sincere, and ask Allah for barakah in your own hours.",
            "body_bn": "অন্যরা কত অধ্যায় শেষ করেছে তা নিয়ে চিন্তা করলে অহেতুক চাপ বাড়ে। নিজের পরিকল্পনা ও সময়ের বরকতের দিকে মনোযোগ দিন।",
            "read_time_minutes": 3,
            "tags": ["tawakkul", "sincerity", "gratitude"],
        },
        {
            "slug": "handling-a-bad-result-with-tawakkul",
            "category": "bad_result",
            "title_en": "Handling a Disappointing Result with Faith & Resilience",
            "title_bn": "খারাপ ফলাফল ধৈর্য ও তাওয়াক্কুলের সাথে সামলানো",
            "summary_en": "Separating your worth from a single grade and turning setbacks into a structured retry.",
            "body_en": "A grade measures one exam on one day—it does not measure your worth as a believer or your future. Allow yourself to feel disappointed without despair, make istighfar and dua, review your paper to spot concrete gaps, and rebuild a gentle study plan for the next opportunity.",
            "body_bn": "একটি পরীক্ষার নম্বর আপনার সম্পূর্ণ জীবন বা মূল্য নির্ধারণ করে না। হতাশ না হয়ে আল্লাহর ওপর ভরসা রাখুন, ভুলগুলো বিশ্লেষণ করুন এবং নতুন পরিকল্পনায় এগিয়ে যান।",
            "read_time_minutes": 4,
            "tags": ["failure_and_retry", "patience", "tawakkul"],
        },
    ]
    for art in raw:
        art["source_checksum"] = sha256_text([art["slug"], art["title_en"], art["body_en"], art["body_bn"]])
        art["status"] = "published"
        art["verified_by"] = "Study Buddy Editorial Review"
        art["reviewed_at"] = now_iso
    return raw


def build_helplines() -> list[dict[str, Any]]:
    return [
        {
            "country_code": "BD",
            "country_name": "Bangladesh",
            "name": "Kaan Pete Roi (Emotional Support Helpline)",
            "phone": "+880 1779-554391",
            "sms_or_chat": "https://shuni.org",
            "hours": "3:00 PM - 3:00 AM BST (Daily)",
            "notes": "Free, confidential emotional support in Bengali and English.",
            "is_emergency": False,
            "is_active": True,
        },
        {
            "country_code": "BD",
            "country_name": "Bangladesh",
            "name": "Bangladesh National Emergency Service",
            "phone": "999",
            "sms_or_chat": None,
            "hours": "24/7",
            "notes": "Immediate emergency ambulance and police assistance.",
            "is_emergency": True,
            "is_active": True,
        },
        {
            "country_code": "US",
            "country_name": "United States",
            "name": "988 Suicide & Crisis Lifeline",
            "phone": "988",
            "sms_or_chat": "Text 988 or chat at 988lifeline.org",
            "hours": "24/7",
            "notes": "Free, confidential support nationwide.",
            "is_emergency": True,
            "is_active": True,
        },
        {
            "country_code": "GB",
            "country_name": "United Kingdom",
            "name": "Samaritans",
            "phone": "116 123",
            "sms_or_chat": "jo@samaritans.org",
            "hours": "24/7",
            "notes": "Free confidential listening service.",
            "is_emergency": False,
            "is_active": True,
        },
        {
            "country_code": "CA",
            "country_name": "Canada",
            "name": "Suicide Crisis Helpline",
            "phone": "988",
            "sms_or_chat": "Text 988",
            "hours": "24/7",
            "notes": "Bilingual crisis support across Canada.",
            "is_emergency": True,
            "is_active": True,
        },
        {
            "country_code": "MY",
            "country_name": "Malaysia",
            "name": "Befrienders KL",
            "phone": "+60 3-7627 2929",
            "sms_or_chat": "sam@befrienders.org.my",
            "hours": "24/7",
            "notes": "Confidential emotional support.",
            "is_emergency": False,
            "is_active": True,
        },
        {
            "country_code": "PK",
            "country_name": "Pakistan",
            "name": "Umang Mental Health Helpline",
            "phone": "+92 311 7786264",
            "sms_or_chat": "https://www.umang.com.pk",
            "hours": "24/7",
            "notes": "Confidential mental health support in Urdu and English.",
            "is_emergency": False,
            "is_active": True,
        },
        {
            "country_code": "IN",
            "country_name": "India",
            "name": "Tele-MANAS National Helpline",
            "phone": "14416",
            "sms_or_chat": "1-800-891-4416",
            "hours": "24/7",
            "notes": "Free 24/7 government mental health support.",
            "is_emergency": False,
            "is_active": True,
        },
        {
            "country_code": "INTL",
            "country_name": "International",
            "name": "Find A Helpline (Global Directory)",
            "phone": "Local Emergency Services",
            "sms_or_chat": "https://findahelpline.com",
            "hours": "24/7",
            "notes": "Free, confidential support directory in 130+ countries.",
            "is_emergency": False,
            "is_active": True,
        },
    ]


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path} ({len(data)} records)")


def main() -> None:
    write_json(SEED_DIR / "tags.json", TAGS)
    quran_items, quran_by_ref = fetch_quran_items()
    write_json(SEED_DIR / "quran_items.json", quran_items)

    hadith_items, hadith_by_ref = fetch_hadith_items()
    write_json(SEED_DIR / "hadith_items.json", hadith_items)

    duas = build_dua_items(quran_by_ref, hadith_by_ref)
    write_json(SEED_DIR / "dua_items.json", duas)

    articles = build_articles()
    write_json(SEED_DIR / "articles.json", articles)

    helplines = build_helplines()
    write_json(SEED_DIR / "helplines.json", helplines)

    # Write checksums manifest (source of truth for validate_content.py & content packs)
    checksums = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "quran": {q["reference"]: q["source_checksum"] for q in quran_items},
        "hadith": {f"{h['collection']}:{h['hadith_number']}": h["source_checksum"] for h in hadith_items},
        "duas": {f"{d['category']}:{d['reference']}": d["source_checksum"] for d in duas},
        "articles": {a["slug"]: a["source_checksum"] for a in articles},
    }
    CHECKSUMS_FILE.write_text(json.dumps(checksums, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote checksums manifest to {CHECKSUMS_FILE}")


if __name__ == "__main__":
    main()
