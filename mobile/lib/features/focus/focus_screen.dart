import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/notifications/notification_service.dart';
import 'package:study_buddy/core/prayer/prayer_service.dart';
import 'package:study_buddy/core/providers/app_providers.dart';

class FocusScreen extends ConsumerStatefulWidget {
  const FocusScreen({super.key});

  @override
  ConsumerState<FocusScreen> createState() => _FocusScreenState();
}

class _FocusScreenState extends ConsumerState<FocusScreen> {
  int _workMinutes = 25;
  int _remainingSeconds = 25 * 60;
  bool _running = false;
  bool _autoPauseForPrayer = true;
  String _ambientMode = 'Silence';
  String _selectedSubject = 'General';
  Timer? _timer;

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  void _startTimer() {
    if (_running) return;
    setState(() => _running = true);
    _timer = Timer.periodic(const Duration(seconds: 1), (_) async {
      if (_autoPauseForPrayer) {
        final settings = ref.read(settingsProvider);
        final prayer = OfflinePrayerService.activePrayerNow(
          method: settings.prayerMethod,
          madhab: settings.prayerMadhab,
        );
        if (prayer != null) {
          _pauseTimer();
          if (mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Paused gently for $prayer prayer time.')),
            );
          }
          await NotificationService.instance.showImmediateReminder(
            id: 101,
            title: 'Time for $prayer',
            body: 'Your focus timer paused gently so you can pray on time.',
          );
          return;
        }
      }

      if (_remainingSeconds <= 1) {
        _timer?.cancel();
        setState(() {
          _running = false;
          _remainingSeconds = _workMinutes * 60;
        });
        await ref.read(plannerProvider.notifier).logStudySession(
              minutes: _workMinutes,
              subjectName: _selectedSubject,
            );
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('Alhamdulillah! Logged $_workMinutes minutes of focused study.')),
          );
        }
      } else {
        setState(() => _remainingSeconds--);
      }
    });
  }

  void _pauseTimer() {
    _timer?.cancel();
    setState(() => _running = false);
  }

  void _resetTimer() {
    _timer?.cancel();
    setState(() {
      _running = false;
      _remainingSeconds = _workMinutes * 60;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final planner = ref.watch(plannerProvider);
    final notifier = ref.read(plannerProvider.notifier);
    final mins = (_remainingSeconds ~/ 60).toString().padLeft(2, '0');
    final secs = (_remainingSeconds % 60).toString().padLeft(2, '0');

    final streak = notifier.computeStreakDays();
    final badges = notifier.earnedBadges();
    final totalMinutes = planner.sessions.fold<int>(0, (sum, s) => sum + (s['duration_minutes'] as int? ?? 0));

    return Scaffold(
      appBar: AppBar(title: Text(l10n.t('focus'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            color: const Color(0xFFE7F1EC),
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                children: [
                  const Text('Bismillah • Focus Timer', style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 12),
                  Text(
                    '$mins:$secs',
                    style: Theme.of(context).textTheme.displayMedium?.copyWith(fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 14),
                  Wrap(
                    spacing: 10,
                    children: [
                      FilledButton.icon(
                        onPressed: _running ? _pauseTimer : _startTimer,
                        icon: Icon(_running ? Icons.pause : Icons.play_arrow),
                        label: Text(_running ? l10n.t('pauseFocus') : l10n.t('startFocus')),
                      ),
                      OutlinedButton.icon(
                        onPressed: _resetTimer,
                        icon: const Icon(Icons.refresh),
                        label: Text(l10n.t('resetFocus')),
                      ),
                      TextButton(
                        onPressed: () async {
                          await notifier.logStudySession(minutes: _workMinutes, subjectName: _selectedSubject);
                          if (context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(content: Text('Alhamdulillah! Logged $_workMinutes min session.')),
                            );
                          }
                        },
                        child: const Text('Log Complete'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<int>(
            initialValue: _workMinutes,
            decoration: const InputDecoration(labelText: 'Session Length'),
            items: const [
              DropdownMenuItem(value: 15, child: Text('15 min (Gentle Start)')),
              DropdownMenuItem(value: 25, child: Text('25 min (Classic Pomodoro)')),
              DropdownMenuItem(value: 45, child: Text('45 min (Deep University Block)')),
            ],
            onChanged: (v) {
              if (v == null || _running) return;
              setState(() {
                _workMinutes = v;
                _remainingSeconds = v * 60;
              });
            },
          ),
          const SizedBox(height: 10),
          DropdownButtonFormField<String>(
            initialValue: _ambientMode,
            decoration: const InputDecoration(labelText: 'Ambient Focus Mode'),
            items: const [
              DropdownMenuItem(value: 'Silence', child: Text('Quiet / Silence')),
              DropdownMenuItem(value: 'Rain', child: Text('Gentle Rain Ambience')),
              DropdownMenuItem(value: 'Library', child: Text('Calm Library Ambience')),
            ],
            onChanged: (v) => setState(() => _ambientMode = v ?? 'Silence'),
          ),
          if (planner.subjects.isNotEmpty) ...[
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(
              initialValue: _selectedSubject,
              decoration: const InputDecoration(labelText: 'Subject'),
              items: [
                const DropdownMenuItem(value: 'General', child: Text('General Study')),
                for (final s in planner.subjects)
                  DropdownMenuItem(value: s['name'] as String, child: Text(s['name'] as String)),
              ],
              onChanged: (v) => setState(() => _selectedSubject = v ?? 'General'),
            ),
          ],
          SwitchListTile(
            value: _autoPauseForPrayer,
            onChanged: (v) => setState(() => _autoPauseForPrayer = v),
            title: Text(l10n.t('prayerAutoPause')),
            subtitle: const Text('Automatically pauses timer when Salah time starts.'),
          ),
          const Divider(height: 24),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Gentle Consistency & Badges', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 6),
                  Text('Total Focus: $totalMinutes mins • Current Streak: $streak day(s)'),
                  const SizedBox(height: 6),
                  const Text('Every sincere minute counts. No guilt for resting or praying.'),
                  if (badges.isNotEmpty) ...[
                    const SizedBox(height: 10),
                    Wrap(
                      spacing: 8,
                      children: [for (final b in badges) Chip(avatar: const Icon(Icons.verified, size: 16), label: Text(b))],
                    ),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          Text('Recent Focus Sessions', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          if (planner.sessions.isEmpty)
            const Text('No sessions logged yet. Start with 15 or 25 calm minutes.')
          else
            for (final s in planner.sessions.take(6))
              ListTile(
                leading: const Icon(Icons.check_circle_outline),
                title: Text('${s['subject']} • ${s['duration_minutes']} min'),
                subtitle: Text((s['completed_at'] as String).split('T').first),
              ),
        ],
      ),
    );
  }
}
