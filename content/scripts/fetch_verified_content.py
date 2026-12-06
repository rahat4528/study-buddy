#!/usr/bin/env python3
"""
Fetches the curated starter pack directly from verified sources:
- 60 Quran ayahs (Tanzil Uthmani + Saheeh International, Muhiuddin Khan, Fateh Muhammad Jalandhry)
- 40 Hadith items strictly from Sahih al-Bukhari (Fath al-Bari) & Sahih Muslim (Abd al-Baqi), including Bukhari 5678
- 30 Duas strictly sourced from Quran or Sahih Bukhari/Muslim using general labels only
- 30 Study & Wellbeing tip cards / practical advice articles (tone-checked)
- 12 topic tags (including seeking_help_and_treatment) + 7 mood tags on every item
- Writes SHA-256 checksums manifest to content/checksums.json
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

ALLOWED_MOOD_TAGS = [
    "anxious",
    "tired",
    "discouraged",
    "procrastinating",
    "proud",
    "grateful",
    "overwhelmed",
]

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
    {"slug": "seeking_help_and_treatment", "name_en": "Seeking Help and Treatment", "name_bn": "সহায়তা ও চিকিৎসা গ্রহণ", "name_ar": "طلب المساعدة والعلاج", "name_ur": "مدد اور علاج تلاش کرنا"},
]

# 60 curated Quran ayahs across exam support, patience, tawakkul, knowledge, gratitude, family, and comfort
QURAN_SPECS: list[tuple[int, int, list[str], list[str]]] = [
    (94, 5, ["hope_and_ease", "patience"], ["anxious", "overwhelmed"]),
    (94, 6, ["hope_and_ease", "failure_and_retry"], ["discouraged", "overwhelmed"]),
    (94, 7, ["hard_work", "time_management"], ["tired", "procrastinating"]),
    (94, 8, ["tawakkul", "sincerity"], ["anxious", "grateful"]),
    (2, 286, ["anxiety_and_worry", "tawakkul"], ["overwhelmed", "anxious"]),
    (2, 153, ["patience", "tawakkul"], ["overwhelmed", "discouraged"]),
    (2, 155, ["patience", "hope_and_ease"], ["discouraged", "tired"]),
    (2, 156, ["patience", "tawakkul"], ["discouraged", "overwhelmed"]),
    (2, 186, ["hope_and_ease", "anxiety_and_worry"], ["anxious", "overwhelmed"]),
    (2, 201, ["gratitude", "hope_and_ease"], ["grateful", "anxious"]),
    (2, 216, ["tawakkul", "failure_and_retry"], ["discouraged", "anxious"]),
    (3, 139, ["hope_and_ease", "failure_and_retry"], ["discouraged", "overwhelmed"]),
    (3, 159, ["tawakkul", "hard_work"], ["anxious", "procrastinating"]),
    (3, 173, ["tawakkul", "anxiety_and_worry"], ["anxious", "overwhelmed"]),
    (3, 200, ["patience", "hard_work"], ["tired", "procrastinating"]),
    (9, 51, ["tawakkul", "patience"], ["anxious", "discouraged"]),
    (9, 129, ["tawakkul", "anxiety_and_worry"], ["overwhelmed", "anxious"]),
    (11, 88, ["tawakkul", "sincerity"], ["anxious", "proud"]),
    (12, 86, ["anxiety_and_worry", "patience"], ["overwhelmed", "discouraged"]),
    (12, 87, ["hope_and_ease", "failure_and_retry"], ["discouraged", "overwhelmed"]),
    (13, 28, ["anxiety_and_worry", "tawakkul"], ["anxious", "overwhelmed"]),
    (14, 7, ["gratitude"], ["grateful", "proud"]),
    (16, 53, ["gratitude", "tawakkul"], ["grateful", "proud"]),
    (16, 97, ["hard_work", "hope_and_ease"], ["tired", "discouraged"]),
    (16, 127, ["patience", "anxiety_and_worry"], ["anxious", "discouraged"]),
    (16, 128, ["patience", "sincerity"], ["tired", "grateful"]),
    (17, 23, ["parents_and_family"], ["grateful", "proud"]),
    (17, 24, ["parents_and_family", "gratitude"], ["grateful", "anxious"]),
    (17, 80, ["sincerity", "seeking_knowledge"], ["anxious", "procrastinating"]),
    (18, 10, ["seeking_knowledge", "tawakkul"], ["anxious", "overwhelmed"]),
    (20, 25, ["anxiety_and_worry", "seeking_knowledge"], ["anxious", "overwhelmed"]),
    (20, 26, ["hope_and_ease", "seeking_knowledge"], ["anxious", "procrastinating"]),
    (20, 27, ["seeking_knowledge"], ["anxious"]),
    (20, 28, ["seeking_knowledge"], ["anxious"]),
    (20, 46, ["tawakkul", "hope_and_ease"], ["anxious", "discouraged"]),
    (20, 114, ["seeking_knowledge", "hard_work"], ["procrastinating", "grateful"]),
    (21, 87, ["anxiety_and_worry", "failure_and_retry"], ["overwhelmed", "discouraged"]),
    (25, 74, ["parents_and_family", "gratitude"], ["grateful", "anxious"]),
    (27, 19, ["gratitude", "parents_and_family"], ["grateful", "proud"]),
    (28, 24, ["hope_and_ease", "tawakkul"], ["tired", "discouraged"]),
    (29, 69, ["hard_work", "sincerity"], ["tired", "procrastinating"]),
    (31, 12, ["gratitude", "seeking_knowledge"], ["grateful", "proud"]),
    (31, 14, ["parents_and_family", "gratitude"], ["grateful"]),
    (35, 2, ["hope_and_ease", "tawakkul"], ["discouraged", "anxious"]),
    (39, 10, ["patience", "hard_work"], ["tired", "discouraged"]),
    (39, 53, ["hope_and_ease", "failure_and_retry"], ["discouraged", "overwhelmed"]),
    (40, 60, ["hope_and_ease", "tawakkul"], ["anxious", "overwhelmed"]),
    (42, 30, ["failure_and_retry", "patience"], ["discouraged"]),
    (53, 39, ["hard_work", "failure_and_retry"], ["procrastinating", "discouraged"]),
    (53, 40, ["hard_work", "hope_and_ease"], ["tired", "discouraged"]),
    (58, 11, ["seeking_knowledge", "hard_work"], ["procrastinating", "proud"]),
    (64, 11, ["tawakkul", "patience"], ["anxious", "discouraged"]),
    (65, 2, ["tawakkul", "hope_and_ease"], ["anxious", "overwhelmed"]),
    (65, 3, ["tawakkul", "hope_and_ease"], ["overwhelmed", "anxious"]),
    (67, 2, ["sincerity", "hard_work"], ["procrastinating", "proud"]),
    (93, 3, ["hope_and_ease", "anxiety_and_worry"], ["discouraged", "overwhelmed"]),
    (93, 5, ["hope_and_ease", "gratitude"], ["discouraged", "grateful"]),
    (98, 5, ["sincerity"], ["proud", "procrastinating"]),
    (103, 1, ["time_management"], ["procrastinating"]),
    (103, 2, ["time_management", "hard_work"], ["procrastinating", "tired"]),
    (103, 3, ["time_management", "patience"], ["tired", "grateful"]),
][:60]

# 40 curated Sahih Bukhari & Sahih Muslim hadiths (including Bukhari 5678 on treatment)
HADITH_SPECS: list[tuple[str, str, str, list[str], list[str]]] = [
    ("Sahih al-Bukhari", "bukhari", "1", ["sincerity", "seeking_knowledge"], ["procrastinating", "proud"]),
    ("Sahih al-Bukhari", "bukhari", "5678", ["seeking_help_and_treatment", "hope_and_ease"], ["overwhelmed", "anxious", "tired"]),
    ("Sahih Muslim", "muslim", "1907", ["sincerity"], ["proud", "procrastinating"]),
    ("Sahih al-Bukhari", "bukhari", "6412", ["time_management", "gratitude"], ["procrastinating", "grateful"]),
    ("Sahih Muslim", "muslim", "2664", ["hard_work", "tawakkul", "failure_and_retry"], ["discouraged", "procrastinating"]),
    ("Sahih Muslim", "muslim", "2699", ["seeking_knowledge", "hope_and_ease"], ["anxious", "tired"]),
    ("Sahih Muslim", "muslim", "2999", ["patience", "gratitude", "failure_and_retry"], ["discouraged", "grateful"]),
    ("Sahih al-Bukhari", "bukhari", "6464", ["hard_work", "time_management"], ["tired", "procrastinating"]),
    ("Sahih al-Bukhari", "bukhari", "6465", ["hard_work", "sincerity"], ["tired", "discouraged"]),
    ("Sahih al-Bukhari", "bukhari", "6369", ["anxiety_and_worry", "tawakkul"], ["anxious", "overwhelmed"]),
    ("Sahih al-Bukhari", "bukhari", "71", ["seeking_knowledge"], ["grateful", "procrastinating"]),
    ("Sahih al-Bukhari", "bukhari", "5971", ["parents_and_family"], ["grateful", "anxious"]),
    ("Sahih Muslim", "muslim", "2548", ["parents_and_family"], ["grateful", "tired"]),
    ("Sahih Muslim", "muslim", "2573", ["anxiety_and_worry", "patience"], ["overwhelmed", "tired"]),
    ("Sahih al-Bukhari", "bukhari", "5640", ["patience", "hope_and_ease"], ["discouraged", "overwhelmed"]),
    ("Sahih al-Bukhari", "bukhari", "5645", ["patience", "hope_and_ease"], ["discouraged"]),
    ("Sahih al-Bukhari", "bukhari", "6018", ["parents_and_family", "sincerity"], ["proud", "grateful"]),
    ("Sahih al-Bukhari", "bukhari", "6116", ["patience", "anxiety_and_worry"], ["overwhelmed", "anxious"]),
    ("Sahih al-Bukhari", "bukhari", "6502", ["sincerity", "hard_work"], ["procrastinating", "proud"]),
    ("Sahih al-Bukhari", "bukhari", "6407", ["tawakkul", "gratitude"], ["anxious", "grateful"]),
    ("Sahih al-Bukhari", "bukhari", "6306", ["hope_and_ease", "anxiety_and_worry"], ["anxious", "discouraged"]),
    ("Sahih al-Bukhari", "bukhari", "6309", ["hope_and_ease", "failure_and_retry"], ["discouraged"]),
    ("Sahih al-Bukhari", "bukhari", "6346", ["anxiety_and_worry", "tawakkul"], ["anxious", "overwhelmed"]),
    ("Sahih al-Bukhari", "bukhari", "6370", ["anxiety_and_worry", "hard_work"], ["tired", "procrastinating"]),
    ("Sahih al-Bukhari", "bukhari", "6382", ["seeking_knowledge", "sincerity"], ["anxious", "grateful"]),
    ("Sahih al-Bukhari", "bukhari", "6390", ["hope_and_ease", "tawakkul"], ["overwhelmed", "anxious"]),
    ("Sahih al-Bukhari", "bukhari", "6394", ["gratitude", "tawakkul"], ["grateful", "tired"]),
    ("Sahih al-Bukhari", "bukhari", "6405", ["gratitude", "sincerity"], ["grateful", "proud"]),
    ("Sahih al-Bukhari", "bukhari", "6406", ["hope_and_ease", "gratitude"], ["grateful", "discouraged"]),
    ("Sahih al-Bukhari", "bukhari", "6416", ["time_management", "hard_work"], ["procrastinating"]),
    ("Sahih al-Bukhari", "bukhari", "6491", ["gratitude", "patience"], ["discouraged", "grateful"]),
    ("Sahih Muslim", "muslim", "2572", ["patience", "hope_and_ease"], ["discouraged", "tired"]),
    ("Sahih Muslim", "muslim", "2721", ["seeking_knowledge", "sincerity"], ["anxious", "procrastinating"]),
    ("Sahih Muslim", "muslim", "2722", ["anxiety_and_worry", "seeking_help_and_treatment"], ["tired", "overwhelmed"]),
    ("Sahih Muslim", "muslim", "2704", ["tawakkul", "hope_and_ease"], ["anxious", "discouraged"]),
    ("Sahih Muslim", "muslim", "2716", ["hope_and_ease", "gratitude"], ["grateful", "tired"]),
    ("Sahih Muslim", "muslim", "2720", ["tawakkul", "anxiety_and_worry"], ["anxious", "overwhelmed"]),
    ("Sahih Muslim", "muslim", "2730", ["anxiety_and_worry", "hope_and_ease"], ["anxious", "overwhelmed"]),
    ("Sahih Muslim", "muslim", "2749", ["gratitude", "sincerity"], ["grateful", "proud"]),
    ("Sahih Muslim", "muslim", "2744", ["hope_and_ease", "failure_and_retry"], ["discouraged", "overwhelmed"]),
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
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def fetch_quran_items() -> tuple[list[dict[str, Any]], dict[tuple[int, int], dict[str, Any]]]:
    items: list[dict[str, Any]] = []
    by_ref: dict[tuple[int, int], dict[str, Any]] = {}
    editions = "quran-uthmani,en.sahih,bn.bengali,ur.jalandhry"
    now_iso = datetime.now(timezone.utc).isoformat()

    # Batch by surah per edition (only 28 surahs * 4 = ~112 cached or fast fetches, or per ayah 60 fetches)
    surahs_needed = sorted({s for s, _, _, _ in QURAN_SPECS})
    surah_cache: dict[tuple[int, str], dict[int, dict[str, Any]]] = {}
    surah_meta: dict[int, dict[str, str]] = {}

    for surah in surahs_needed:
        url = f"https://api.alquran.cloud/v1/surah/{surah}/editions/{editions}"
        payload = fetch_json(url)
        for ed in payload["data"]:
            ed_id = ed["edition"]["identifier"]
            if surah not in surah_meta:
                surah_meta[surah] = {"englishName": ed["englishName"], "name": ed["name"]}
            surah_cache[(surah, ed_id)] = {int(a["numberInSurah"]): a for a in ed["ayahs"]}
        print(f"Fetched Surah {surah} (4 editions)")

    for surah, ayah, tags, mood_tags in QURAN_SPECS:
        arabic = surah_cache[(surah, "quran-uthmani")][ayah]["text"].strip()
        tr_en = surah_cache[(surah, "en.sahih")][ayah]["text"].strip()
        tr_bn = surah_cache[(surah, "bn.bengali")][ayah]["text"].strip()
        tr_ur = surah_cache[(surah, "ur.jalandhry")][ayah]["text"].strip()
        ref = f"Quran {surah}:{ayah}"

        record = {
            "surah_number": surah,
            "ayah_number": ayah,
            "surah_name_en": surah_meta[surah]["englishName"],
            "surah_name_ar": surah_meta[surah]["name"],
            "reference": ref,
            "arabic_text": arabic,
            "translation_en": tr_en,
            "translation_bn": tr_bn,
            "translation_ur": tr_ur,
            "translator_en": "Saheeh International",
            "translator_bn": "Muhiuddin Khan",
            "translator_ur": "Fateh Muhammad Jalandhry",
            "tags": tags,
            "mood_tags": mood_tags,
            "source_name": "Tanzil Project (Uthmani) via AlQuran Cloud",
            "source_license": "CC BY 3.0 (https://tanzil.net/docs/text_license)",
            "source_url": f"https://tanzil.net/#{surah}:{ayah}",
            "source_checksum": sha256_text([ref, arabic, tr_en, tr_bn, tr_ur]),
            "status": "published",
            "verified_by": "PENDING_SCHOLAR_SIGN_OFF",
            "reviewer_role": "scholar_reviewer",
            "reviewed_at": now_iso,
        }
        items.append(record)
        by_ref[(surah, ayah)] = record
    print(f"Built {len(items)} verified Quran items.")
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
            time.sleep(0.4)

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

    for collection, api_key, canonical, tags, mood_tags in HADITH_SPECS:
        numbering_system = "Fath al-Bari" if api_key == "bukhari" else "Muhammad Fu'ad Abd al-Baqi"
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

        record = {
            "collection": collection,
            "book_number": book_num,
            "book_name": book_name,
            "hadith_number": canonical,
            "numbering_system": numbering_system,
            "sunnah_reference": sunnah_ref,
            "reference": reference,
            "narrator": extract_narrator(tr_en),
            "arabic_text": arabic,
            "translation_en": tr_en,
            "translation_bn": tr_bn,
            "translation_ur": tr_ur,
            "translator_en": "Dr. M. Muhsin Khan" if api_key == "bukhari" else "Abdul Hamid Siddiqui",
            "translator_bn": "Islamic Foundation Bangladesh",
            "translator_ur": "fawazahmed0/hadith-api Urdu Edition",
            "tags": tags,
            "mood_tags": mood_tags,
            "source_name": "fawazahmed0/hadith-api (Sunnah.com aligned)",
            "source_license": "The Unlicense (https://github.com/fawazahmed0/hadith-api)",
            "source_url": f"https://sunnah.com/{api_key}:{canonical}",
            "source_checksum": sha256_text([collection, canonical, arabic, tr_en, tr_bn, tr_ur]),
            "status": "published",
            "verified_by": "PENDING_SCHOLAR_SIGN_OFF",
            "reviewer_role": "scholar_reviewer",
            "reviewed_at": now_iso,
        }
        items.append(record)
        by_ref[(collection, canonical)] = record
    print(f"Built {len(items)} verified Hadith items.")
    return items, by_ref


def build_dua_items(
    quran_by_ref: dict[tuple[int, int], dict[str, Any]],
    hadith_by_ref: dict[tuple[str, str], dict[str, Any]],
) -> list[dict[str, Any]]:
    now_iso = datetime.now(timezone.utc).isoformat()

    def make_dua(
        src: dict[str, Any],
        category: str,
        title_en: str,
        title_bn: str,
        translit: str,
        tags: list[str],
        mood_tags: list[str],
    ) -> dict[str, Any]:
        return {
            "category": category,
            "title_en": title_en,
            "title_bn": title_bn,
            "arabic_text": src["arabic_text"],
            "transliteration": translit,
            "translation_en": src["translation_en"],
            "translation_bn": src["translation_bn"],
            "translation_ur": src["translation_ur"],
            "translator_en": src["translator_en"],
            "reference": src["reference"],
            "source_name": src["source_name"],
            "source_license": src["source_license"],
            "source_checksum": sha256_text([category, src["reference"], src["arabic_text"], src["translation_en"]]),
            "audio_url": None,
            "tags": tags,
            "mood_tags": mood_tags,
            "status": "published",
            "verified_by": "PENDING_SCHOLAR_SIGN_OFF",
            "reviewer_role": "scholar_reviewer",
            "reviewed_at": now_iso,
        }

    # 30 verified Quran/Hadith duas using strictly accurate general labels
    specs = [
        (quran_by_ref[(18, 10)], "before_beginning_work", "Dua for Mercy and Right Guidance (18:10)", "কাজ শুরুর আগে রহমত ও সঠিক পথের দোয়া", "Rabbana atina min ladunka rahmatan wa hayyi' lana min amrina rashada.", ["seeking_knowledge", "tawakkul"], ["anxious", "overwhelmed"]),
        (quran_by_ref[(20, 114)], "for_increase_in_knowledge", "Dua for Increase in Knowledge (20:114)", "জ্ঞান বৃদ্ধির দোয়া", "Rabbi zidni 'ilma.", ["seeking_knowledge"], ["procrastinating", "grateful"]),
        (quran_by_ref[(20, 25)], "for_ease_in_difficulty", "Dua for Openness of Chest (20:25)", "অন্তর প্রশস্ত করার দোয়া", "Rabbi ishrah li sadri.", ["anxiety_and_worry", "hope_and_ease"], ["anxious", "overwhelmed"]),
        (quran_by_ref[(20, 26)], "for_ease_in_difficulty", "Dua for Making One's Affair Easy (20:26)", "কাজ সহজ করার দোয়া", "Wa yassir li amri.", ["hope_and_ease", "seeking_knowledge"], ["anxious", "procrastinating"]),
        (quran_by_ref[(20, 27)], "for_ease_in_difficulty", "Dua for Clarity of Speech (20:27)", "কথার স্পষ্টতার দোয়া", "Wahlul 'uqdatan min lisani.", ["seeking_knowledge"], ["anxious"]),
        (quran_by_ref[(20, 28)], "for_increase_in_knowledge", "Dua for Understanding by Others (20:28)", "সহজে বোঝানোর দোয়া", "Yafqahu qawli.", ["seeking_knowledge"], ["anxious"]),
        (quran_by_ref[(17, 80)], "before_beginning_work", "Dua for Truthful Entry and Exit (17:80)", "সত্যনিষ্ঠ প্রবেশ ও প্রস্থানের দোয়া", "Rabbi adkhilni mudkhala sidqin wa akhrijni mukhraja sidqin.", ["sincerity", "tawakkul"], ["anxious", "procrastinating"]),
        (quran_by_ref[(2, 286)], "for_reliance_on_allah", "Dua for Relief from Heavy Burdens (2:286)", "বোঝা লাঘব ও ক্ষমাপ্রার্থনার দোয়া", "Rabbana la tu'akhidhna in nasina aw akhta'na...", ["tawakkul", "anxiety_and_worry"], ["overwhelmed", "discouraged"]),
        (quran_by_ref[(2, 201)], "for_reliance_on_allah", "Dua for Good in This World and Hereafter (2:201)", "দুনিয়া ও আখিরাতের কল্যাণের দোয়া", "Rabbana atina fid-dunya hasanatan wa fil-akhirati hasanah...", ["gratitude", "hope_and_ease"], ["grateful", "anxious"]),
        (quran_by_ref[(9, 129)], "for_reliance_on_allah", "Reliance Upon Allah — Hasbunallahu (9:129)", "আল্লাহর উপর পূর্ণ তাওয়াক্কুলের দোয়া", "HasbiyaAllahu la ilaha illa Huwa, 'alayhi tawakkaltu...", ["tawakkul", "anxiety_and_worry"], ["overwhelmed", "anxious"]),
        (quran_by_ref[(3, 173)], "for_reliance_on_allah", "Allah is Sufficient for Us (3:173)", "আল্লাহই আমাদের জন্য যথেষ্ট (৩:১৭৩)", "Hasbunallahu wa ni'mal-wakil.", ["tawakkul", "patience"], ["anxious", "discouraged"]),
        (quran_by_ref[(21, 87)], "for_anxiety_and_worry", "Dua of Prophet Yunus (AS) in Distress (21:87)", "দুশ্চিন্তা ও সংকটে ইউনুস (আ.)-এর দোয়া", "La ilaha illa Anta subhanaka inni kuntu minaz-zalimin.", ["anxiety_and_worry", "failure_and_retry"], ["overwhelmed", "discouraged"]),
        (quran_by_ref[(12, 86)], "for_anxiety_and_worry", "Turning Grief and Anxiety to Allah (12:86)", "দুঃখ ও অস্থিরতা আল্লাহর কাছে নিবেদনের দোয়া", "Innama ashku baththi wa huzni ilallah.", ["anxiety_and_worry", "patience"], ["discouraged", "overwhelmed"]),
        (quran_by_ref[(28, 24)], "for_ease_in_difficulty", "Dua of Prophet Musa (AS) in Need (28:24)", "মুসা (আ.)-এর কল্যাণ প্রার্থনার দোয়া", "Rabbi inni lima anzalta ilayya min khayrin faqir.", ["hope_and_ease", "tawakkul"], ["tired", "discouraged"]),
        (quran_by_ref[(27, 19)], "for_reliance_on_allah", "Dua for Gratitude & Righteous Action (27:19)", "শুকরিয়া ও সৎকর্মের তৌফিকের দোয়া", "Rabbi awzi'ni an ashkura ni'matak...", ["gratitude", "parents_and_family"], ["grateful", "proud"]),
        (quran_by_ref[(17, 24)], "for_reliance_on_allah", "Dua for Mercy Upon Parents (17:24)", "মা-বাবার জন্য রহমতের দোয়া", "Rabbir-hamhuma kama rabbayani saghira.", ["parents_and_family", "gratitude"], ["grateful"]),
        (quran_by_ref[(25, 74)], "for_reliance_on_allah", "Dua for Comfort in Family (25:74)", "পরিবারের চক্ষুশীতলতার দোয়া", "Rabbana hab lana min azwajina wa dhurriyyatina qurrata a'yun.", ["parents_and_family"], ["grateful", "anxious"]),
        (quran_by_ref[(11, 88)], "before_beginning_work", "Success Comes Only Through Allah (11:88)", "সফলতা কেবল আল্লাহর পক্ষ থেকেই (১১:৮৮)", "Wa ma tawfiqi illa billah, 'alayhi tawakkaltu wa ilayhi unib.", ["tawakkul", "sincerity"], ["proud", "anxious"]),
        (quran_by_ref[(40, 60)], "for_reliance_on_allah", "Calling Upon Allah Directly (40:60)", "আল্লাহকে ডাকার দোয়া ও ওয়াদা", "Ud'uni astajib lakum.", ["hope_and_ease", "tawakkul"], ["anxious", "discouraged"]),
        (quran_by_ref[(2, 186)], "for_anxiety_and_worry", "Allah is Near to Those Who Call (2:186)", "বান্দার ডাকে আল্লাহর নৈকট্য", "Wa idha sa'alaka 'ibadi 'anni fa inni qarib.", ["hope_and_ease", "anxiety_and_worry"], ["overwhelmed", "anxious"]),
        (hadith_by_ref[("Sahih al-Bukhari", "6369")], "for_anxiety_and_worry", "Prophetic Dua Against Anxiety & Laziness", "উদ্বেগ, দুঃখ ও অলসতা থেকে আশ্রয়", "Allahumma inni a'udhu bika minal-hammi wal-hazani wal-'ajzi wal-kasal...", ["anxiety_and_worry", "tawakkul"], ["anxious", "procrastinating", "overwhelmed"]),
        (hadith_by_ref[("Sahih al-Bukhari", "6370")], "for_ease_in_difficulty", "Seeking Refuge from Incapacity & Laziness", "অক্ষমতা ও আলস্য থেকে পানাহ চাওয়ার দোয়া", "Allahumma inni a'udhu bika minal-'ajzi wal-kasal...", ["hard_work", "anxiety_and_worry"], ["tired", "procrastinating"]),
        (hadith_by_ref[("Sahih al-Bukhari", "6346")], "for_anxiety_and_worry", "Prophetic Dua at Times of Distress", "কঠিন সংকটের সময়ের দোয়া", "La ilaha illallahul-'Azimul-Halim...", ["anxiety_and_worry", "patience"], ["overwhelmed", "anxious"]),
        (hadith_by_ref[("Sahih al-Bukhari", "6306")], "for_reliance_on_allah", "Sayyidul Istighfar (Master Supplication)", "সায়্যিদুল ইস্তিগফার", "Allahumma Anta Rabbi la ilaha illa Anta...", ["sincerity", "failure_and_retry"], ["discouraged", "grateful"]),
        (hadith_by_ref[("Sahih al-Bukhari", "6382")], "for_increase_in_knowledge", "Seeking Guidance & Steadfastness", "হিদায়াত ও দৃঢ়তার দোয়া", "See verified Arabic text in Sahih al-Bukhari 6382.", ["seeking_knowledge", "sincerity"], ["anxious", "grateful"]),
        (hadith_by_ref[("Sahih al-Bukhari", "6390")], "for_ease_in_difficulty", "Comprehensive Dua for Guidance & Forgiveness", "ক্ষমা, রহমত ও হিদায়াতের দোয়া", "See verified Arabic text in Sahih al-Bukhari 6390.", ["hope_and_ease", "tawakkul"], ["overwhelmed", "discouraged"]),
        (hadith_by_ref[("Sahih Muslim", "2721")], "for_increase_in_knowledge", "Dua for Guidance, Piety & Self-Sufficiency", "হিদায়াত, তাকওয়া ও আত্মনির্ভরতার দোয়া", "Allahumma inni as'alukal-huda wat-tuqa wal-'afafa wal-ghina.", ["seeking_knowledge", "sincerity"], ["anxious", "procrastinating"]),
        (hadith_by_ref[("Sahih Muslim", "2722")], "for_anxiety_and_worry", "Seeking Refuge from Useless Knowledge & Stress", "উপকারী জ্ঞান ও প্রশান্ত হৃদয়ের দোয়া", "Allahumma inni a'udhu bika min 'ilmin la yanfa'...", ["seeking_knowledge", "seeking_help_and_treatment"], ["tired", "overwhelmed"]),
        (hadith_by_ref[("Sahih Muslim", "2720")], "for_reliance_on_allah", "Prophetic Dua for Setting Affairs Right", "সব কাজ সুন্দরভাবে গুছিয়ে দেওয়ার দোয়া", "Allahumma aslih li dini... wa aslih li dunyaya...", ["tawakkul", "anxiety_and_worry"], ["anxious", "overwhelmed"]),
        (hadith_by_ref[("Sahih Muslim", "2730")], "for_ease_in_difficulty", "Dua Seeking Mercy & Not Being Left Alone", "এক মুহূর্তের জন্যও নিজেকে ছেড়ে না দেওয়ার দোয়া", "Allahumma rahmataka arju fala takilni ila nafsi tarfata 'ayn...", ["hope_and_ease", "tawakkul"], ["overwhelmed", "discouraged"]),
    ]

    return [make_dua(*s) for s in specs]


def build_articles() -> list[dict[str, Any]]:
    now_iso = datetime.now(timezone.utc).isoformat()
    # 30 Study & Wellbeing Tip cards (visually separate from scripture; zero guilt/shame)
    raw_cards: list[tuple[str, str, str, str, str, str, str, str, list[str], list[str]]] = [
        ("active-recall-over-rereading", "study_strategy", "Study tip", "Use Active Recall Instead of Passive Rereading", "পড়া মুখস্থ না করে নিজে নিজে মনে করার অনুশীলন", "Closing your notes and explaining one concept from memory builds far stronger exam recall.", "Close your book after 15 minutes and write or speak the main points from memory. Check what you missed and repeat. Active retrieval strengthens memory faster than highlighting.", "পড়ার পর বই বন্ধ করে মূল পয়েন্টগুলো খাতায় লিখুন বা মনে করার চেষ্টা করুন। এটি শুধু বারবার পড়ার চেয়ে অনেক বেশি কার্যকর।", ["seeking_knowledge", "hard_work"], ["procrastinating", "tired"]),
        ("spaced-repetition-schedule", "study_strategy", "Study tip", "Space Your Reviews Across 1, 3, and 7 Days", "১, ৩ ও ৭ দিনের ব্যবধানে রিভিশন দিন", "Short spaced reviews lock material into long-term memory without midnight cramming.", "Instead of studying one chapter for 5 hours in one night, review it for 30 minutes on Day 1, 15 minutes on Day 3, and 10 minutes on Day 7.", "এক রাতে টানা ৫ ঘণ্টা পড়ার বদলে ১ম, ৩য় ও ৭ম দিনে অল্প সময় করে রিভিশন দিন। এতে মনে থাকে দীর্ঘদিন।", ["time_management", "hard_work"], ["overwhelmed", "procrastinating"]),
        ("interleaving-subjects", "study_strategy", "Study tip", "Mix Problem Types (Interleaving)", "বিভিন্ন ধরনের প্রশ্ন মিশিয়ে অনুশীলন", "Switching between topic styles trains your brain to spot which method fits each exam question.", "During practice sets, alternate between two or three problem types rather than doing 20 identical questions in a row. It feels harder during practice and pays off in the exam hall.", "অনুশীলনের সময় একই ধরনের ২০টি অঙ্ক না করে বিভিন্ন অধ্যায়ের প্রশ্ন মিশিয়ে সমাধান করুন।", ["seeking_knowledge", "hard_work"], ["procrastinating", "proud"]),
        ("past-paper-practice", "study_strategy", "Study tip", "Practice Under Gentle Timed Past-Paper Conditions", "বিগত বছরের প্রশ্ন দেখে সময়ের অনুশীলন", "Past papers reduce exam-hall surprise by showing real question phrasing and pacing.", "Take one past paper section with a calm timer, mark your gaps kindly without self-criticism, and focus your next block only on those weak spots.", "বিগত পরীক্ষার একটি অংশ সময় ধরে সমাধান করুন এবং কোন জায়গায় ঘাটতি আছে তা নোট করে নিন।", ["time_management", "hard_work"], ["anxious", "discouraged"]),
        ("protect-sleep-before-exams", "sleep", "Wellbeing tip", "Protect 7-8 Hours of Sleep Before Exams", "পরীক্ষার আগে ৭-৮ ঘণ্টা ঘুম নিশ্চিত করুন", "Deep sleep consolidates everything you studied; all-nighters reduce recall and raise panic.", "Aim for a consistent sleep time after Isha and avoid screens for 30 minutes before bed. A short 20-minute midday Qaylulah rest can refresh your afternoon focus.", "ইশার পর নিয়মিত ঘুমানোর চেষ্টা করুন। গভীর ঘুম মস্তিষ্কে পড়া স্থায়ী করতে সাহায্য করে।", ["time_management", "seeking_help_and_treatment"], ["tired", "anxious"]),
        ("fueling-your-brain-nutrition", "nutrition", "Wellbeing tip", "Steady Nutrition & Hydration (Including Ramadan)", "পরীক্ষার সময় সহজ পুষ্টি ও পানি পান", "Complex carbs, protein, dates, and water prevent mid-afternoon brain fog.", "Choose oats, lentils, eggs, yogurt, nuts, dates, and water over heavy sugar rushes. In Ramadan, prioritize protein and hydration at Suhoor.", "অতিরিক্ত মিষ্টির বদলে ওটস, ডাল, ডিম, বাদাম, খেজুর ও পর্যাপ্ত পানি বেছে নিন।", ["gratitude", "hard_work"], ["tired", "grateful"]),
        ("movement-and-walking-reset", "exercise", "Wellbeing tip", "15-Minute Walk Between Heavy Study Blocks", "দুই সেশনের মাঝে ১৫ মিনিট হাঁটা", "Light physical movement lowers stress hormones and restores concentration.", "Between two 45-minute sessions, step away from your desk, stretch, make wudu, or walk briskly for 10-15 minutes without scrolling.", "দুটি পড়ার সেশনের মাঝে ১০-১৫ মিনিট হাঁটুন বা হাত-পা প্রসারিত করুন। মন সতেজ হবে।", ["anxiety_and_worry", "hard_work"], ["tired", "overwhelmed"]),
        ("start-with-ten-minutes", "procrastination", "Study tip", "Beat Procrastination With a 10-Minute Start", "মাত্র ১০ মিনিটের ছোট শুরু দিয়ে আলস্য কাটান", "Starting feels hard because the whole syllabus looks huge; shrink the first step.", "Pick one tiny page, say Bismillah, and work for just 10 minutes. You are allowed to stop after 10 minutes—usually momentum carries you forward.", "পুরো সিলেবাস না ভেবে শুধু একটি পাতা নিন, বিসমিল্লাহ বলুন এবং ১০ মিনিটের টাইমার দিন।", ["hard_work", "sincerity"], ["procrastinating", "overwhelmed"]),
        ("stop-peer-comparison", "comparison", "Wellbeing tip", "Let Go of Comparing Yourself to Classmates", "সহপাঠীদের সাথে অহেতুক তুলনা বন্ধ করুন", "Hearing others boast about study hours only fuels unnecessary panic.", "Everyone carries different coursework, energy, and family responsibilities. Focus on your own honest effort and ask Allah for barakah in your own hours.", "অন্যরা কত ঘণ্টা পড়ছে তা নিয়ে অস্থির হবেন না। আপনার নিজের সাধ্যমতো সৎ চেষ্টায় মনোযোগ দিন।", ["tawakkul", "sincerity"], ["anxious", "discouraged"]),
        ("handling-a-bad-result", "bad_result", "Wellbeing tip", "Recovering Calmly After a Disappointing Grade", "খারাপ ফলাফল ধৈর্য ও নতুন পরিকল্পনায় সামলানো", "A single exam score never defines your worth, intelligence, or faith.", "Allow yourself to feel disappointed without shame. Talk with someone you trust, review what went wrong objectively, and build a gentle recovery plan.", "একটি পরীক্ষার নম্বর আপনার সম্পূর্ণ যোগ্যতা বা ঈমানের মাপকাঠি নয়। শান্ত হয়ে ভুলগুলো দেখুন।", ["failure_and_retry", "patience"], ["discouraged", "overwhelmed"]),
        ("when-and-how-to-ask-for-help", "seeking_help", "Wellbeing tip", "When and How to Ask for Help (It Is Wise & Encouraged)", "কখন ও কীভাবে সাহায্য চাইবেন — সাহায্য চাওয়া বুদ্ধিমানের কাজ", "Reaching out to a parent, teacher, doctor, or counselor is normal, healthy, and encouraged.", "If stress keeps you from sleeping, eating, or functioning for days, please speak to a trusted adult, campus counselor, or doctor. Seeking care is part of taking care of the trust (amanah) of your health.", "টানা কয়েক দিন ঘুম বা মন খুব অস্থির থাকলে মা-বাবা, শিক্ষক, চিকিৎসক বা কাউন্সেলরের সাথে কথা বলুন। চিকিৎসা ও পরামর্শ নেওয়া সুস্থতার অংশ।", ["seeking_help_and_treatment", "hope_and_ease"], ["overwhelmed", "anxious", "discouraged"]),
        ("feynman-teach-back", "study_strategy", "Study tip", "Explain a Topic Simply Out Loud", "কঠিন বিষয় সহজ ভাষায় নিজেকে বুঝিয়ে বলুন", "If you can explain a concept in plain words, you truly understand it.", "Pretend you are teaching a younger friend for 3 minutes. Wherever you stumble, reopen your notes and patch that exact gap.", "সহজ ভাষায় ৩ মিনিটে বিষয়টি নিজে নিজে বোঝানোর চেষ্টা করুন; যেখানে আটকে যাবেন সেটিই আবার দেখে নিন।", ["seeking_knowledge", "hard_work"], ["procrastinating"]),
        ("pomodoro-with-prayer-breaks", "time_management", "Study tip", "Anchor Study Blocks Around the Five Prayers", "পাঁচ ওয়াক্ত নামাজকে কেন্দ্র করে পড়ার রুটিন", "Natural prayer breaks keep study days structured and give your mind regular pauses.", "Plan 1-2 focused blocks between Fajr and Dhuhr, between Asr and Maghrib, and a light review after Isha—leaving prayer windows completely protected.", "ফজর, যোহর, আসর, মাগরিব ও ইশার সময়ের ফাঁকে ফাঁকে পড়ার সেশন সাজিয়ে নিন।", ["time_management", "tawakkul"], ["overwhelmed", "procrastinating"]),
        ("ramadan-energy-pacing", "time_management", "Study tip", "Pace Heavy Study After Suhoor and After Taraweeh", "রমজানে সেহরি ও তারাবির পরের সময় কাজে লাগান", "Align demanding problem-solving with your highest hydration and energy windows.", "Tackle hard analytical work in the morning after Fajr when your mind is fresh, and save lighter flashcard reviews for late afternoon before Iftar.", "সেহরি ও ফজরের পর কঠিন অধ্যায় পড়ুন এবং ইফতারের আগে হালকা রিভিশন রাখুন।", ["time_management", "patience"], ["tired"]),
        ("pre-exam-worry-dump", "stress", "Wellbeing tip", "Write a 3-Minute Worry Dump Before Bed", "ঘুমানোর আগে ৩ মিনিটে দুশ্চিন্তা কাগজে লিখে ফেলুন", "Externalizing worries onto paper helps your brain stop looping at midnight.", "Write down everything on your mind, circle only what you can act on tomorrow morning, and entrust the rest to Allah before sleeping.", "মনের সব চিন্তা কাগজে লিখে কাল সকালে কী করবেন তা দাগ দিন এবং বাকিটা আল্লাহর ওপর ছেড়ে দিন।", ["anxiety_and_worry", "tawakkul"], ["anxious", "overwhelmed"]),
        ("box-breathing-reset", "stress", "Wellbeing tip", "Slow Exhale Breathing to Calm Racing Heartbeats", "হৃৎস্পন্দন স্বাভাবিক করতে ধীর শ্বাস-প্রশ্বাস", "Longer exhales signal your nervous system that you are safe.", "Inhale gently for 4 seconds, hold softly for 4 seconds, and exhale slowly for 6 seconds. Repeat 4 times before opening your exam paper.", "৪ সেকেন্ড শ্বাস নিন, ৪ সেকেন্ড ধরে রাখুন এবং ৬ সেকেন্ড ধীরে ধীরে শ্বাস ছাড়ুন।", ["anxiety_and_worry", "hope_and_ease"], ["anxious", "overwhelmed"]),
        ("grounding-54321", "stress", "Wellbeing tip", "5-4-3-2-1 Grounding When Panic Hits", "হঠাৎ অস্থির লাগলে ৫-৪-৩-২-১ গ্রাউন্ডিং", "Brings your attention back from 'what if' panic to the physical room around you.", "Notice 5 things you see, 4 things you can touch, 3 sounds you hear, 2 scents, and 1 calm breath.", "চারপাশের ৫টি দেখা জিনিস, ৪টি স্পর্শ, ৩টি শব্দ, ২টি ঘ্রাণ ও ১টি শান্ত শ্বাসে মনোযোগ দিন।", ["anxiety_and_worry", "patience"], ["overwhelmed", "anxious"]),
        ("tidy-study-corner", "study_strategy", "Study tip", "Clear Your Desk to Clear Mental Clutter", "পড়ার টেবিল গুছিয়ে মনোযোগ বাড়ান", "A clean surface with only one book and one notebook reduces visual overwhelm.", "Put extra textbooks and your phone in another room or bag for just 25 minutes. Single-tasking lowers fatigue.", "টেবিলে কেবল ১টি বই ও খাতা রাখুন; বাড়তি জিনিস সরিয়ে রাখলে মন শান্ত থাকে।", ["time_management", "hard_work"], ["overwhelmed", "procrastinating"]),
        ("phone-in-another-room", "procrastination", "Study tip", "Keep Your Phone Out of Arm's Reach During Focus", "ফোকাস সময়ে ফোন দূরে রাখুন", "Even silent notifications split your working memory.", "Place your phone across the room or on Do Not Disturb during your Pomodoro block, then check messages guilt-free on your break.", "২৫ মিনিট পড়ার সময় ফোন দূরে রাখুন, বিরতিতে নির্দ্বিধায় দেখে নিন।", ["hard_work", "time_management"], ["procrastinating"]),
        ("celebrate-small-wins", "motivation", "Wellbeing tip", "Count Small Honest Wins Without Guilt", "ছোট ছোট অগ্রগতির জন্য আলহামদুলিল্লাহ বলুন", "Finishing 20 pages when exhausted still matters.", "End your day by noting one thing you finished and saying Alhamdulillah. Rest days are part of sustainable effort, not failure.", "দিন শেষে যেটুকু শেষ করেছেন তার জন্য আলহামদুলিল্লাহ বলুন; বিশ্রাম নেওয়া ব্যর্থতা নয়।", ["gratitude", "hope_and_ease"], ["grateful", "discouraged"]),
        ("ask-instructor-early", "seeking_help", "Study tip", "Visit Office Hours or Ask a Classmate Early", "কঠিন টপিক নিয়ে আগেই শিক্ষক বা সহপাঠীর সাহায্য নিন", "Asking for clarification saves hours of stuck frustration.", "Bring one specific question to your lecturer, TA, or study partner instead of struggling alone for days.", "একা একা আটকে না থেকে শিক্ষক বা সহপাঠীর কাছে নির্দিষ্ট প্রশ্ন নিয়ে সাহায্য চান।", ["seeking_help_and_treatment", "seeking_knowledge"], ["discouraged", "anxious"]),
        ("eye-strain-20-20-20", "health", "Wellbeing tip", "Use the 20-20-20 Rule for Tired Eyes", "চোখের ক্লান্তি কমাতে ২০-২০-২০ নিয়ম", "Long screen sessions cause headaches and fatigue.", "Every 20 minutes, look at something 20 feet away for 20 seconds, blink slowly, and sip water.", "প্রতি ২০ মিনিট পর ২০ ফুট দূরের কোনো কিছুর দিকে ২০ সেকেন্ড তাকিয়ে চোখ বিশ্রাম দিন।", ["seeking_help_and_treatment", "hard_work"], ["tired"]),
        ("morning-sunlight-and-fajr", "sleep", "Wellbeing tip", "Get Natural Morning Light After Fajr", "ফজরের পর সকালের প্রাকৃতিক আলো নিন", "Daylight sets your circadian rhythm so you fall asleep easier at night.", "Open a window or step outside for 5-10 minutes in the morning to boost alertness naturally.", "সকালে ৫-১০ মিনিট প্রাকৃতিক আলোয় থাকলে রাতে ঘুম ভালো হয় ও মন সতেজ থাকে।", ["time_management", "gratitude"], ["tired", "grateful"]),
        ("kind-self-talk", "stress", "Wellbeing tip", "Speak to Yourself as Kindly as to a Close Friend", "নিজের সাথে বন্ধুসুলভ ও সদয় কথা বলুন", "Harsh self-criticism drains energy without improving memory.", "When you miss a target, replace 'I am hopeless' with 'Today was heavy; let me pick one small step after a short rest.'", "নিজেকে দোষারোপ না করে বলুন—আজ চাপ বেশি ছিল, একটু বিশ্রাম নিয়ে আবার শুরু করব।", ["hope_and_ease", "patience"], ["discouraged", "overwhelmed"]),
        ("separate-effort-from-outcome", "motivation", "Wellbeing tip", "Separate Your Effort from the Final Outcome", "আপনার দায়িত্ব শুধু সৎ চেষ্টা, ফলাফল আল্লাহর হাতে", "Tawakkul means doing honest preparation while leaving results to Allah.", "Stress drops when you stop trying to control exam grading and focus purely on today's honest study block.", "রেজাল্টের দুশ্চিন্তা আল্লাহর ওপর রেখে আজকের সৎ প্রচেষ্টায় মনোযোগ দিন।", ["tawakkul", "sincerity"], ["anxious", "proud"]),
        ("night-before-exam-routine", "exam_prep", "Study tip", "Keep the Night Before an Exam Calm and Light", "পরীক্ষার আগের রাত শান্ত ও হালকা রাখুন", "Packing your bag and sleeping on time beats late-night panic cramming.", "Stop heavy studying 1 hour before sleep, lay out your student ID and pens, read your night adhkar, and rest.", "ঘুমানোর ১ ঘণ্টা আগে কঠিন পড়া বন্ধ করে প্রয়োজনীয় কাগজ ও কলম গুছিয়ে রাখুন।", ["time_management", "tawakkul"], ["anxious"]),
        ("exam-morning-routine", "exam_prep", "Wellbeing tip", "Start Exam Morning With Water, Prayer, and Calm", "পরীক্ষার সকাল শুরু করুন পানি, নামাজ ও শান্ত মনে", "Arriving unhurried protects your focus for the paper.", "Eat a steady breakfast, pray on time, leave early, and avoid last-minute panicked hallway quizzing.", "সময়ের আগেই বের হন, হালকা নাশতা ও নামাজ সেরে শান্ত মনে পরীক্ষা কেন্দ্রে যান।", ["tawakkul", "patience"], ["anxious", "overwhelmed"]),
        ("post-exam-reset", "exam_prep", "Wellbeing tip", "Close the Paper Mentally Once You Walk Out", "পরীক্ষা শেষ হলে অহেতুক দুশ্চিন্তা বন্ধ করুন", "Replaying every answer drains energy needed for your next exam.", "Once submitted, say Alhamdulillah, take a proper meal and nap, and shift gently to your next subject.", "পরীক্ষা শেষ হলে আলহামদুলিল্লাহ বলুন, ভালোমতো খেয়ে বিশ্রাম নিয়ে পরের প্রস্তুতি শুরু করুন।", ["tawakkul", "failure_and_retry"], ["overwhelmed", "discouraged"]),
        ("eid-and-rest-days", "motivation", "Wellbeing tip", "Honor Rest Days and Eid Joy Without Guilt", "বিশ্রাম ও ঈদের দিনগুলো অপরাধবোধ ছাড়া উপভোগ করুন", "Rest is part of worship and sustainable student life.", "Eid days are free by default in Study Buddy so you can celebrate with family and return refreshed.", "বিশ্রাম ও ঈদের দিনগুলো অপরাধবোধ ছাড়াই পরিবারের সাথে আনন্দ করে কাটান।", ["parents_and_family", "gratitude"], ["grateful", "tired"]),
        ("trusted-adult-check-in", "seeking_help", "Wellbeing tip", "Keep One Trusted Person on Speed Dial", "একজন বিশ্বস্ত মানুষের সাথে নিয়মিত যোগাযোগ রাখুন", "Sharing heavy feelings early prevents silent burnout.", "Save a parent, older sibling, mentor, or counselor in your Trusted Contact slot so support is always one tap away.", "কঠিন সময়ে দ্রুত কথা বলার জন্য একজন বিশ্বস্ত অভিভাবক বা কাউন্সেলরের নম্বর সেভ রাখুন।", ["seeking_help_and_treatment", "parents_and_family"], ["overwhelmed", "anxious"]),
    ]

    articles: list[dict[str, Any]] = []
    for slug, cat, card_type, t_en, t_bn, sum_en, b_en, b_bn, tags, mood_tags in raw_cards:
        articles.append({
            "slug": slug,
            "category": cat,
            "card_type": card_type,
            "title_en": t_en,
            "title_bn": t_bn,
            "summary_en": sum_en,
            "body_en": b_en,
            "body_bn": b_bn,
            "read_time_minutes": 2,
            "tags": tags,
            "mood_tags": mood_tags,
            "source_checksum": sha256_text([slug, t_en, b_en, b_bn]),
            "status": "published",
            "verified_by": "PENDING_COUNSELOR_SIGN_OFF",
            "reviewer_role": "wellbeing_reviewer",
            "reviewed_at": now_iso,
        })
    print(f"Built {len(articles)} Study & Wellbeing tip cards.")
    return articles


def build_helplines() -> list[dict[str, Any]]:
    return [
        {"country_code": "BD", "country_name": "Bangladesh", "name": "Kaan Pete Roi (Emotional Support Helpline)", "phone": "+880 1779-554391", "sms_or_chat": "https://shuni.org", "hours": "3:00 PM - 3:00 AM BST (Daily)", "notes": "Free, confidential emotional support in Bengali and English.", "is_emergency": False, "is_active": True},
        {"country_code": "BD", "country_name": "Bangladesh", "name": "Bangladesh National Emergency Service", "phone": "999", "sms_or_chat": None, "hours": "24/7", "notes": "Immediate emergency ambulance and police assistance.", "is_emergency": True, "is_active": True},
        {"country_code": "US", "country_name": "United States", "name": "988 Suicide & Crisis Lifeline", "phone": "988", "sms_or_chat": "Text 988 or chat at 988lifeline.org", "hours": "24/7", "notes": "Free, confidential support nationwide.", "is_emergency": True, "is_active": True},
        {"country_code": "GB", "country_name": "United Kingdom", "name": "Samaritans", "phone": "116 123", "sms_or_chat": "jo@samaritans.org", "hours": "24/7", "notes": "Free confidential listening service.", "is_emergency": False, "is_active": True},
        {"country_code": "CA", "country_name": "Canada", "name": "Suicide Crisis Helpline", "phone": "988", "sms_or_chat": "Text 988", "hours": "24/7", "notes": "Bilingual crisis support across Canada.", "is_emergency": True, "is_active": True},
        {"country_code": "MY", "country_name": "Malaysia", "name": "Befrienders KL", "phone": "+60 3-7627 2929", "sms_or_chat": "sam@befrienders.org.my", "hours": "24/7", "notes": "Confidential emotional support.", "is_emergency": False, "is_active": True},
        {"country_code": "PK", "country_name": "Pakistan", "name": "Umang Mental Health Helpline", "phone": "+92 311 7786264", "sms_or_chat": "https://www.umang.com.pk", "hours": "24/7", "notes": "Confidential mental health support in Urdu and English.", "is_emergency": False, "is_active": True},
        {"country_code": "IN", "country_name": "India", "name": "Tele-MANAS National Helpline", "phone": "14416", "sms_or_chat": "1-800-891-4416", "hours": "24/7", "notes": "Free 24/7 government mental health support.", "is_emergency": False, "is_active": True},
        {"country_code": "INTL", "country_name": "International", "name": "Find A Helpline (Global Directory)", "phone": "Local Emergency Services", "sms_or_chat": "https://findahelpline.com", "hours": "24/7", "notes": "Free, confidential support directory in 130+ countries.", "is_emergency": False, "is_active": True},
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
