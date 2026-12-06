import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/providers/app_providers.dart';
import 'package:study_buddy/core/theme/app_theme.dart';

class DuasScreen extends ConsumerStatefulWidget {
  const DuasScreen({super.key});

  @override
  ConsumerState<DuasScreen> createState() => _DuasScreenState();
}

class _DuasScreenState extends ConsumerState<DuasScreen> {
  final AudioPlayer _player = AudioPlayer();
  String? _selectedCategory;
  String? _playingRef;

  // Rule 3: Accurate general labels only (never "for exams" or "for results")
  static const _categories = {
    'before_beginning_work': 'Before Beginning Work',
    'for_increase_in_knowledge': 'For Increase in Knowledge',
    'for_ease_in_difficulty': 'For Ease in Difficulty',
    'for_anxiety_and_worry': 'For Anxiety & Worry',
    'for_reliance_on_allah': 'For Reliance on Allah',
  };

  @override
  void dispose() {
    _player.dispose();
    super.dispose();
  }

  Future<void> _toggleAudio(String refKey, String? url) async {
    if (url == null || url.isEmpty) return;
    try {
      if (_playingRef == refKey) {
        await _player.stop();
        setState(() => _playingRef = null);
      } else {
        await _player.play(UrlSource(url));
        setState(() => _playingRef = refKey);
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Connect to internet to play verified audio.')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final store = ref.watch(localStoreProvider);
    final settings = ref.watch(settingsProvider);
    final duas = store.duaItems
        .where((d) => _selectedCategory == null || d['category'] == _selectedCategory)
        .toList();

    return Scaffold(
      appBar: AppBar(title: Text(l10n.t('duas'))),
      body: Column(
        children: [
          SizedBox(
            height: 46,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 12),
              children: [
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 4),
                  child: ChoiceChip(
                    label: const Text('All'),
                    selected: _selectedCategory == null,
                    onSelected: (_) => setState(() => _selectedCategory = null),
                  ),
                ),
                for (final entry in _categories.entries)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 4),
                    child: ChoiceChip(
                      label: Text(entry.value),
                      selected: _selectedCategory == entry.key,
                      onSelected: (_) => setState(() => _selectedCategory = entry.key),
                    ),
                  ),
              ],
            ),
          ),
          Expanded(
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: duas.length,
              itemBuilder: (ctx, i) {
                final d = duas[i];
                final refStr = d['reference'] as String;
                final audioUrl = d['audio_url'] as String?;
                return Card(
                  margin: const EdgeInsets.only(bottom: 12),
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Text(
                                settings.language == 'bn' ? (d['title_bn'] as String) : (d['title_en'] as String),
                                style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
                              ),
                            ),
                            if (audioUrl != null && audioUrl.isNotEmpty)
                              IconButton(
                                tooltip: 'Play Audio',
                                icon: Icon(_playingRef == refStr ? Icons.stop_circle : Icons.play_circle_outline),
                                onPressed: () => _toggleAudio(refStr, audioUrl),
                              ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Text(
                          d['arabic_text'] as String,
                          textDirection: TextDirection.rtl,
                          textAlign: TextAlign.right,
                          style: AppTheme.arabicTextStyle(context, fontChoice: settings.arabicFont, fontSize: 21),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          d['transliteration'] as String,
                          style: const TextStyle(fontStyle: FontStyle.italic),
                        ),
                        const SizedBox(height: 8),
                        Text(settings.translationLang == 'bn'
                            ? d['translation_bn'] as String
                            : settings.translationLang == 'ur'
                                ? d['translation_ur'] as String
                                : d['translation_en'] as String),
                        const SizedBox(height: 10),
                        Align(
                          alignment: Alignment.centerLeft,
                          child: Chip(label: Text('Source: $refStr')),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}
