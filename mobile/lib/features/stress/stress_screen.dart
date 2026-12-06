import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/providers/app_providers.dart';
import 'package:study_buddy/core/safety/crisis_detector.dart';
import 'package:study_buddy/core/theme/app_theme.dart';

class StressScreen extends ConsumerStatefulWidget {
  const StressScreen({super.key});

  @override
  ConsumerState<StressScreen> createState() => _StressScreenState();
}

class _StressScreenState extends ConsumerState<StressScreen> {
  // 10-second mood check-in
  int _moodScore = 3;
  String _emotion = 'anxious';
  final _moodNoteController = TextEditingController();

  // Overwhelmed Islamic conversational flow
  final _overwhelmedController = TextEditingController();
  ({
    String reply,
    List<String> steps,
    Map<String, dynamic>? ayah,
    Map<String, dynamic>? hadith,
    Map<String, dynamic>? dua,
    Map<String, dynamic>? tip,
    String lang,
  })? _guidance;

  // Dhikr counter
  int _dhikrCount = 0;

  // Breathing animation
  bool _breathingActive = false;
  String _breathPhase = 'Inhale slowly (4s)';
  Timer? _breathTimer;

  // Checklists
  final Map<String, bool> _checklists = {
    'Night before: Pack ID, pens & sleep 7h after Isha': false,
    'Pre-exam: Make wudu & pray 2 rakat with calm heart': false,
    'Exam hall: Say Bismillah & Rabbi yassir wa la tuassir': false,
    '5-4-3-2-1 Grounding: Notice 5 things you see, 4 feel, 3 hear': false,
  };

  @override
  void dispose() {
    _moodNoteController.dispose();
    _overwhelmedController.dispose();
    _breathTimer?.cancel();
    super.dispose();
  }

  void _toggleBreathing() {
    if (_breathingActive) {
      _breathTimer?.cancel();
      setState(() => _breathingActive = false);
      return;
    }
    var step = 0;
    const phases = ['Inhale slowly (4s)', 'Hold gently (4s)', 'Exhale slowly (6s)'];
    setState(() {
      _breathingActive = true;
      _breathPhase = phases[0];
    });
    _breathTimer = Timer.periodic(const Duration(seconds: 4), (_) {
      step = (step + 1) % phases.length;
      if (mounted) setState(() => _breathPhase = phases[step]);
    });
  }

  void _runOverwhelmedFlow() {
    final msg = _overwhelmedController.text.trim();
    if (CrisisDetector.containsCrisisSignal(msg)) {
      _overwhelmedController.clear();
      context.push('/safety');
      return;
    }
    final lang = CrisisDetector.detectLanguage(msg.isEmpty ? ref.read(settingsProvider).language : msg);
    final topic = CrisisDetector.inferTopic(msg);
    final direct = CrisisDetector.buildDirectGuidance(topic: topic, language: lang);
    final store = ref.read(localStoreProvider);

    final inferredMood = switch (topic) {
      'exam_anxiety' || 'overwhelm' => 'anxious',
      'procrastination' || 'focus' => 'procrastinating',
      'failure_or_low_grades' || 'consistency' => 'discouraged',
      'burnout_rest' => 'tired',
      _ => 'overwhelmed',
    };

    Map<String, dynamic>? pickByTagOrMood(List<Map<String, dynamic>> list) {
      for (final item in list) {
        final moodTags = (item['mood_tags'] as List<dynamic>? ?? []).cast<String>();
        final tags = (item['tags'] as List<dynamic>? ?? []).cast<String>();
        if (moodTags.contains(inferredMood) || tags.contains(topic)) return item;
      }
      return list.isNotEmpty ? list.first : null;
    }

    setState(() {
      _guidance = (
        reply: direct.reply,
        steps: direct.steps,
        ayah: pickByTagOrMood(store.quranItems),
        hadith: pickByTagOrMood(store.hadithItems),
        dua: pickByTagOrMood(store.duaItems),
        tip: pickByTagOrMood(store.articles),
        lang: lang,
      );
    });
  }

