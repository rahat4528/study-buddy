# Expert Review Plan & Reviewer Sign-Off Process (REVIEW_PLAN.md)

**MANDATORY RULE 6**: Nothing is marked `published` for public release without recorded reviewer sign-off from the appropriate domain expert.

## Dual Reviewer Tracks

### Track A — Qualified Islamic Scholar Reviewer (`scholar_reviewer`)
- **Scope**: All `quran_items`, `hadith_items`, `dua_items`, topic tags, mood tags on religious items, and translator/numbering attributions.
- **Checks**:
  1. Quran Arabic text matches Tanzil Uthmani verbatim (`content/checksums.json`).
  2. Hadith items belong strictly to **Sahih al-Bukhari** (`Fath al-Bari` numbering) or **Sahih Muslim** (`Muhammad Fu'ad Abd al-Baqi` numbering) with matching `sunnah.com` `book:hadith` reference and full unclipped text.
  3. Duas come strictly from the Quran or Sahih Bukhari/Muslim and use only accurate general labels (`before_beginning_work`, `for_increase_in_knowledge`, `for_ease_in_difficulty`, `for_anxiety_and_worry`, `for_reliance_on_allah`)—never `"for exams"` or `"for results"`.
  4. Zero AI-authored tafsir, commentary, or fatwa language appears anywhere.

### Track B — Licensed Counselor / Psychologist Reviewer (`wellbeing_reviewer`)
- **Scope**: All wellbeing & study advice `articles` / tip cards, "I feel overwhelmed" practical steps, Safety Screen copy, trusted-contact prompt, and English/Bengali/Banglish crisis keyword lists.
- **Checks**:
  1. Tone complies with `docs/CONTENT_STYLE.md` (zero shame, zero guilt, zero implication that distress equals weak faith).
  2. Help-seeking (trusted adult, counselor, doctor, emergency services) is normalized and encouraged.
  3. Crisis Safety Screen never blocks the user, never mentions self-harm methods, and includes the generic emergency fallback.
  4. Limitations of keyword detection are stated accurately (`docs/SAFETY.md`).

## Reviewer Pack Workflow
- **Release 1 (Offline)**: Run `python content/scripts/export_reviewer_pack.py` to generate:
  - `content/reviewer_pack/reviewer_pack.csv` (spreadsheet sign-off sheet)
  - `content/reviewer_pack/reviewer_pack.pdf` (printable review packet for offline scholar & counselor sign-off)
- **Release 2 (Connected)**: Both `scholar_reviewer` and `wellbeing_reviewer` sign in to the Next.js Admin Panel and transition items through `draft -> reviewed -> published` with recorded `verified_by` and `reviewed_at` audit logs.
