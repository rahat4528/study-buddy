"""
Strict Content Validation Script for Study Buddy.

Enforces Non-Negotiable Rules 1, 2, and 3:
- Rejects any Quran item missing surah_number, ayah_number, reference, Arabic text,
  or English/Bengali/Urdu translations, or source attribution/license.
- Rejects any Hadith item not from 'Sahih al-Bukhari' or 'Sahih Muslim', or missing
  book_number, hadith_number, narrator, reference, Arabic text, or translations.
- Rejects any Dua item missing reference, Arabic text, translations, or valid category.
- Rejects any item with an invalid workflow status or unknown topic tag.
- Rejects any published item missing verified_by or reviewed_at.

Exit code 0 on success, 1 on any validation failure.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ALLOWED_STATUSES = {"draft", "reviewed", "published"}
ALLOWED_HADITH_COLLECTIONS = {"Sahih al-Bukhari", "Sahih Muslim"}
ALLOWED_DUA_CATEGORIES = {
    "before_study",
    "increase_knowledge",
    "ease_difficulty",
    "exam_hall",
    "anxiety",
    "after_results",
}

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_SEED_DIR = ROOT_DIR / "content" / "seed"


def _non_empty(val: Any) -> bool:
    return isinstance(val, str) and len(val.strip()) > 0


def validate_quran_item(item: dict[str, Any], valid_tags: set[str], idx: int) -> list[str]:
    errors: list[str] = []
    prefix = f"quran_items[{idx}]"
    surah = item.get("surah_number")
    ayah = item.get("ayah_number")
    if not isinstance(surah, int) or not (1 <= surah <= 114):
        errors.append(f"{prefix}: invalid surah_number={surah!r}")
    if not isinstance(ayah, int) or ayah < 1:
        errors.append(f"{prefix}: invalid ayah_number={ayah!r}")
    for field in ("reference", "arabic_text", "translation_en", "translation_bn", "translation_ur", "source_name", "source_license"):
        if not _non_empty(item.get(field)):
            errors.append(f"{prefix}: missing required field '{field}'")
    if isinstance(surah, int) and isinstance(ayah, int) and _non_empty(item.get("reference")):
        expected = f"Quran {surah}:{ayah}"
        if item["reference"].strip() != expected:
            errors.append(f"{prefix}: reference '{item['reference']}' does not match '{expected}'")
    errors.extend(_validate_workflow_and_tags(item, valid_tags, prefix))
    return errors


def validate_hadith_item(item: dict[str, Any], valid_tags: set[str], idx: int) -> list[str]:
    errors: list[str] = []
    prefix = f"hadith_items[{idx}]"
    collection = item.get("collection")
    if collection not in ALLOWED_HADITH_COLLECTIONS:
        errors.append(f"{prefix}: collection {collection!r} not in {sorted(ALLOWED_HADITH_COLLECTIONS)}")
    if not isinstance(item.get("book_number"), int) or item["book_number"] < 1:
        errors.append(f"{prefix}: invalid book_number={item.get('book_number')!r}")
    for field in (
        "hadith_number",
        "book_name",
        "reference",
        "narrator",
        "arabic_text",
        "translation_en",
        "translation_bn",
        "translation_ur",
        "source_name",
        "source_license",
    ):
        if not _non_empty(item.get(field)):
            errors.append(f"{prefix}: missing required field '{field}'")
    errors.extend(_validate_workflow_and_tags(item, valid_tags, prefix))
    return errors


def validate_dua_item(item: dict[str, Any], valid_tags: set[str], idx: int) -> list[str]:
    errors: list[str] = []
    prefix = f"dua_items[{idx}]"
    if item.get("category") not in ALLOWED_DUA_CATEGORIES:
        errors.append(f"{prefix}: invalid category={item.get('category')!r}")
    for field in (
        "title_en",
        "title_bn",
        "arabic_text",
        "transliteration",
        "translation_en",
        "translation_bn",
        "translation_ur",
        "reference",
        "source_name",
        "source_license",
    ):
        if not _non_empty(item.get(field)):
            errors.append(f"{prefix}: missing required field '{field}'")
    errors.extend(_validate_workflow_and_tags(item, valid_tags, prefix))
    return errors


def validate_article_item(item: dict[str, Any], valid_tags: set[str], idx: int) -> list[str]:
    errors: list[str] = []
    prefix = f"articles[{idx}]"
    for field in ("slug", "category", "title_en", "title_bn", "summary_en", "body_en", "body_bn"):
        if not _non_empty(item.get(field)):
            errors.append(f"{prefix}: missing required field '{field}'")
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
        errors.append(f"{prefix}: invalid workflow status={status!r}")
    if status in {"reviewed", "published"}:
        if not _non_empty(item.get("verified_by")):
            errors.append(f"{prefix}: status '{status}' requires 'verified_by'")
        if not _non_empty(item.get("reviewed_at")):
            errors.append(f"{prefix}: status '{status}' requires 'reviewed_at'")
    tags = item.get("tags")
    if not isinstance(tags, list) or len(tags) == 0:
        errors.append(f"{prefix}: must have at least one topic tag")
    else:
        for t in tags:
            if t not in valid_tags:
                errors.append(f"{prefix}: unknown tag '{t}'")
    return errors


def validate_seed_directory(seed_dir: Path = DEFAULT_SEED_DIR) -> list[str]:
    errors: list[str] = []
    required_files = [
        "tags.json",
        "quran_items.json",
        "hadith_items.json",
        "dua_items.json",
        "articles.json",
        "helplines.json",
    ]
    for fname in required_files:
        if not (seed_dir / fname).exists():
            errors.append(f"Missing required seed file: {fname}")
    if errors:
        return errors

    tags = json.loads((seed_dir / "tags.json").read_text(encoding="utf-8"))
    valid_tags = {t["slug"] for t in tags if _non_empty(t.get("slug"))}
    if len(valid_tags) < 11:
        errors.append(f"Expected at least 11 topic tags, found {len(valid_tags)}")

    quran = json.loads((seed_dir / "quran_items.json").read_text(encoding="utf-8"))
    if not quran:
        errors.append("quran_items.json is empty")
    for i, item in enumerate(quran):
        errors.extend(validate_quran_item(item, valid_tags, i))

    hadith = json.loads((seed_dir / "hadith_items.json").read_text(encoding="utf-8"))
    if not hadith:
        errors.append("hadith_items.json is empty")
    for i, item in enumerate(hadith):
        errors.extend(validate_hadith_item(item, valid_tags, i))

    duas = json.loads((seed_dir / "dua_items.json").read_text(encoding="utf-8"))
    if not duas:
        errors.append("dua_items.json is empty")
    for i, item in enumerate(duas):
        errors.extend(validate_dua_item(item, valid_tags, i))

    articles = json.loads((seed_dir / "articles.json").read_text(encoding="utf-8"))
    if not articles:
        errors.append("articles.json is empty")
    for i, item in enumerate(articles):
        errors.extend(validate_article_item(item, valid_tags, i))

    helplines = json.loads((seed_dir / "helplines.json").read_text(encoding="utf-8"))
    if not helplines:
        errors.append("helplines.json is empty")
    for i, item in enumerate(helplines):
        errors.extend(validate_helpline_item(item, i))

    return errors


def main() -> int:
    seed_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SEED_DIR
    errors = validate_seed_directory(seed_dir)
    if errors:
        print(f"CONTENT VALIDATION FAILED ({len(errors)} errors):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(f"CONTENT VALIDATION PASSED for {seed_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
