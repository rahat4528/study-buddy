import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/providers/app_providers.dart';
import 'package:study_buddy/core/safety/crisis_detector.dart';

class JournalScreen extends ConsumerStatefulWidget {
  const JournalScreen({super.key});

  @override
  ConsumerState<JournalScreen> createState() => _JournalScreenState();
}

class _JournalScreenState extends ConsumerState<JournalScreen> {
  final _titleController = TextEditingController();
  final _contentController = TextEditingController();
  String _promptType = 'gratitude';

  static const _prompts = {
    'gratitude': 'Gratitude (Alhamdulillah): What small blessing did you notice today?',
    'worry_dump': 'Worry Dump: Write what feels heavy and hand the outcome to Allah.',
    'what_i_can_control': 'What I Can Control: Name one honest step you can take next.',
    'free': 'Free Reflection',
  };

  @override
  void dispose() {
    _titleController.dispose();
    _contentController.dispose();
    super.dispose();
  }

  Future<void> _saveEntry() async {
    final title = _titleController.text.trim();
    final content = _contentController.text.trim();
    if (content.isEmpty) return;

    // Non-negotiable Rule 5: Detect crisis signal in English/Bengali, NEVER store crisis text
    if (CrisisDetector.containsCrisisSignal('$title\n$content')) {
      _titleController.clear();
      _contentController.clear();
      if (mounted) context.push('/safety');
      return;
    }

    await ref.read(wellbeingProvider.notifier).addJournal(_promptType, title, content);
    _titleController.clear();
    _contentController.clear();
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Saved securely in AES-256 encrypted local storage.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final wellbeing = ref.watch(wellbeingProvider);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.t('journal'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            color: const Color(0xFFE7F1EC),
            child: const Padding(
              padding: EdgeInsets.all(12),
              child: Row(
                children: [
                  Icon(Icons.lock, size: 18),
                  SizedBox(width: 8),
                  Expanded(child: Text('Your journal is encrypted at rest on your device. Only you can read it.')),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: _promptType,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Reflection Prompt'),
            items: [
              for (final e in _prompts.entries)
                DropdownMenuItem(value: e.key, child: Text(e.value, overflow: TextOverflow.ellipsis)),
            ],
            onChanged: (v) => setState(() => _promptType = v ?? 'gratitude'),
          ),
          const SizedBox(height: 10),
          TextField(controller: _titleController, decoration: const InputDecoration(labelText: 'Title (optional)')),
          const SizedBox(height: 10),
          TextField(
            controller: _contentController,
            minLines: 4,
            maxLines: 8,
            decoration: const InputDecoration(labelText: 'Write freely...'),
          ),
          const SizedBox(height: 10),
          FilledButton.icon(
            onPressed: _saveEntry,
            icon: const Icon(Icons.save_outlined),
            label: const Text('Save Encrypted Entry'),
          ),
          const Divider(height: 28),
          Text('Past Entries (${wellbeing.journals.length})', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          for (final entry in wellbeing.journals)
            Card(
              margin: const EdgeInsets.only(bottom: 8),
              child: ListTile(
                title: Text((entry['title'] as String).isEmpty ? (entry['prompt_type'] as String) : entry['title'] as String),
                subtitle: Text('${entry['content']}\n${(entry['created_at'] as String).split('T').first}'),
              ),
            ),
        ],
      ),
    );
  }
}
