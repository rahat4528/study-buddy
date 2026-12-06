import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:study_buddy/core/network/api_client.dart';
import 'package:study_buddy/core/prayer/prayer_service.dart';
import 'package:study_buddy/core/storage/local_store.dart';

class SettingsState {
  const SettingsState({
    required this.onboarded,
    required this.displayName,
    required this.language,
    required this.translationLang,
    required this.educationLevel,
    required this.dailyStudyHours,
    required this.countryCode,
    required this.prayerMethod,
    required this.prayerMadhab,
    required this.ramadanMode,
    required this.notificationsEnabled,
    required this.darkMode,
    required this.textScale,
    required this.arabicFont,
    required this.niyyah,
    required this.whyIStudy,
    required this.isGuest,
    required this.accountEmail,
    required this.ageBand,
    required this.trustedContactName,
    required this.trustedContactPhone,
    required this.prayerOffsets,
  });

  final bool onboarded;
  final String displayName;
  final String language;
  final String translationLang;
  final String educationLevel;
  final double dailyStudyHours;
  final String countryCode;
  final String prayerMethod;
  final String prayerMadhab;
  final bool ramadanMode;
  final bool notificationsEnabled;
  final bool darkMode;
  final double textScale;
  final String arabicFont;
  final String niyyah;
  final String whyIStudy;
  final bool isGuest;
  final String accountEmail;
  final String ageBand;
  final String trustedContactName;
  final String trustedContactPhone;
  final Map<String, int> prayerOffsets;

  bool get isUnder13 => ageBand == 'under_13';

  SettingsState copyWith({
    bool? onboarded,
    String? displayName,
    String? language,
    String? translationLang,
    String? educationLevel,
    double? dailyStudyHours,
    String? countryCode,
    String? prayerMethod,
    String? prayerMadhab,
    bool? ramadanMode,
    bool? notificationsEnabled,
    bool? darkMode,
    double? textScale,
    String? arabicFont,
    String? niyyah,
    String? whyIStudy,
    bool? isGuest,
    String? accountEmail,
    String? ageBand,
    String? trustedContactName,
    String? trustedContactPhone,
    Map<String, int>? prayerOffsets,
  }) {
    return SettingsState(
      onboarded: onboarded ?? this.onboarded,
      displayName: displayName ?? this.displayName,
      language: language ?? this.language,
      translationLang: translationLang ?? this.translationLang,
      educationLevel: educationLevel ?? this.educationLevel,
      dailyStudyHours: dailyStudyHours ?? this.dailyStudyHours,
      countryCode: countryCode ?? this.countryCode,
      prayerMethod: prayerMethod ?? this.prayerMethod,
      prayerMadhab: prayerMadhab ?? this.prayerMadhab,
      ramadanMode: ramadanMode ?? this.ramadanMode,
      notificationsEnabled: notificationsEnabled ?? this.notificationsEnabled,
      darkMode: darkMode ?? this.darkMode,
      textScale: textScale ?? this.textScale,
      arabicFont: arabicFont ?? this.arabicFont,
      niyyah: niyyah ?? this.niyyah,
      whyIStudy: whyIStudy ?? this.whyIStudy,
      isGuest: isGuest ?? this.isGuest,
      accountEmail: accountEmail ?? this.accountEmail,
      ageBand: ageBand ?? this.ageBand,
      trustedContactName: trustedContactName ?? this.trustedContactName,
      trustedContactPhone: trustedContactPhone ?? this.trustedContactPhone,
      prayerOffsets: prayerOffsets ?? this.prayerOffsets,
    );
  }
}

class SettingsNotifier extends StateNotifier<SettingsState> {
  SettingsNotifier(this._store, this._api) : super(_load(_store));

  final LocalStore _store;
  final ApiClient _api;

  static Map<String, int> _decodeOffsets(String raw) {
    if (raw.isEmpty) return const {};
    try {
      final decoded = jsonDecode(raw) as Map<String, dynamic>;
      return decoded.map((k, v) => MapEntry(k, (v as num).toInt()));
    } catch (_) {
      return const {};
    }
  }

