import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/providers/app_providers.dart';
import 'package:study_buddy/core/theme/app_theme.dart';
import 'package:study_buddy/core/widgets/share_card_sheet.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  String _pickTranslation(Map<String, dynamic> item, String lang) {
    return switch (lang) {
      'bn' => (item['translation_bn'] as String?) ?? item['translation_en'] as String,
      'ur' => (item['translation_ur'] as String?) ?? item['translation_en'] as String,
      _ => item['translation_en'] as String,
    };
  }

  Map<String, dynamic>? _pickDaily(List<Map<String, dynamic>> items) {
    if (items.isEmpty) return null;
    final dayIdx = DateTime.now().difference(DateTime(2026, 1, 1)).inDays % items.length;
    return items[dayIdx];
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final settings = ref.watch(settingsProvider);
    final store = ref.watch(localStoreProvider);
    final favs = ref.watch(favoritesProvider);
    final planner = ref.watch(plannerProvider);

    final dailyAyah = _pickDaily(store.quranItems);
    final dailyHadith = _pickDaily(store.hadithItems);
    final dailyDua = _pickDaily(store.duaItems);
    final streak = ref.read(plannerProvider.notifier).computeStreakDays();

    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Assalamu Alaikum, ${settings.displayName}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            Text(l10n.t('subtitle'), style: Theme.of(context).textTheme.bodySmall),
          ],
        ),
        actions: [
          IconButton(
            tooltip: l10n.t('library'),
            icon: const Icon(Icons.menu_book_outlined),
            onPressed: () => context.push('/library'),
          ),
          IconButton(
            tooltip: l10n.t('duas'),
            icon: const Icon(Icons.volunteer_activism_outlined),
            onPressed: () => context.push('/duas'),
          ),
          IconButton(
            tooltip: l10n.t('safety'),
            icon: const Icon(Icons.health_and_safety_outlined, color: Color(0xFF1E6B4F)),
            onPressed: () => context.push('/safety'),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Immediate Need Support Now + Overwhelmed + Journal Strip (Rule 6)
          Row(
            children: [
              Expanded(
                child: FilledButton.icon(
                  onPressed: () => context.go('/wellbeing'),
                  icon: const Icon(Icons.spa_outlined),
                  label: Text(l10n.t('overwhelmedBtn')),
                ),
              ),
              const SizedBox(width: 8),
              OutlinedButton.icon(
                onPressed: () => context.push('/journal'),
                icon: const Icon(Icons.lock_outline),
                label: Text(l10n.t('journal')),
              ),
            ],
          ),
          const SizedBox(height: 8),
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              onPressed: () => context.push('/safety'),
              icon: const Icon(Icons.health_and_safety, color: Color(0xFF1E6B4F)),
              label: Text(l10n.t('needSupportNow')),
            ),
          ),
          const SizedBox(height: 14),

          // Niyyah & Why I Study card
          Card(
            color: const Color(0xFFE7F1EC),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(l10n.t('whyIStudy'), style: const TextStyle(fontWeight: FontWeight.bold)),
                      Chip(label: Text('Streak: $streak d')),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text('Niyyah: ${settings.niyyah}'),
                  const SizedBox(height: 4),
                  Text('Purpose: ${settings.whyIStudy}', style: Theme.of(context).textTheme.bodySmall),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          // Exam Countdowns
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(l10n.t('examCountdowns'), style: const TextStyle(fontWeight: FontWeight.bold)),
                      TextButton(onPressed: () => context.go('/planner'), child: const Text('Open Planner')),
                    ],
                  ),
                  if (planner.exams.isEmpty)
                    Text(l10n.t('noExams'))
                  else
                    for (final ex in planner.exams.take(3))
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 4),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(child: Text(ex['title'] as String, style: const TextStyle(fontWeight: FontWeight.w500))),
                            Chip(
                              label: Text('${DateTime.parse(ex['exam_date'] as String).difference(DateTime.now()).inDays} days left'),
                            ),
                          ],
                        ),
                      ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          if (dailyAyah != null)
            _ContentCard(
              heading: l10n.t('dailyAyah'),
              arabicText: dailyAyah['arabic_text'] as String,
              translationText: _pickTranslation(dailyAyah, settings.translationLang),
              reference:
                  '${dailyAyah['reference']} • Translator: ${dailyAyah['translator_${settings.translationLang}'] ?? dailyAyah['translator_en'] ?? 'Saheeh International'}',
              fontChoice: settings.arabicFont,
              isFavorite: favs.contains('quran:${dailyAyah['reference']}'),
              onToggleFavorite: () => ref.read(favoritesProvider.notifier).toggle('quran:${dailyAyah['reference']}'),
              onShare: () => showShareAsImageDialog(
                context: context,
                title: l10n.t('dailyAyah'),
                arabicText: dailyAyah['arabic_text'] as String,
                translationText: _pickTranslation(dailyAyah, settings.translationLang),
                reference: dailyAyah['reference'] as String,
              ),
            ),
          const SizedBox(height: 12),

          if (dailyHadith != null)
            _ContentCard(
              heading: l10n.t('dailyHadith'),
              arabicText: dailyHadith['arabic_text'] as String,
              translationText: _pickTranslation(dailyHadith, settings.translationLang),
              reference:
                  '${dailyHadith['reference']} | ${dailyHadith['sunnah_reference'] ?? ''} • Narrator: ${dailyHadith['narrator']} • Translator: ${dailyHadith['translator_${settings.translationLang}'] ?? dailyHadith['translator_en'] ?? ''}',
              fontChoice: settings.arabicFont,
              isFavorite: favs.contains('hadith:${dailyHadith['reference']}'),
              onToggleFavorite: () => ref.read(favoritesProvider.notifier).toggle('hadith:${dailyHadith['reference']}'),
              onShare: () => showShareAsImageDialog(
                context: context,
                title: l10n.t('dailyHadith'),
                arabicText: dailyHadith['arabic_text'] as String,
                translationText: _pickTranslation(dailyHadith, settings.translationLang),
                reference: dailyHadith['reference'] as String,
              ),
            ),
          const SizedBox(height: 12),

          if (dailyDua != null)
            _ContentCard(
              heading: '${l10n.t('dailyDua')}: ${dailyDua['title_en']}',
              arabicText: dailyDua['arabic_text'] as String,
              translationText: '${dailyDua['transliteration']}\n\n${_pickTranslation(dailyDua, settings.translationLang)}',
              reference: dailyDua['reference'] as String,
              fontChoice: settings.arabicFont,
              isFavorite: favs.contains('dua:${dailyDua['reference']}'),
              onToggleFavorite: () => ref.read(favoritesProvider.notifier).toggle('dua:${dailyDua['reference']}'),
              onShare: () => showShareAsImageDialog(
                context: context,
                title: dailyDua['title_en'] as String,
                arabicText: dailyDua['arabic_text'] as String,
                translationText: _pickTranslation(dailyDua, settings.translationLang),
                reference: dailyDua['reference'] as String,
              ),
            ),
          const SizedBox(height: 16),
          Text(
            l10n.t('scholarNotice'),
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodySmall,
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }
}