  Future<void> _saveMoodCheckin() async {
    final note = _moodNoteController.text.trim();
    if (CrisisDetector.containsCrisisSignal(note)) {
      _moodNoteController.clear();
      context.push('/safety');
      return;
    }
    await ref.read(wellbeingProvider.notifier).addMood(_moodScore, _emotion, 6 - _moodScore, note);
    _moodNoteController.clear();
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Check-in saved gently.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final wellbeing = ref.watch(wellbeingProvider);
    final store = ref.watch(localStoreProvider);
    final settings = ref.watch(settingsProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.t('wellbeing')),
        actions: [
          IconButton(
            tooltip: l10n.t('journal'),
            icon: const Icon(Icons.lock_outline),
            onPressed: () => context.push('/journal'),
          ),
          IconButton(
            tooltip: l10n.t('safety'),
            icon: const Icon(Icons.health_and_safety_outlined),
            onPressed: () => context.push('/safety'),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // "I Feel Overwhelmed" direct Islamic support card
          Card(
            color: const Color(0xFFE7F1EC),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(l10n.t('overwhelmedBtn'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 6),
                  const Text('Tell me what is stressing you (English or বাংলা). Short, direct Islamic guidance.'),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _overwhelmedController,
                    decoration: const InputDecoration(
                      hintText: 'e.g. Exam tomorrow and I cannot focus / কাল পরীক্ষা, খুব ভয় লাগছে',
                    ),
                  ),
                  const SizedBox(height: 10),
                  FilledButton(
                    onPressed: _runOverwhelmedFlow,
                    child: const Text('Get Calm Islamic Guidance'),
                  ),
                  if (_guidance != null) ...[
                    const SizedBox(height: 12),
                    Container(
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12)),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(_guidance!.reply, style: const TextStyle(fontWeight: FontWeight.w600, height: 1.45)),
                          const SizedBox(height: 8),
                          for (final step in _guidance!.steps)
                            Padding(
                              padding: const EdgeInsets.only(bottom: 4),
                              child: Text('• $step'),
                            ),
                          if (_guidance!.ayah != null) ...[
                            const Divider(),
                            Text(
                              _guidance!.ayah!['arabic_text'] as String,
                              textDirection: TextDirection.rtl,
                              style: AppTheme.arabicTextStyle(context, fontSize: 18),
                            ),
                            Text(_guidance!.lang == 'bn'
                                ? _guidance!.ayah!['translation_bn'] as String
                                : _guidance!.ayah!['translation_en'] as String),
                            Text('${_guidance!.ayah!['reference']}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                          ],
                          if (_guidance!.hadith != null) ...[
                            const Divider(),
                            Text(_guidance!.lang == 'bn'
                                ? _guidance!.hadith!['translation_bn'] as String
                                : _guidance!.hadith!['translation_en'] as String),
                            Text('${_guidance!.hadith!['reference']}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                          ],
                          if (_guidance!.tip != null) ...[
                            const Divider(),
                            Container(
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(
                                color: const Color(0xFFF3EFE6),
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    _guidance!.tip!['card_type'] == 'wellbeing_tip' ? 'Wellbeing tip' : 'Study tip',
                                    style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold),
                                  ),
                                  const SizedBox(height: 2),
                                  Text(_guidance!.tip!['title'] as String? ?? '', style: const TextStyle(fontWeight: FontWeight.w600)),
                                  Text(_guidance!.tip!['summary'] as String? ?? ''),
                                ],
                              ),
                            ),
                          ],
                          if (settings.trustedContactName.trim().isNotEmpty) ...[
                            const SizedBox(height: 8),
                            Text(
                              'Need someone to talk to? Consider messaging ${settings.trustedContactName.trim()} or visiting Safety Support.',
                              style: const TextStyle(fontSize: 12, fontStyle: FontStyle.italic),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),

          // 10-Second Mood Check-in
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(l10n.t('moodCheckin'), style: const TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: [
                      for (final label in ['calm', 'hopeful', 'tired', 'anxious', 'overwhelmed'])
                        ChoiceChip(
                          label: Text(label),
                          selected: _emotion == label,
                          onSelected: (_) => setState(() => _emotion = label),
                        ),
                    ],
                  ),
                  Slider(
                    value: _moodScore.toDouble(),
                    min: 1,
                    max: 5,
                    divisions: 4,
                    label: 'Mood $_moodScore/5',
                    onChanged: (v) => setState(() => _moodScore = v.round()),
                  ),
                  TextField(
                    controller: _moodNoteController,
                    decoration: const InputDecoration(labelText: 'Short note (optional)'),
                  ),
                  const SizedBox(height: 8),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text('Recent check-ins: ${wellbeing.moods.length}'),
                      FilledButton(onPressed: _saveMoodCheckin, child: const Text('Save Check-in')),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          // Guided Breathing & Dhikr Counter
          Row(
            children: [
              Expanded(
                child: Card(
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      children: [
                        Text(l10n.t('breathing'), style: const TextStyle(fontWeight: FontWeight.bold)),
                        const SizedBox(height: 8),
                        AnimatedContainer(
                          duration: const Duration(milliseconds: 800),
                          width: _breathingActive ? 74 : 56,
                          height: _breathingActive ? 74 : 56,
                          decoration: const BoxDecoration(
                            shape: BoxShape.circle,
                            color: Color(0xFFE7F1EC),
                          ),
                          child: const Icon(Icons.air, color: AppTheme.primaryGreen),
                        ),
                        const SizedBox(height: 6),
                        Text(_breathPhase, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12)),
                        TextButton(
                          onPressed: _toggleBreathing,
                          child: Text(_breathingActive ? 'Stop' : 'Start'),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Card(
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      children: [
                        Text(l10n.t('dhikrCounter'), style: const TextStyle(fontWeight: FontWeight.bold)),
                        const SizedBox(height: 6),
                        const Text('SubhanAllah • Alhamdulillah', textAlign: TextAlign.center, style: TextStyle(fontSize: 11.5)),
                        Text('$_dhikrCount', style: Theme.of(context).textTheme.headlineMedium),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            FilledButton(onPressed: () => setState(() => _dhikrCount++), child: const Text('+1')),
                            IconButton(icon: const Icon(Icons.refresh), onPressed: () => setState(() => _dhikrCount = 0)),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),

          // Checklists & Grounding
          Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    child: Text(l10n.t('checklists'), style: const TextStyle(fontWeight: FontWeight.bold)),
                  ),
                  for (final key in _checklists.keys)
                    CheckboxListTile(
                      value: _checklists[key],
                      onChanged: (v) => setState(() => _checklists[key] = v ?? false),
                      title: Text(key, style: const TextStyle(fontSize: 13.5)),
                      dense: true,
                    ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          // Practical Advice Articles
          Text(l10n.t('articles'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          for (final art in store.articles)
            Card(
              margin: const EdgeInsets.only(bottom: 8),
              child: ExpansionTile(
                title: Text(settings.language == 'bn' ? (art['title_bn'] as String) : (art['title_en'] as String)),
                subtitle: Text('${art['read_time_minutes']} min read • ${art['category']}'),
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                    child: Text(settings.language == 'bn' ? (art['body_bn'] as String) : (art['body_en'] as String)),
                  ),
                ],
              ),
            ),
          const SizedBox(height: 12),
          Text(l10n.t('wellbeingDisclaimer'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
        ],
      ),
    );
  }
}