  static SettingsState _load(LocalStore s) => SettingsState(
        onboarded: s.getSetting<bool>('onboarded', false),
        displayName: s.getSetting<String>('display_name', 'Student'),
        language: s.getSetting<String>('language', 'en'),
        translationLang: s.getSetting<String>('translation_lang', 'en'),
        educationLevel: s.getSetting<String>('education_level', 'university'),
        dailyStudyHours: (s.getSetting<num>('daily_study_hours', 3.0)).toDouble(),
        countryCode: s.getSetting<String>('country_code', 'BD'),
        prayerMethod: s.getSetting<String>('prayer_method', 'karachi'),
        prayerMadhab: s.getSetting<String>('prayer_madhab', 'hanafi'),
        ramadanMode: s.getSetting<bool>('ramadan_mode', false),
        notificationsEnabled: s.getSetting<bool>('notifications_enabled', true),
        darkMode: s.getSetting<bool>('dark_mode', false),
        textScale: (s.getSetting<num>('text_scale', 1.0)).toDouble(),
        arabicFont: s.getSetting<String>('arabic_font', 'Amiri'),
        niyyah: s.getSetting<String>('niyyah', 'I study sincerely to seek beneficial knowledge and earn Allah’s pleasure.'),
        whyIStudy: s.getSetting<String>('why_i_study', 'To build useful skills, honor my parents, and serve my ummah.'),
        isGuest: s.getSetting<bool>('is_guest', true),
        accountEmail: s.getSetting<String>('account_email', ''),
        ageBand: s.getSetting<String>('age_band', '18_plus'),
        trustedContactName: s.getSetting<String>('trusted_contact_name', ''),
        trustedContactPhone: s.getSetting<String>('trusted_contact_phone', ''),
        prayerOffsets: _decodeOffsets(s.getSetting<String>('prayer_offsets_json', '')),
      );

  Future<void> update({
    bool? onboarded,
    String? displayName,
    String? language,
    String? translationLang,
    String? educationLevel,
    double? dailyStudyHours,
    String? countryCode,
    String? prayerMethod,
    String? prayerMadhab,
    bool? ramadanMode,
    bool? notificationsEnabled,
    bool? darkMode,
    double? textScale,
    String? arabicFont,
    String? niyyah,
    String? whyIStudy,
    bool? isGuest,
    String? accountEmail,
    String? ageBand,
    String? trustedContactName,
    String? trustedContactPhone,
    Map<String, int>? prayerOffsets,
  }) async {
    final effectiveAge = ageBand ?? state.ageBand;
    final forceLocalOnly = effectiveAge == 'under_13';
    state = state.copyWith(
      onboarded: onboarded,
      displayName: displayName,
      language: language,
      translationLang: translationLang,
      educationLevel: educationLevel,
      dailyStudyHours: dailyStudyHours,
      countryCode: countryCode,
      prayerMethod: prayerMethod,
      prayerMadhab: prayerMadhab,
      ramadanMode: ramadanMode,
      notificationsEnabled: notificationsEnabled,
      darkMode: darkMode,
      textScale: textScale,
      arabicFont: arabicFont,
      niyyah: niyyah,
      whyIStudy: whyIStudy,
      isGuest: forceLocalOnly ? true : isGuest,
      accountEmail: forceLocalOnly ? '' : accountEmail,
      ageBand: ageBand,
      trustedContactName: trustedContactName,
      trustedContactPhone: trustedContactPhone,
      prayerOffsets: prayerOffsets,
    );
    await _store.setSettings({
      'onboarded': state.onboarded,
      'display_name': state.displayName,
      'language': state.language,
      'translation_lang': state.translationLang,
      'education_level': state.educationLevel,
      'daily_study_hours': state.dailyStudyHours,
      'country_code': state.countryCode,
      'prayer_method': state.prayerMethod,
      'prayer_madhab': state.prayerMadhab,
      'ramadan_mode': state.ramadanMode,
      'notifications_enabled': state.notificationsEnabled,
      'dark_mode': state.darkMode,
      'text_scale': state.textScale,
      'arabic_font': state.arabicFont,
      'niyyah': state.niyyah,
      'why_i_study': state.whyIStudy,
      'is_guest': state.isGuest,
      'account_email': state.accountEmail,
      'age_band': state.ageBand,
      'trusted_contact_name': state.trustedContactName,
      'trusted_contact_phone': state.trustedContactPhone,
      'prayer_offsets_json': jsonEncode(state.prayerOffsets),
    });
  }

  Future<void> resetAllData() async {
    await _api.deleteRemoteAccount();
    await _store.deleteAllLocalData();
    state = _load(_store);
  }
}

class FavoritesNotifier extends StateNotifier<List<String>> {
  FavoritesNotifier(this._store)
      : super(_store.getList('settings', 'favorites').map((e) => e['key'] as String).toList());

  final LocalStore _store;

  Future<void> toggle(String key) async {
    final next = List<String>.from(state);
    if (next.contains(key)) {
      next.remove(key);
    } else {
      next.add(key);
    }
    state = next;
    await _store.saveList('settings', 'favorites', next.map((k) => {'key': k}).toList());
  }
}

