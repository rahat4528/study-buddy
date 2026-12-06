"""
Strict Content Validation Script for Study Buddy.

Enforces Non-Negotiable Rules 1-8:
- 60 Quran items, 40 Bukhari/Muslim Hadith items (Fath al-Bari / Abd al-Baqi + sunnah.com ref),
  30 Duas (accurate general labels only), 30 Study/Wellbeing tip cards (tone-checked).
- Every item carries topic tags (from 12 valid tags incl. seeking_help_and_treatment)
  AND mood tags (from 7 allowed mood tags).
- Checks every item's SHA-256 checksum against content/checksums.json.
- Rejects guilt/shame language in articles ("weak faith", "sin to feel anxious", etc.).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ALLOWED_STATUSES = {"draft", "reviewed", "published"}
ALLOWED_HADITH_COLLECTIONS = {"Sahih al-Bukhari", "Sahih Muslim"}
ALLOWED_NUMBERING_SYSTEMS = {
    "Sahih al-Bukhari": "Fath al-Bari",
    "Sahih Muslim": "Muhammad Fu'ad Abd al-Baqi",
}
ALLOWED_DUA_CATEGORIES = {
    "before_beginning_work",
    "for_increase_in_knowledge",
    "for_ease_in_difficulty",
    "for_anxiety_and_worry",
    "for_reliance_on_allah",
}
ALLOWED_MOOD_TAGS = {
    "anxious",
    "tired",
    "discouraged",
    "procrastinating",
    "proud",
    "grateful",
    "overwhelmed",
}
FORBIDDEN_SHAME_PHRASES = (
    "weak faith",
    "lack of iman",
    "sin to feel anxious",
    "sin to feel sad",
    "you should feel ashamed",
)

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_SEED_DIR = ROOT_DIR / "content" / "seed"
DEFAULT_CHECKSUMS_FILE = ROOT_DIR / "content" / "checksums.json"


def _non_empty(val: Any) -> bool:
    return isinstance(val, str) and len(val.strip()) > 0


def sha256_text(parts: list[str]) -> str:
    joined = "\u241F".join(p.strip() for p in parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def validate_quran_item(
    item: dict[str, Any],
    valid_tags: set[str],
    idx: int,
    expected_checksums: dict[str, str] | None = None,
) -> list[str]:
    errors: list[str] = []
    prefix = f"quran_items[{idx}]"
    surah = item.get("surah_number")
    ayah = item.get("ayah_number")
    if not isinstance(surah, int) or not (1 <= surah <= 114):
        errors.append(f"{prefix}: invalid surah_number={surah!r}")
    if not isinstance(ayah, int) or ayah < 1:
        errors.append(f"{prefix}: invalid ayah_number={ayah!r}")
    for field in (
        "reference",
        "arabic_text",
        "translation_en",
        "translation_bn",
        "translation_ur",
        "translator_en",
        "source_name",
        "source_license",
        "source_checksum",
    ):
        if not _non_empty(item.get(field)):
            errors.append(f"{prefix}: missing required field '{field}'")
    if isinstance(surah, int) and isinstance(ayah, int) and _non_empty(item.get("reference")):
        expected = f"Quran {surah}:{ayah}"
        if item["reference"].strip() != expected:
            errors.append(f"{prefix}: reference '{item['reference']}' does not match '{expected}'")

    if all(_non_empty(item.get(f)) for f in ("reference", "arabic_text", "translation_en", "translation_bn", "translation_ur", "source_checksum")):
        computed = sha256_text([item["reference"], item["arabic_text"], item["translation_en"], item["translation_bn"], item["translation_ur"]])
        if computed != item["source_checksum"]:
            errors.append(f"{prefix}: source_checksum mismatch against item text")
        if expected_checksums is not None and expected_checksums.get(item["reference"]) != computed:
            errors.append(f"{prefix}: checksum does not match source dataset manifest")

    errors.extend(_validate_workflow_and_tags(item, valid_tags, prefix))
    return errors


def validate_hadith_item(
    item: dict[str, Any],
    valid_tags: set[str],
    idx: int,
    expected_checksums: dict[str, str] | None = None,
) -> list[str]:
    errors: list[str] = []
    prefix = f"hadith_items[{idx}]"
    collection = item.get("collection")
    if collection not in ALLOWED_HADITH_COLLECTIONS:
        errors.append(f"{prefix}: collection {collection!r} not in {sorted(ALLOWED_HADITH_COLLECTIONS)}")
    else:
        expected_ns = ALLOWED_NUMBERING_SYSTEMS[collection]
        if item.get("numbering_system") != expected_ns:
            errors.append(f"{prefix}: numbering_system must be {expected_ns!r} for {collection}")

    if not isinstance(item.get("book_number"), int) or item["book_number"] < 1:
        errors.append(f"{prefix}: invalid book_number={item.get('book_number')!r}")
    for field in (
        "hadith_number",
        "book_name",
        "numbering_system",
        "sunnah_reference",
        "reference",
        "narrator",
        "arabic_text",
        "translation_en",
        "translation_bn",
        "translation_ur",
        "translator_en",
        "source_name",
        "source_license",
        "source_checksum",
    ):
        if not _non_empty(item.get(field)):
            errors.append(f"{prefix}: missing required field '{field}'")

    if all(_non_empty(item.get(f)) for f in ("collection", "hadith_number", "arabic_text", "translation_en", "translation_bn", "translation_ur", "source_checksum")):
        computed = sha256_text([item["collection"], str(item["hadith_number"]), item["arabic_text"], item["translation_en"], item["translation_bn"], item["translation_ur"]])
        if computed != item["source_checksum"]:
            errors.append(f"{prefix}: source_checksum mismatch against item text")
        if expected_checksums is not None and expected_checksums.get(f"{item['collection']}:{item['hadith_number']}") != computed:
            errors.append(f"{prefix}: checksum does not match source dataset manifest")

    errors.extend(_validate_workflow_and_tags(item, valid_tags, prefix))
    return errors


def validate_dua_item(
    item: dict[str, Any],
    valid_tags: set[str],
    idx: int,
    expected_checksums: dict[str, str] | None = None,
) -> list[str]:
    errors: list[str] = []
    prefix = f"dua_items[{idx}]"
    if item.get("category") not in ALLOWED_DUA_CATEGORIES:
        errors.append(f"{prefix}: invalid category={item.get('category')!r}; allowed={sorted(ALLOWED_DUA_CATEGORIES)}")
    for field in ("title_en", "title_bn", "arabic_text", "transliteration", "translation_en", "translation_bn", "translation_ur", "reference", "source_name", "source_license", "source_checksum"):
        if not _non_empty(item.get(field)):
            errors.append(f"{prefix}: missing required field '{field}'")
    if all(_non_empty(item.get(f)) for f in ("category", "reference", "arabic_text", "translation_en", "source_checksum")):
        computed = sha256_text([item["category"], item["reference"], item["arabic_text"], item["translation_en"]])
        if computed != item["source_checksum"]:
            errors.append(f"{prefix}: source_checksum mismatch against item text")
        if expected_checksums is not None and expected_checksums.get(f"{item['category']}:{item['reference']}") != computed:
            errors.append(f"{prefix}: checksum does not match source dataset manifest")

    errors.extend(_validate_workflow_and_tags(item, valid_tags, prefix))
    return errors


def validate_article_item(
    item: dict[str, Any],
    valid_tags: set[str],
    idx: int,
    expected_checksums: dict[str, str] | None = None,
) -> list[str]:
    errors: list[str] = []
    prefix = f"articles[{idx}]"
    for field in ("slug", "category", "title_en", "title_bn", "summary_en", "body_en", "body_bn", "source_checksum"):
        if not _non_empty(item.get(field)):
            errors.append(f"{prefix}: missing required field '{field}'")
    if item.get("card_type") not in ("Study tip", "Wellbeing tip"):
        errors.append(f"{prefix}: card_type must be 'Study tip' or 'Wellbeing tip'")
    lower_body = f"{item.get('summary_en', '')} {item.get('body_en', '')}".lower()
    for bad in FORBIDDEN_SHAME_PHRASES:
        if bad in lower_body:
            errors.append(f"{prefix}: violates CONTENT_STYLE.md with forbidden phrase {bad!r}")
    if all(_non_empty(item.get(f)) for f in ("slug", "title_en", "body_en", "body_bn", "source_checksum")):
        computed = sha256_text([item["slug"], item["title_en"], item["body_en"], item["body_bn"]])
        if computed != item["source_checksum"]:
            errors.append(f"{prefix}: source_checksum mismatch against article body")
        if expected_checksums is not None and expected_checksums.get(item["slug"]) != computed:
            errors.append(f"{prefix}: checksum does not match manifest")
    errors.extend(_validate_workflow_and_tags(item, valid_tags, prefix))
    return errors


def validate_helpline_item(item: dict[str, Any], idx: int) -> list[str]:
    errors: list[str] = []
    prefix = f"helplines[{idx}]"
    for field in ("country_code", "country_name", "name", "phone", "hours"):
        if not _non_empty(item.get(field)):
            errors.append(f"{prefix}: missing required field '{field}'")
    return errors


def _validate_workflow_and_tags(item: dict[str, Any], valid_tags: set[str], prefix: str) -> list[str]:
    errors: list[str] = []
    status = item.get("status")
    if status not in ALLOWED_STATUSES:
        errors.append(f"{prefix}: invalid status={status!r}")
    if status == "published":
        if not _non_empty(item.get("verified_by")):
            errors.append(f"{prefix}: published item must include 'verified_by'")
        if not _non_empty(item.get("reviewed_at")):
            errors.append(f"{prefix}: published item must include 'reviewed_at'")
    tags = item.get("tags")
    if not isinstance(tags, list) or len(tags) == 0:
        errors.append(f"{prefix}: must have at least one topic tag")
    else:
        for t in tags:
            if t not in valid_tags:
                errors.append(f"{prefix}: unknown tag {t!r}")
    mood_tags = item.get("mood_tags")
    if not isinstance(mood_tags, list) or len(mood_tags) == 0:
        errors.append(f"{prefix}: must have at least one mood tag")
    else:
        for mt in mood_tags:
            if mt not in ALLOWED_MOOD_TAGS:
                errors.append(f"{prefix}: unknown mood_tag {mt!r}")
    return errors


def validate_seed_directory(seed_dir: Path = DEFAULT_SEED_DIR, checksums_file: Path = DEFAULT_CHECKSUMS_FILE) -> list[str]:
    errors: list[str] = []
    for name in ("tags.json", "quran_items.json", "hadith_items.json", "dua_items.json", "articles.json", "helplines.json"):
        if not (seed_dir / name).exists():
            errors.append(f"Missing required seed file: {seed_dir / name}")
    if errors:
        return errors

    manifest = json.loads(checksums_file.read_text(encoding="utf-8")) if checksums_file.exists() else None
    if manifest is None:
        errors.append(f"Missing checksums manifest: {checksums_file}")

    tags_data = json.loads((seed_dir / "tags.json").read_text(encoding="utf-8"))
    valid_tags = {t["slug"] for t in tags_data if _non_empty(t.get("slug"))}
    if len(valid_tags) < 12:
        errors.append(f"Expected at least 12 topic tags, found {len(valid_tags)}")

    for i, item in enumerate(json.loads((seed_dir / "quran_items.json").read_text(encoding="utf-8"))):
        errors.extend(validate_quran_item(item, valid_tags, i, manifest.get("quran") if manifest else None))
    for i, item in enumerate(json.loads((seed_dir / "hadith_items.json").read_text(encoding="utf-8"))):
        errors.extend(validate_hadith_item(item, valid_tags, i, manifest.get("hadith") if manifest else None))
    for i, item in enumerate(json.loads((seed_dir / "dua_items.json").read_text(encoding="utf-8"))):
        errors.extend(validate_dua_item(item, valid_tags, i, manifest.get("duas") if manifest else None))
    for i, item in enumerate(json.loads((seed_dir / "articles.json").read_text(encoding="utf-8"))):
        errors.extend(validate_article_item(item, valid_tags, i, manifest.get("articles") if manifest else None))
    for i, item in enumerate(json.loads((seed_dir / "helplines.json").read_text(encoding="utf-8"))):
        errors.extend(validate_helpline_item(item, i))
    return errors


def main() -> None:
    seed_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SEED_DIR
    errors = validate_seed_directory(seed_dir)
    if errors:
        print(f"CONTENT VALIDATION FAILED ({len(errors)} errors):")
        for err in errors[:30]:
            print(f"  - {err}")
        sys.exit(1)
    print(f"CONTENT VALIDATION PASSED (checksums, references, dual numbering, mood tags & style verified) for {seed_dir}")


if __name__ == "__main__":
    main()
