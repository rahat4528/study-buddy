import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/providers/app_providers.dart';
import 'package:study_buddy/core/theme/app_theme.dart';
import 'package:study_buddy/core/widgets/share_card_sheet.dart';

class LibraryScreen extends ConsumerStatefulWidget {
  const LibraryScreen({super.key});

  @override
  ConsumerState<LibraryScreen> createState() => _LibraryScreenState();
}

class _LibraryScreenState extends ConsumerState<LibraryScreen> {
  String _query = '';
  String? _selectedTag;
  String? _selectedMood;

  static const _moodOptions = [
    'anxious',
    'tired',
    'discouraged',
    'procrastinating',
    'proud',
    'grateful',
    'overwhelmed',
  ];

  bool _matches(Map<String, dynamic> item) {
    if (_selectedTag != null) {
      final tags = (item['tags'] as List<dynamic>? ?? []).cast<String>();
      if (!tags.contains(_selectedTag)) return false;
    }
    if (_selectedMood != null) {
      final moods = (item['mood_tags'] as List<dynamic>? ?? []).cast<String>();
      if (!moods.contains(_selectedMood)) return false;
    }
    if (_query.trim().isEmpty) return true;
    final q = _query.toLowerCase();
    return item.values.any((v) => v.toString().toLowerCase().contains(q));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final store = ref.watch(localStoreProvider);
    final settings = ref.watch(settingsProvider);
    final favs = ref.watch(favoritesProvider);

    final quran = store.quranItems.where(_matches).toList();
    final hadith = store.hadithItems.where(_matches).toList();
    final tips = store.articles.where(_matches).toList();

    return Scaffold(
      appBar: AppBar(title: Text(l10n.t('library'))),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
            child: TextField(
              decoration: InputDecoration(
                prefixIcon: const Icon(Icons.search),
                hintText: l10n.t('searchHint'),
              ),
              onChanged: (v) => setState(() => _query = v),
            ),
          ),
          SizedBox(
            height: 44,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 12),
              children: [
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 4),
                  child: FilterChip(
                    label: const Text('All Topics'),
                    selected: _selectedTag == null,
                    onSelected: (_) => setState(() => _selectedTag = null),
                  ),
                ),
                for (final tag in store.tags)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 4),
                    child: FilterChip(
                      label: Text(tag['name_en'] as String),
                      selected: _selectedTag == tag['slug'],
                      onSelected: (_) => setState(() {
                        _selectedTag = _selectedTag == tag['slug'] ? null : tag['slug'] as String;
                      }),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 6),
          SizedBox(
            height: 40,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 12),
              children: [
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 4),
                  child: ChoiceChip(
                    label: const Text('All Moods'),
                    selected: _selectedMood == null,
                    onSelected: (_) => setState(() => _selectedMood = null),
                  ),
                ),
                for (final mood in _moodOptions)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 4),
                    child: ChoiceChip(
                      label: Text(mood[0].toUpperCase() + mood.substring(1)),
                      selected: _selectedMood == mood,
                      onSelected: (_) => setState(() {
                        _selectedMood = _selectedMood == mood ? null : mood;
                      }),
                    ),
                  ),
              ],
            ),
          ),
          Expanded(
            child: (quran.isEmpty && hadith.isEmpty && tips.isEmpty)
                ? const Center(child: Text('No published items match your filter.'))
                : ListView(
                    padding: const EdgeInsets.all(16),
                    children: [
                      if (quran.isNotEmpty) ...[
                        Text('Holy Quran (Tanzil Uthmani)', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                        const SizedBox(height: 8),
                        for (final item in quran)
                          Card(
                            margin: const EdgeInsets.only(bottom: 10),
                            child: Padding(
                              padding: const EdgeInsets.all(14),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [
                                  Text(item['arabic_text'] as String,
                                      textDirection: TextDirection.rtl,
                                      textAlign: TextAlign.right,
                                      style: AppTheme.arabicTextStyle(context, fontChoice: settings.arabicFont, fontSize: 20)),
                                  const SizedBox(height: 8),
                                  Text(settings.translationLang == 'bn'
                                      ? item['translation_bn'] as String
                                      : settings.translationLang == 'ur'
                                          ? item['translation_ur'] as String
                                          : item['translation_en'] as String),
                                  const SizedBox(height: 8),
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      Expanded(
                                        child: Chip(
                                          label: Text(
                                            '${item['reference']} • ${item['translator_${settings.translationLang}'] ?? item['translator_en'] ?? ''}',
                                            overflow: TextOverflow.ellipsis,
                                          ),
                                        ),
                                      ),
                                      Row(
                                        children: [
                                          IconButton(
                                            icon: Icon(favs.contains('quran:${item['reference']}') ? Icons.bookmark : Icons.bookmark_border),
                                            onPressed: () => ref.read(favoritesProvider.notifier).toggle('quran:${item['reference']}'),
                                          ),
                                          IconButton(
                                            icon: const Icon(Icons.share_outlined),
                                            onPressed: () => showShareAsImageDialog(
                                              context: context,
                                              title: item['reference'] as String,
                                              arabicText: item['arabic_text'] as String,
                                              translationText: item['translation_en'] as String,
                                              reference: item['reference'] as String,
                                            ),
                                          ),
                                        ],
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          ),
                      ],
                      if (hadith.isNotEmpty) ...[
                        const SizedBox(height: 8),
                        Text('Authentic Hadith (Bukhari & Muslim)', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                        const SizedBox(height: 8),
                        for (final item in hadith)
                          Card(
                            margin: const EdgeInsets.only(bottom: 10),
                            child: Padding(
                              padding: const EdgeInsets.all(14),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [
                                  Text(item['arabic_text'] as String,
                                      textDirection: TextDirection.rtl,
                                      textAlign: TextAlign.right,
                                      style: AppTheme.arabicTextStyle(context, fontChoice: settings.arabicFont, fontSize: 18)),
                                  const SizedBox(height: 8),
                                  Text(settings.translationLang == 'bn'
                                      ? item['translation_bn'] as String
                                      : settings.translationLang == 'ur'
                                          ? item['translation_ur'] as String
                                          : item['translation_en'] as String),
                                  const SizedBox(height: 8),
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      Expanded(
                                        child: Chip(
                                          label: Text(
                                            '${item['reference']} | ${item['sunnah_reference'] ?? ''} • ${item['narrator']}',
                                            overflow: TextOverflow.ellipsis,
                                          ),
                                        ),
                                      ),
                                      IconButton(
                                        icon: Icon(favs.contains('hadith:${item['reference']}') ? Icons.bookmark : Icons.bookmark_border),
                                        onPressed: () => ref.read(favoritesProvider.notifier).toggle('hadith:${item['reference']}'),
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          ),
                      ],
                      if (tips.isNotEmpty) ...[
                        const SizedBox(height: 12),
                        Text(
                          'Practical Study & Wellbeing Tips (Non-Scripture)',
                          style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 8),
                        for (final item in tips)
                          Card(
                            color: const Color(0xFFF3EFE6),
                            margin: const EdgeInsets.only(bottom: 10),
                            child: Padding(
                              padding: const EdgeInsets.all(14),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Chip(
                                    visualDensity: VisualDensity.compact,
                                    backgroundColor: item['card_type'] == 'wellbeing_tip'
                                        ? const Color(0xFFE7F1EC)
                                        : const Color(0xFFE9E2D0),
                                    label: Text(
                                      item['card_type'] == 'wellbeing_tip' ? 'Wellbeing tip' : 'Study tip',
                                      style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
                                    ),
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    item['title'] as String? ?? '',
                                    style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
                                  ),
                                  const SizedBox(height: 4),
                                  Text(item['summary'] as String? ?? item['body'] as String? ?? ''),
                                ],
                              ),
                            ),
                          ),
                      ],
                      const SizedBox(height: 12),
                      Text(l10n.t('scholarNotice'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
                    ],
                  ),
          ),
        ],
      ),
    );
  }
}