class PlannerState {
  const PlannerState({
    required this.subjects,
    required this.topics,
    required this.exams,
    required this.planItems,
    required this.sessions,
  });

  final List<Map<String, dynamic>> subjects;
  final List<Map<String, dynamic>> topics;
  final List<Map<String, dynamic>> exams;
  final List<Map<String, dynamic>> planItems;
  final List<Map<String, dynamic>> sessions;
}

class PlannerNotifier extends StateNotifier<PlannerState> {
  PlannerNotifier(this._store) : super(_load(_store));

  final LocalStore _store;

  static PlannerState _load(LocalStore s) => PlannerState(
        subjects: s.getList('planner', 'subjects'),
        topics: s.getList('planner', 'topics'),
        exams: s.getList('planner', 'exams'),
        planItems: s.getList('planner', 'plan_items'),
        sessions: s.getList('planner', 'study_sessions'),
      );

  Future<void> addSubject(String name, {int difficulty = 3, int priority = 3}) async {
    final next = List<Map<String, dynamic>>.from(state.subjects)
      ..add({
        'id': DateTime.now().microsecondsSinceEpoch.toString(),
        'name': name,
        'difficulty': difficulty,
        'priority': priority,
      });
    state = PlannerState(subjects: next, topics: state.topics, exams: state.exams, planItems: state.planItems, sessions: state.sessions);
    await _store.saveList('planner', 'subjects', next);
  }

  Future<void> addTopic(String subjectId, String title, {int difficulty = 3, int priority = 3}) async {
    final next = List<Map<String, dynamic>>.from(state.topics)
      ..add({
        'id': DateTime.now().microsecondsSinceEpoch.toString(),
        'subject_id': subjectId,
        'title': title,
        'difficulty': difficulty,
        'priority': priority,
        'completed': false,
        'revision_stage': 0,
        'next_revision_date': null,
      });
    state = PlannerState(subjects: state.subjects, topics: next, exams: state.exams, planItems: state.planItems, sessions: state.sessions);
    await _store.saveList('planner', 'topics', next);
  }

  Future<void> advanceSpacedRevision(String topicId) async {
    const intervals = [1, 3, 7, 14, 30];
    final next = state.topics.map((t) {
      if (t['id'] != topicId) return t;
      final stage = ((t['revision_stage'] as int? ?? 0) + 1).clamp(0, intervals.length - 1);
      final nextDate = DateTime.now().add(Duration(days: intervals[stage])).toIso8601String().split('T').first;
      return {...t, 'revision_stage': stage, 'next_revision_date': nextDate};
    }).toList();
    state = PlannerState(subjects: state.subjects, topics: next, exams: state.exams, planItems: state.planItems, sessions: state.sessions);
    await _store.saveList('planner', 'topics', next);
  }

  Future<void> addExam(String title, DateTime examDate, {String? subjectId}) async {
    final next = List<Map<String, dynamic>>.from(state.exams)
      ..add({
        'id': DateTime.now().microsecondsSinceEpoch.toString(),
        'subject_id': subjectId,
        'title': title,
        'exam_date': examDate.toIso8601String().split('T').first,
      });
    next.sort((a, b) => (a['exam_date'] as String).compareTo(b['exam_date'] as String));
    state = PlannerState(subjects: state.subjects, topics: state.topics, exams: next, planItems: state.planItems, sessions: state.sessions);
    await _store.saveList('planner', 'exams', next);
  }

  static int _toMins(String hhmm) {
    final parts = hhmm.split(':');
    return int.parse(parts[0]) * 60 + int.parse(parts[1]);
  }

  static String _toHhmm(int mins) => '${(mins ~/ 60).toString().padLeft(2, '0')}:${(mins % 60).toString().padLeft(2, '0')}';

