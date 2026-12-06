import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/prayer/prayer_service.dart';
import 'package:study_buddy/core/providers/app_providers.dart';

class PlannerScreen extends ConsumerStatefulWidget {
  const PlannerScreen({super.key});

  @override
  ConsumerState<PlannerScreen> createState() => _PlannerScreenState();
}

class _PlannerScreenState extends ConsumerState<PlannerScreen> {
  final _subjController = TextEditingController();
  final _topicController = TextEditingController();
  final _examController = TextEditingController();
  String? _selectedSubjectId;
  DateTime _examDate = DateTime.now().add(const Duration(days: 7));

  @override
  void dispose() {
    _subjController.dispose();
    _topicController.dispose();
    _examController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final settings = ref.watch(settingsProvider);
    final planner = ref.watch(plannerProvider);
    final notifier = ref.read(plannerProvider.notifier);

    final todayTimes = OfflinePrayerService.computeDailyTimes(
      method: settings.prayerMethod,
      madhab: settings.prayerMadhab,
      offsets: settings.prayerOffsets,
    );

    final totalPlanned = planner.planItems.length;
    final completedCount = planner.planItems.where((p) => p['status'] == 'completed').length;
    final missedCount = planner.planItems.where((p) => p['status'] == 'missed').length;

    return Scaffold(
      appBar: AppBar(title: Text(l10n.t('planner'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Offline Prayer Times + Hijri Date Bar
          Card(
            color: const Color(0xFFE7F1EC),
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Hijri: ${OfflinePrayerService.currentHijriLabel()}${OfflinePrayerService.isRamadanHijri() ? ' (Ramadan Detected)' : ''}',
                    style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
                  ),
                  const Text(
                    'Prayer times are calculated estimates. Adjust minute offsets in Settings; Eid days stay free automatically.',
                    style: TextStyle(fontSize: 12),
                  ),
                  const SizedBox(height: 6),
                  Wrap(
                    spacing: 8,
                    runSpacing: 6,
                    children: [
                      for (final e in todayTimes.entries)
                        Chip(
                          label: Text('${e.key} ${e.value.hour.toString().padLeft(2, '0')}:${e.value.minute.toString().padLeft(2, '0')}'),
                        ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 10),

          // Ramadan Mode & Daily Goal Controls
          SwitchListTile(
            value: settings.ramadanMode,
            onChanged: (v) => ref.read(settingsProvider.notifier).update(ramadanMode: v),
            title: Text(l10n.t('ramadanMode')),
            subtitle: const Text('Protects Suhoor, Iftar, and Taraweeh windows automatically.'),
          ),

          Row(
            children: [
              Expanded(
                child: FilledButton.icon(
                  onPressed: () async {
                    await notifier.generatePrayerAwareWeeklyPlan(
                      dailyHours: settings.dailyStudyHours,
                      prayerMethod: settings.prayerMethod,
                      prayerMadhab: settings.prayerMadhab,
                      ramadanMode: settings.ramadanMode,
                      prayerOffsets: settings.prayerOffsets,
                    );
                    if (context.mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Weekly prayer-aware plan generated.')),
                      );
                    }
                  },
                  icon: const Icon(Icons.auto_awesome),
                  label: Text(l10n.t('generatePlan')),
                ),
              ),
              const SizedBox(width: 8),
              OutlinedButton(
                onPressed: () async {
                  final recovered = await notifier.recoverMissedGently();
                  if (context.mounted) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(content: Text('Moved $recovered missed session(s) gently to upcoming slots.')),
                    );
                  }
                },
                child: Text(l10n.t('recoverMissed')),
              ),
            ],
          ),
          const SizedBox(height: 12),

          // Weekly Review Summary
          Card(
            child: ListTile(
              title: const Text('Weekly Review Summary', style: TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('Planned: $totalPlanned • Completed: $completedCount • Missed: $missedCount'),
              trailing: Text(totalPlanned == 0 ? '0%' : '${((completedCount / totalPlanned) * 100).round()}%'),
            ),
          ),
          const SizedBox(height: 12),

          // Add Subject / Topic / Exam
          ExpansionTile(
            title: const Text('Manage Subjects, Topics & Exam Countdowns'),
            children: [
              Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: TextField(
                            controller: _subjController,
                            decoration: const InputDecoration(labelText: 'New Subject (e.g. Calculus II)'),
                          ),
                        ),
                        const SizedBox(width: 8),
                        FilledButton(
                          onPressed: () async {
                            if (_subjController.text.trim().isEmpty) return;
                            await notifier.addSubject(_subjController.text.trim());
                            _subjController.clear();
                          },
                          child: const Text('Add'),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    if (planner.subjects.isNotEmpty) ...[
                      DropdownButtonFormField<String>(
                        initialValue: _selectedSubjectId ?? (planner.subjects.first['id'] as String),
                        decoration: const InputDecoration(labelText: 'Subject for Topic'),
                        items: [
                          for (final s in planner.subjects)
                            DropdownMenuItem(value: s['id'] as String, child: Text(s['name'] as String)),
                        ],
                        onChanged: (v) => setState(() => _selectedSubjectId = v),
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _topicController,
                              decoration: const InputDecoration(labelText: 'Topic (e.g. Integration by Parts)'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          FilledButton(
                            onPressed: () async {
                              if (_topicController.text.trim().isEmpty) return;
                              final sid = _selectedSubjectId ?? (planner.subjects.first['id'] as String);
                              await notifier.addTopic(sid, _topicController.text.trim());
                              _topicController.clear();
                            },
                            child: const Text('Add'),
                          ),
                        ],
                      ),
                    ],
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        Expanded(
                          child: TextField(
                            controller: _examController,
                            decoration: const InputDecoration(labelText: 'Exam Title (e.g. Final Exam)'),
                          ),
                        ),
                        const SizedBox(width: 8),
                        TextButton(
                          onPressed: () async {
                            final picked = await showDatePicker(
                              context: context,
                              initialDate: _examDate,
                              firstDate: DateTime.now(),
                              lastDate: DateTime.now().add(const Duration(days: 365)),
                            );
                            if (picked != null) setState(() => _examDate = picked);
                          },
                          child: Text(_examDate.toIso8601String().split('T').first),
                        ),
                        FilledButton(
                          onPressed: () async {
                            if (_examController.text.trim().isEmpty) return;
                            await notifier.addExam(_examController.text.trim(), _examDate);
                            _examController.clear();
                          },
                          child: const Text('Add'),
                        ),
                      ],
                    ),
                    if (planner.topics.isNotEmpty) ...[
                      const Divider(height: 24),
                      const Align(
                        alignment: Alignment.centerLeft,
                        child: Text('Spaced Revision Queue', style: TextStyle(fontWeight: FontWeight.bold)),
                      ),
                      for (final t in planner.topics)
                        ListTile(
                          dense: true,
                          title: Text(t['title'] as String),
                          subtitle: Text('Stage ${t['revision_stage']} • Next: ${t['next_revision_date'] ?? 'Due now'}'),
                          trailing: TextButton(
                            onPressed: () => notifier.advanceSpacedRevision(t['id'] as String),
                            child: const Text('Revised'),
                          ),
                        ),
                    ],
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),

          Text('Weekly Plan (Drag to Reschedule)', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          if (planner.planItems.isEmpty)
            const Card(
              child: Padding(
                padding: EdgeInsets.all(20),
                child: Text('No study blocks yet. Tap "Generate Prayer-Aware Plan" above to build your calm weekly schedule.'),
              ),
            )
          else
            ReorderableListView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: planner.planItems.length,
              onReorderItem: notifier.reorderPlanItemsAdjusted,
              itemBuilder: (ctx, i) {
                final item = planner.planItems[i];
                final status = item['status'] as String;
                return Card(
                  key: ValueKey(item['id']),
                  margin: const EdgeInsets.only(bottom: 8),
                  child: ListTile(
                    leading: const Icon(Icons.drag_handle),
                    title: Text(item['title'] as String),
                    subtitle: Text('${item['scheduled_date']} • ${item['start_time']} (${item['duration_minutes']}m) • $status'),
                    trailing: PopupMenuButton<String>(
                      onSelected: (val) => notifier.setPlanStatus(item['id'] as String, val),
                      itemBuilder: (_) => const [
                        PopupMenuItem(value: 'completed', child: Text('Mark Completed')),
                        PopupMenuItem(value: 'missed', child: Text('Mark Missed')),
                        PopupMenuItem(value: 'planned', child: Text('Reset to Planned')),
                      ],
                    ),
                  ),
                );
              },
            ),
        ],
      ),
    );
  }
}
