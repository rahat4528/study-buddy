#!/usr/bin/env python3
"""
Exports the Study Buddy Expert Reviewer Pack (CSV + printable PDF) per Rule 6:
- Track A (scholar_reviewer): Quran, Hadith, Duas, topic tags, mood tags
- Track B (wellbeing_reviewer): Study & Wellbeing tip cards, safety copy & helplines
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
SEED_DIR = ROOT_DIR / "content" / "seed"
OUT_DIR = ROOT_DIR / "content" / "reviewer_pack"


def _escape_pdf_text(s: str) -> str:
    ascii_safe = s.encode("ascii", errors="replace").decode("ascii")
    return ascii_safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def write_simple_pdf(lines: list[str], out_path: Path) -> None:
    """Zero-dependency pure-Python multi-page PDF 1.4 generator."""
    lines_per_page = 46
    pages = [lines[i : i + lines_per_page] for i in range(0, max(1, len(lines)), lines_per_page)]
    objects: list[bytes] = []

    # 1: Catalog, 2: Pages, 3: Font
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    page_obj_nums = [4 + idx * 2 for idx in range(len(pages))]
    kids = " ".join(f"{n} 0 R" for n in page_obj_nums)
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode("ascii"))
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    for idx, page_lines in enumerate(pages):
        page_num = 4 + idx * 2
        content_num = page_num + 1
        stream_cmds = ["BT", "/F1 9 Tf", "40 760 Td", "14 TL"]
        for line in page_lines:
            stream_cmds.append(f"({_escape_pdf_text(line[:105])}) Tj T*")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("ascii")

        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_num} 0 R >>".encode("ascii")
        )
        objects.append(f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii") + stream_bytes + b"\nendstream")

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{idx} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    out_path.write_bytes(bytes(pdf))


def export_reviewer_pack() -> tuple[Path, Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    quran = json.loads((SEED_DIR / "quran_items.json").read_text(encoding="utf-8"))
    hadith = json.loads((SEED_DIR / "hadith_items.json").read_text(encoding="utf-8"))
    duas = json.loads((SEED_DIR / "dua_items.json").read_text(encoding="utf-8"))
    articles = json.loads((SEED_DIR / "articles.json").read_text(encoding="utf-8"))
    helplines = json.loads((SEED_DIR / "helplines.json").read_text(encoding="utf-8"))

    csv_path = OUT_DIR / "reviewer_pack.csv"
    rows: list[dict[str, str]] = []
    for q in quran:
        rows.append({
            "reviewer_track": "scholar_reviewer",
            "item_type": "quran",
            "reference": q["reference"],
            "numbering_or_category": f"Surah {q['surah_number']}:{q['ayah_number']} ({q['translator_en']})",
            "english_summary": q["translation_en"][:200],
            "tags": ",".join(q["tags"]),
            "mood_tags": ",".join(q["mood_tags"]),
            "checksum": q["source_checksum"],
            "sign_off_status": "PENDING_REVIEW",
            "reviewer_name_and_date": "",
        })
    for h in hadith:
        rows.append({
            "reviewer_track": "scholar_reviewer",
            "item_type": "hadith",
            "reference": f"{h['reference']} | {h['sunnah_reference']}",
            "numbering_or_category": f"{h['collection']} ({h['numbering_system']})",
            "english_summary": h["translation_en"][:200],
            "tags": ",".join(h["tags"]),
            "mood_tags": ",".join(h["mood_tags"]),
            "checksum": h["source_checksum"],
            "sign_off_status": "PENDING_REVIEW",
            "reviewer_name_and_date": "",
        })
    for d in duas:
        rows.append({
            "reviewer_track": "scholar_reviewer",
            "item_type": "dua",
            "reference": d["reference"],
            "numbering_or_category": d["category"],
            "english_summary": f"{d['title_en']} — {d['translation_en'][:140]}",
            "tags": ",".join(d["tags"]),
            "mood_tags": ",".join(d["mood_tags"]),
            "checksum": d["source_checksum"],
            "sign_off_status": "PENDING_REVIEW",
            "reviewer_name_and_date": "",
        })
    for a in articles:
        rows.append({
            "reviewer_track": "wellbeing_reviewer",
            "item_type": a["card_type"],
            "reference": a["slug"],
            "numbering_or_category": a["category"],
            "english_summary": f"{a['title_en']} — {a['summary_en']}",
            "tags": ",".join(a["tags"]),
            "mood_tags": ",".join(a["mood_tags"]),
            "checksum": a["source_checksum"],
            "sign_off_status": "PENDING_REVIEW",
            "reviewer_name_and_date": "",
        })

    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    pdf_lines = [
        "STUDY BUDDY - EXPERT REVIEWER PACK (Printable Sign-Off Sheet)",
        "======================================================================",
        f"Summary: {len(quran)} Quran | {len(hadith)} Hadith | {len(duas)} Duas | {len(articles)} Study/Wellbeing Tips | {len(helplines)} Helplines",
        "Track A: Qualified Islamic Scholar Review (Quran, Bukhari/Muslim Hadith, Duas, Tags)",
        "Track B: Licensed Counselor / Psychologist Review (Wellbeing Tips, Safety Copy, Helplines)",
        "",
    ]
    for r in rows:
        pdf_lines.append(f"[{r['reviewer_track']}] ({r['item_type']}) {r['reference']}")
        pdf_lines.append(f"   Tags: {r['tags']} | Moods: {r['mood_tags']} | Checksum: {r['checksum'][:12]}...")
        pdf_lines.append(f"   Text: {r['english_summary'][:90]}")
        pdf_lines.append("   Sign-off: [ ] Approved  [ ] Needs Edit   Reviewer: ________________ Date: _________")

    pdf_path = OUT_DIR / "reviewer_pack.pdf"
    write_simple_pdf(pdf_lines, pdf_path)
    print(f"Exported Reviewer Pack CSV ({len(rows)} items) -> {csv_path}")
    print(f"Exported Printable Reviewer Pack PDF -> {pdf_path}")
    return csv_path, pdf_path


if __name__ == "__main__":
    export_reviewer_pack()