  Future<void> generatePrayerAwareWeeklyPlan({
    required double dailyHours,
    required String prayerMethod,
    required String prayerMadhab,
    required bool ramadanMode,
    Map<String, int> prayerOffsets = const {},
    bool skipEidDays = true,
    DateTime? startDate,
  }) async {
    final units = <String>[];
    for (final t in state.topics) {
      units.add(t['title'] as String);
    }
    if (units.isEmpty) {
      for (final s in state.subjects) {
        units.add('${s['name']} — Core Review');
      }
    }
    if (units.isEmpty) {
      units.add('Focused Study & Revision Block');
    }

    final generated = <Map<String, dynamic>>[];
    final today = startDate ?? DateTime.now();
    final targetMins = (dailyHours * 60).round();
    const blockMins = 45;
    final dayStart = ramadanMode ? 330 : 360;
    final dayEnd = ramadanMode ? 1380 : 1320;
    var unitIdx = 0;

    for (var d = 0; d < 7; d++) {
      final date = today.add(Duration(days: d));
      if (skipEidDays && OfflinePrayerService.isEidDay(date)) {
        continue;
      }
      final blocked = OfflinePrayerService.buildBlockedWindows(
        method: prayerMethod,
        madhab: prayerMadhab,
        ramadanMode: ramadanMode,
        offsets: prayerOffsets,
        date: date,
      );
      final dateStr = date.toIso8601String().split('T').first;
      final dow = date.weekday - 1; // 0=Mon..6=Sun
      final dayBlocked = blocked
          .where((w) => w.dayOfWeek == null || w.dayOfWeek == dow)
          .map((w) => (_toMins(w.startTime), _toMins(w.endTime)))
          .toList();

      var scheduled = 0;
      var cursor = dayStart;
      while (scheduled + blockMins <= targetMins && cursor + blockMins <= dayEnd) {
        final slotEnd = cursor + blockMins;
        final conflict = dayBlocked.where((b) => cursor < b.$2 && b.$1 < slotEnd).toList();
        if (conflict.isNotEmpty) {
          cursor = (conflict.first.$2 + 5) > (cursor + 15) ? conflict.first.$2 + 5 : cursor + 15;
          continue;
        }
        generated.add({
          'id': '${dateStr}_${cursor}_$unitIdx',
          'title': units[unitIdx % units.length],
          'scheduled_date': dateStr,
          'start_time': _toHhmm(cursor),
          'duration_minutes': blockMins,
          'status': 'planned',
        });
        unitIdx++;
        scheduled += blockMins;
        cursor = slotEnd + 15;
      }
    }
    state = PlannerState(subjects: state.subjects, topics: state.topics, exams: state.exams, planItems: generated, sessions: state.sessions);
    await _store.saveList('planner', 'plan_items', generated);
  }

  Future<void> reorderPlanItems(int oldIndex, int newIndex) async {
    final next = List<Map<String, dynamic>>.from(state.planItems);
    if (newIndex > oldIndex) newIndex--;
    final item = next.removeAt(oldIndex);
    next.insert(newIndex, item);
    state = PlannerState(subjects: state.subjects, topics: state.topics, exams: state.exams, planItems: next, sessions: state.sessions);
    await _store.saveList('planner', 'plan_items', next);
  }

  Future<void> reorderPlanItemsAdjusted(int oldIndex, int newIndex) async {
    final next = List<Map<String, dynamic>>.from(state.planItems);
    final item = next.removeAt(oldIndex);
    next.insert(newIndex, item);
    state = PlannerState(subjects: state.subjects, topics: state.topics, exams: state.exams, planItems: next, sessions: state.sessions);
    await _store.saveList('planner', 'plan_items', next);
  }

  Future<void> setPlanStatus(String id, String status) async {
    final next = state.planItems.map((p) => p['id'] == id ? {...p, 'status': status} : p).toList();
    state = PlannerState(subjects: state.subjects, topics: state.topics, exams: state.exams, planItems: next, sessions: state.sessions);
    await _store.saveList('planner', 'plan_items', next);
  }

  Future<int> recoverMissedGently() async {
    var count = 0;
    final tomorrow = DateTime.now().add(const Duration(days: 1)).toIso8601String().split('T').first;
    final next = state.planItems.map((p) {
      if (p['status'] == 'missed') {
        count++;
        final title = (p['title'] as String).startsWith('[Recovery]') ? p['title'] : '[Recovery] ${p['title']}';
        return {...p, 'status': 'planned', 'scheduled_date': tomorrow, 'title': title};
      }
      return p;
    }).toList();
    state = PlannerState(subjects: state.subjects, topics: state.topics, exams: state.exams, planItems: next, sessions: state.sessions);
    await _store.saveList('planner', 'plan_items', next);
    return count;
  }

  Future<void> logStudySession({required int minutes, String subjectName = 'General', bool pausedForPrayer = false}) async {
    final next = List<Map<String, dynamic>>.from(state.sessions)
      ..insert(0, {
        'id': DateTime.now().microsecondsSinceEpoch.toString(),
        'subject': subjectName,
        'duration_minutes': minutes,
        'paused_for_prayer': pausedForPrayer,
        'completed_at': DateTime.now().toUtc().toIso8601String(),
      });
    state = PlannerState(subjects: state.subjects, topics: state.topics, exams: state.exams, planItems: state.planItems, sessions: next);
    await _store.saveList('planner', 'study_sessions', next);
  }