class _ContentCard extends StatelessWidget {
  const _ContentCard({
    required this.heading,
    required this.arabicText,
    required this.translationText,
    required this.reference,
    required this.fontChoice,
    required this.isFavorite,
    required this.onToggleFavorite,
    required this.onShare,
  });

  final String heading;
  final String arabicText;
  final String translationText;
  final String reference;
  final String fontChoice;
  final bool isFavorite;
  final VoidCallback onToggleFavorite;
  final VoidCallback onShare;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Text(heading, style: const TextStyle(fontWeight: FontWeight.bold, color: AppTheme.primaryGreen)),
                ),
                IconButton(
                  tooltip: 'Favorite',
                  icon: Icon(isFavorite ? Icons.bookmark : Icons.bookmark_border),
                  onPressed: onToggleFavorite,
                ),
                IconButton(
                  tooltip: 'Share as image',
                  icon: const Icon(Icons.share_outlined),
                  onPressed: onShare,
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              arabicText,
              textDirection: TextDirection.rtl,
              textAlign: TextAlign.right,
              style: AppTheme.arabicTextStyle(context, fontChoice: fontChoice),
            ),
            const SizedBox(height: 10),
            Text(translationText, style: const TextStyle(height: 1.5)),
            const SizedBox(height: 10),
            Align(
              alignment: Alignment.centerLeft,
              child: Chip(label: Text(reference, style: const TextStyle(fontSize: 12))),
            ),
          ],
        ),
      ),
    );
  }
}
