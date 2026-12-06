# Mental Health Safety Protocol (SAFETY.md)

## Scope & Boundaries
- Study Buddy provides **general exam wellbeing support and study organization** — it is **NOT** a clinical tool, diagnostic service, therapy, or emergency responder.
- This disclaimer is shown clearly during **Onboarding** and permanently accessible in **Settings**.
- Study Buddy does **NOT** issue fatwas or religious rulings. Relevant screens display: *"For religious rulings, consult a qualified scholar."*

## Always-Reachable Support
- A **"Need support now?"** button is visible on **Home** and **Settings** at all times, opening the calm Safety Screen immediately.

## Crisis Detection & Limitations
### Trigger Surfaces
Crisis signal screening runs locally and immediately on:
1. Private journal entries (before saving)
2. Daily mood check-in optional notes
3. "I feel overwhelmed" free-text inputs

### Bilingual Signal Detection (English, Bengali & Transliterated Bengali)
- Deterministic keyword and phrase matching in English, Unicode Bengali script (`আত্মহত্যা`, `মরে যেতে চাই`, `বেঁচে থেকে লাভ নেই`, etc.), and transliterated Bengali (`more jete chai`, `nijeke shesh`, `beche theke lav nei`, etc.).
- **Known Limitations (IMPORTANT)**: Keyword and phrase matching is **imperfect** and can miss indirect, coded, misspelled, or regional phrasing, or trigger on non-crisis idioms. It must **never** be presented as complete or as a substitute for human help. That is why the **"Need support now?"** button is always visible regardless of whether any keyword matched.

### Mandatory Safety Behavior
1. **Immediate Calm Safety Screen**:
   - Gentle, non-judgmental, compassionate message (never blocks the user, never shames, never gives method information)
   - Clear encouragement to speak with a trusted person (parent, friend, teacher, counselor) or emergency services right now
   - **Country-configurable helplines** stored in the database and editable in the Admin Panel (never hardcoded in app binaries)
   - **Always-visible generic fallback**: *"If you are in immediate danger, contact your local emergency services right now."*
2. **Minimum Data Handling**:
   - Do **NOT** store or upload crisis text when a crisis signal is detected.
   - Do **NOT** log raw user input to server logs or crash reporters.