  int computeStreakDays() {
    final days = state.sessions
        .map((s) => DateTime.parse(s['completed_at'] as String).toLocal())
        .map((d) => DateTime(d.year, d.month, d.day))
        .toSet()
        .toList()
      ..sort();
    if (days.isEmpty) return 0;
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    if (today.difference(days.last).inDays > 1) return 0;
    var streak = 1;
    for (var i = days.length - 1; i > 0; i--) {
      if (days[i].difference(days[i - 1]).inDays == 1) {
        streak++;
      } else {
        break;
      }
    }
    return streak;
  }

  List<String> earnedBadges() {
    final totalMins = state.sessions.fold<int>(0, (sum, s) => sum + (s['duration_minutes'] as int? ?? 0));
    final streak = computeStreakDays();
    final badges = <String>[];
    if (state.sessions.isNotEmpty) badges.add('First Step');
    if (streak >= 3) badges.add('3-Day Steady Seeker');
    if (totalMins >= 120) badges.add('2-Hour Deep Focus');
    if (state.exams.isNotEmpty) badges.add('Exam Prepared');
    return badges;
  }

  void refreshFromDisk() {
    state = _load(_store);
  }
}

class WellbeingNotifier extends StateNotifier<({List<Map<String, dynamic>> moods, List<Map<String, dynamic>> journals, List<Map<String, dynamic>> reflections})> {
  WellbeingNotifier(this._store)
      : super((
          moods: _store.getList('wellbeing', 'mood_checkins'),
          journals: _store.getList('journal', 'entries'),
          reflections: _store.getList('wellbeing', 'weekly_reflections'),
        ));

  final LocalStore _store;

  Future<void> addMood(int score, String label, int stress, String note) async {
    final next = List<Map<String, dynamic>>.from(state.moods)
      ..insert(0, {
        'id': DateTime.now().microsecondsSinceEpoch.toString(),
        'mood_score': score,
        'emotion_label': label,
        'stress_level': stress,
        'note': note,
        'created_at': DateTime.now().toIso8601String(),
      });
    state = (moods: next, journals: state.journals, reflections: state.reflections);
    await _store.saveList('wellbeing', 'mood_checkins', next);
  }

  Future<void> addJournal(String promptType, String title, String content) async {
    final next = List<Map<String, dynamic>>.from(state.journals)
      ..insert(0, {
        'id': DateTime.now().microsecondsSinceEpoch.toString(),
        'prompt_type': promptType,
        'title': title,
        'content': content,
        'created_at': DateTime.now().toIso8601String(),
      });
    state = (moods: state.moods, journals: next, reflections: state.reflections);
    await _store.saveList('journal', 'entries', next);
  }

  Future<void> addReflection(String wins, String challenges, String gratitude, String nextNiyyah) async {
    final next = List<Map<String, dynamic>>.from(state.reflections)
      ..insert(0, {
        'id': DateTime.now().microsecondsSinceEpoch.toString(),
        'wins': wins,
        'challenges': challenges,
        'gratitude': gratitude,
        'next_niyyah': nextNiyyah,
        'created_at': DateTime.now().toIso8601String(),
      });
    state = (moods: state.moods, journals: state.journals, reflections: next);
    await _store.saveList('wellbeing', 'weekly_reflections', next);
  }

  void refreshFromDisk() {
    state = (
      moods: _store.getList('wellbeing', 'mood_checkins'),
      journals: _store.getList('journal', 'entries'),
      reflections: _store.getList('wellbeing', 'weekly_reflections'),
    );
  }
}

final localStoreProvider = Provider<LocalStore>((ref) => LocalStore.instance);
final apiClientProvider = Provider<ApiClient>((ref) => ApiClient());

final settingsProvider = StateNotifierProvider<SettingsNotifier, SettingsState>(
  (ref) => SettingsNotifier(ref.watch(localStoreProvider), ref.watch(apiClientProvider)),
);

final favoritesProvider = StateNotifierProvider<FavoritesNotifier, List<String>>(
  (ref) => FavoritesNotifier(ref.watch(localStoreProvider)),
);

final plannerProvider = StateNotifierProvider<PlannerNotifier, PlannerState>(
  (ref) => PlannerNotifier(ref.watch(localStoreProvider)),
);

final wellbeingProvider = StateNotifierProvider<
    WellbeingNotifier,
    ({List<Map<String, dynamic>> moods, List<Map<String, dynamic>> journals, List<Map<String, dynamic>> reflections})>(
  (ref) => WellbeingNotifier(ref.watch(localStoreProvider)),
);
