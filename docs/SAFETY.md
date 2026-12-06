# Mental Health Safety Protocol (SAFETY.md)

## Scope & Boundaries
- Study Buddy provides **general exam wellbeing support, study organization, and Islamic spiritual encouragement**.
- It is **NOT** a clinical tool, diagnostic service, emergency responder, or substitute for licensed mental health care.
- This disclaimer is shown clearly during **Onboarding** and permanently accessible in **Settings**.
- Study Buddy does **NOT** issue fatwas or religious rulings. Relevant screens display: *"For religious rulings, consult a qualified scholar."*

## Crisis Detection & Immediate Safety Screen

### Trigger Surfaces
Crisis signal screening runs automatically on:
1. Encrypted journal entries (on-device before saving AND on the backend API)
2. Daily mood check-in optional notes
3. "I feel overwhelmed" free-text inputs
4. Optional AI retrieval queries (when feature flag is enabled)
5. Direct manual access from **Settings -> Crisis Support & Helplines** and quick help link in Wellbeing screens

### Bilingual Signal Detection (English & Bengali)
- Deterministic, transparent keyword and phrase matching (never opaque ML guesswork) in:
  - **English**: self-harm, suicide, ending life, wanting to die, hopelessness/no point living phrases
  - **Bengali (Unicode script)**: আত্মহত্যা, মরে যেতে চাই, বেঁচে থেকে লাভ নেই, নিজেকে শেষ, নিজেকে আঘাত, আর পারছি না বেঁচে থাকতে, জীবন শেষ, বাঁচার ইচ্ছা নেই
  - **Transliterated Bengali (Banglish)**: `more jete chai`, `nijeke shesh`, `beche theke lav nei`, `atmahatya`, `bachar iccha nei`

### Mandatory Safety Rules When Triggered
1. **Immediate Calm Intervention**: Display the calm Safety Screen immediately with:
   - Gentle, non-judgmental, compassionate message (zero shame, zero guilt, zero lecturing)
   - Clear encouragement to reach out to a trusted person (parent, friend, teacher, counselor) right now
   - Country-configurable emergency & crisis helpline list fetched from the database (and cached offline on-device) with one-tap call/copy actions
2. **Minimum Data Handling**:
   - Do **NOT** store the crisis text in the journal database or analytics tables.
   - Do **NOT** log the user's raw text to server logs or crash reporters.
   - Do **NOT** provide any self-harm method information or triggering content.
3. **Admin Helpline Management**:
   - Helplines are stored in the `helplines` database table grouped by ISO country code (`BD`, `US`, `GB`, `CA`, `MY`, `PK`, `IN`, `INTL`) and editable via the Admin Panel without needing an app update.
   - A curated offline fallback copy is bundled in the Flutter app so crisis numbers remain available even with zero internet connection.
