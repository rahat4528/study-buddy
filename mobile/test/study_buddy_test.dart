import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:hive_flutter/hive_flutter.dart';

import 'package:study_buddy/core/crypto/sync_crypto.dart';
import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/network/api_client.dart';
import 'package:study_buddy/core/prayer/prayer_service.dart';
import 'package:study_buddy/core/providers/app_providers.dart';
import 'package:study_buddy/core/safety/crisis_detector.dart';
import 'package:study_buddy/core/storage/local_store.dart';
import 'package:study_buddy/features/content/library_screen.dart';
import 'package:study_buddy/features/safety/safety_screen.dart';
import 'package:study_buddy/features/settings/settings_screen.dart';
import 'package:study_buddy/features/stress/stress_screen.dart';
import 'package:study_buddy/main.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late Directory tempDir;

  setUpAll(() async {
    GoogleFonts.config.allowRuntimeFetching = false;
    tempDir = await Directory.systemTemp.createTemp('study_buddy_hive_test_');
    await LocalStore.instance.init(testPath: tempDir.path);
  });

  tearDownAll(() async {
    await Hive.close();
    try {
      if (tempDir.existsSync()) {
        tempDir.deleteSync(recursive: true);
      }
    } catch (_) {}
  });

  test('CrisisDetector catches English, Bengali, and Banglish signals', () {
    expect(CrisisDetector.containsCrisisSignal('I want to kill myself tonight'), isTrue);
    expect(CrisisDetector.containsCrisisSignal('আমি মরে যেতে চাই, বেঁচে থেকে লাভ নেই'), isTrue);
    expect(CrisisDetector.containsCrisisSignal('more jete chai ami'), isTrue);
    expect(CrisisDetector.containsCrisisSignal('I am anxious about my calculus exam'), isFalse);
  });

  test('OfflinePrayerService calculates 5 prayers, Jumuah, Hijri label, and Ramadan slots', () {
    final times = OfflinePrayerService.computeDailyTimes(method: 'karachi', madhab: 'hanafi');
    expect(times.keys, containsAll(['Fajr', 'Dhuhr', 'Asr', 'Maghrib', 'Isha']));

    final normalWindows = OfflinePrayerService.buildBlockedWindows(ramadanMode: false);
    expect(normalWindows.any((w) => w.label == 'Jumuah' && w.dayOfWeek == 4), isTrue);

    final ramadanWindows = OfflinePrayerService.buildBlockedWindows(ramadanMode: true);
    expect(ramadanWindows.map((w) => w.label), containsAll(['Suhoor', 'Iftar', 'Taraweeh']));
    expect(OfflinePrayerService.currentHijriLabel(), contains('AH'));
  });

  test('Planner generates zero study blocks overlapping any prayer window', () async {
    LocalStore.instance.enableInMemoryForTest();
    await LocalStore.instance.deleteAllLocalData();
    final planner = PlannerNotifier(LocalStore.instance);
    await planner.addSubject('Algorithms');
    await planner.generatePrayerAwareWeeklyPlan(
      dailyHours: 4.0,
      prayerMethod: 'karachi',
      prayerMadhab: 'hanafi',
      ramadanMode: false,
    );
    final blocked = OfflinePrayerService.buildBlockedWindows(method: 'karachi', madhab: 'hanafi', ramadanMode: false);
    int toMins(String hhmm) {
      final p = hhmm.split(':');
      return int.parse(p[0]) * 60 + int.parse(p[1]);
    }

    for (final item in planner.state.planItems) {
      final date = DateTime.parse(item['scheduled_date'] as String);
      final dow = date.weekday - 1;
      final start = toMins(item['start_time'] as String);
      final end = start + (item['duration_minutes'] as int);
      for (final w in blocked.where((b) => b.dayOfWeek == null || b.dayOfWeek == dow)) {
        final bStart = toMins(w.startTime);
        final bEnd = toMins(w.endTime);
        expect(start < bEnd && bStart < end, isFalse, reason: 'Overlap with ${w.label}');
      }
    }
  });

  test('SyncCrypto AES-256-GCM encrypts locally and rejects wrong passphrase', () async {
    final store = LocalStore.instance;
    final payload = {'journal': 'My private exam stress reflection', 'mood': 3};
    final encrypted = await SyncCrypto.encryptPayload(
      data: payload,
      deviceKeyBytes: store.deviceAesKey,
      passphrase: 'my-secret-passphrase',
    );
    expect(encrypted['alg'], 'AES-256-GCM');
    expect((encrypted['ciphertext_b64'] as String).contains('My private'), isFalse);

    final decrypted = await SyncCrypto.decryptPayload(
      blob: encrypted,
      deviceKeyBytes: store.deviceAesKey,
      passphrase: 'my-secret-passphrase',
    );
    expect(decrypted['journal'], 'My private exam stress reflection');

    await expectLater(
      () => SyncCrypto.decryptPayload(
        blob: encrypted,
        deviceKeyBytes: store.deviceAesKey,
        passphrase: 'wrong-passphrase',
      ),
      throwsA(anything),
    );
  });

  test('LocalStore loads dual-numbered published items, verifies content packs, and rejects tampered packs', () async {
    final store = LocalStore.instance;
    expect(store.quranItems.length, 60);
    expect(store.hadithItems.length, 40);
    expect(store.duaItems.length, 30);
    expect(store.articles.length, 30);
    expect(store.bundledHelplines.length, 9);
    expect(store.duaItems.every((d) => !['for_exams', 'exam_hall', 'after_results'].contains(d['category'])), isTrue);
    for (final h in store.hadithItems) {
      expect(['Fath al-Bari', "Muhammad Fu'ad Abd al-Baqi"], contains(h['numbering_system']));
      expect((h['sunnah_reference'] as String).startsWith('sunnah.com/'), isTrue);
    }

    final validPayload = {'tags': store.tags, 'quran_items': store.quranItems};
    final validHash = LocalStore.computePackSha256(validPayload);
    expect(await store.verifyAndApplyContentPack({'version': 2, 'sha256_checksum': validHash, 'payload': validPayload}), isTrue);

    // Tampered pack must be rejected
    expect(
      await store.verifyAndApplyContentPack({'version': 3, 'sha256_checksum': 'bad-hash', 'payload': validPayload}),
      isFalse,
    );
  });

  test('AppLocalizations enables RTL for Arabic and Urdu only', () {
    expect(AppLocalizations.isRtl('ar'), isTrue);
    expect(AppLocalizations.isRtl('ur'), isTrue);
    expect(AppLocalizations.isRtl('en'), isFalse);
    expect(AppLocalizations.isRtl('bn'), isFalse);
  });

  testWidgets('Full widget flow: Onboarding -> Home (Need support now?) -> Journal crisis safety -> Generic fallback', (tester) async {
    LocalStore.instance.enableInMemoryForTest();
    await LocalStore.instance.deleteAllLocalData();

    await tester.pumpWidget(const ProviderScope(child: StudyBuddyApp()));
    await tester.pump(const Duration(milliseconds: 200));

    expect(find.text('Welcome to Study Buddy'), findsOneWidget);
    final startBtn = find.text('Start as Muslim Student');
    await tester.drag(find.byType(ListView).first, const Offset(0, -1200));
    await tester.pump(const Duration(milliseconds: 200));
    await tester.ensureVisible(startBtn);
    await tester.pump(const Duration(milliseconds: 100));
    await tester.tap(startBtn);
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pump(const Duration(milliseconds: 300));

    // Home shows "Need support now?" button and Today's Ayah with translator
    expect(find.text('Need support now?'), findsOneWidget);
    expect(find.text("Today's Ayah"), findsOneWidget);
    expect(find.textContaining('Saheeh International'), findsWidgets);

    // Journal crisis safety flow -> opens SafetyScreen with generic emergency fallback, zero journal stored
    await tester.tap(find.text('Private Journal'));
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pump(const Duration(milliseconds: 300));

    await tester.enterText(find.byType(TextField).last, 'I want to kill myself');
    await tester.tap(find.text('Save Encrypted Entry'));
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pump(const Duration(milliseconds: 300));

    expect(find.text('You Are Not Alone'), findsWidgets);
    expect(find.textContaining('contact your local emergency services'), findsWidgets);
    expect(LocalStore.instance.getList('journal', 'entries'), isEmpty);
  });

  testWidgets('Arabic RTL directionality works offline', (tester) async {
    LocalStore.instance.enableInMemoryForTest();
    await LocalStore.instance.deleteAllLocalData();
    await LocalStore.instance.setSettings({
      'onboarded': true,
      'language': 'ar',
      'translation_lang': 'en',
    });

    await tester.pumpWidget(const ProviderScope(child: StudyBuddyApp()));
    await tester.pump(const Duration(milliseconds: 300));

    final dirFinder = find.byWidgetPredicate(
      (w) => w is Directionality && w.textDirection == TextDirection.rtl,
    );
    expect(dirFinder, findsWidgets);
  });

  test('Prayer minute offsets shift prayer times and Eid days are skipped in planner', () async {
    LocalStore.instance.enableInMemoryForTest();
    await LocalStore.instance.deleteAllLocalData();

    final baseDate = DateTime(2026, 3, 1);
    final baseTimes = OfflinePrayerService.computeDailyTimes(date: baseDate);
    final shiftedTimes = OfflinePrayerService.computeDailyTimes(
      date: baseDate,
      offsets: const {'Fajr': 5, 'Maghrib': -3},
    );
    expect(shiftedTimes['Fajr']!.difference(baseTimes['Fajr']!).inMinutes, 5);
    expect(shiftedTimes['Maghrib']!.difference(baseTimes['Maghrib']!).inMinutes, -3);

    DateTime? eidDate;
    for (var i = 0; i < 60; i++) {
      final candidate = baseDate.add(Duration(days: i));
      if (OfflinePrayerService.isEidDay(candidate)) {
        eidDate = candidate;
        break;
      }
    }
    expect(eidDate, isNotNull);

    final planner = PlannerNotifier(LocalStore.instance);
    await planner.addSubject('Physics');
    await planner.generatePrayerAwareWeeklyPlan(
      dailyHours: 3.0,
      prayerMethod: 'karachi',
      prayerMadhab: 'hanafi',
      ramadanMode: false,
      startDate: eidDate!.subtract(const Duration(days: 1)),
    );
    final eidStr = eidDate.toIso8601String().split('T').first;
    expect(planner.state.planItems.any((p) => p['scheduled_date'] == eidStr), isFalse);
    expect(planner.state.planItems, isNotEmpty);
  });

  testWidgets('Under-13 age band enforces local-only mode and hides cloud sync in Settings', (tester) async {
    LocalStore.instance.enableInMemoryForTest();
    await LocalStore.instance.deleteAllLocalData();

    final notifier = SettingsNotifier(LocalStore.instance, ApiClient());
    await notifier.update(ageBand: 'under_13', isGuest: false, accountEmail: 'kid@example.com');
    expect(notifier.state.isUnder13, isTrue);
    expect(notifier.state.isGuest, isTrue);
    expect(notifier.state.accountEmail, '');

    await tester.pumpWidget(
      const ProviderScope(
        child: MaterialApp(home: SettingsScreen()),
      ),
    );
    await tester.pump(const Duration(milliseconds: 200));

    await tester.scrollUntilVisible(
      find.text('Under-13 Local-Only Mode'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Under-13 Local-Only Mode'), findsOneWidget);
    expect(find.text('Opt-in AES-GCM Encrypted Sync'), findsNothing);
    await tester.scrollUntilVisible(
      find.text('Send Anonymous Feedback'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Send Anonymous Feedback'), findsOneWidget);
  });

  testWidgets('SafetyScreen shows Trusted Contact Call/Message actions and bundled offline helplines', (tester) async {
    LocalStore.instance.enableInMemoryForTest();
    await LocalStore.instance.deleteAllLocalData();
    await LocalStore.instance.setSettings({
      'country_code': 'BD',
      'trusted_contact_name': 'Mother',
      'trusted_contact_phone': '+8801700000000',
    });

    await tester.pumpWidget(
      const ProviderScope(
        child: MaterialApp(home: SafetyScreen()),
      ),
    );
    await tester.pump(const Duration(milliseconds: 200));

    expect(find.text('Trusted Contact: Mother'), findsOneWidget);
    expect(find.text('Call Mother'), findsOneWidget);
    expect(find.text('Message'), findsOneWidget);
    expect(find.textContaining('Kaan Pete Roi'), findsOneWidget);
  });

  testWidgets('LibraryScreen filters by mood tag and separates Study/Wellbeing tips', (tester) async {
    LocalStore.instance.enableInMemoryForTest();
    await LocalStore.instance.deleteAllLocalData();

    await tester.pumpWidget(
      const ProviderScope(
        child: MaterialApp(home: LibraryScreen()),
      ),
    );
    await tester.pump(const Duration(milliseconds: 200));

    expect(find.text('Anxious'), findsOneWidget);
    await tester.tap(find.text('Anxious'));
    await tester.pump(const Duration(milliseconds: 200));

    await tester.scrollUntilVisible(
      find.textContaining('Practical Study & Wellbeing Tips'),
      400,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.textContaining('Practical Study & Wellbeing Tips'), findsOneWidget);
    await tester.drag(find.byType(ListView).last, const Offset(0, -150));
    await tester.pump(const Duration(milliseconds: 100));
    final hasTipBadge =
        find.text('Study tip').evaluate().isNotEmpty || find.text('Wellbeing tip').evaluate().isNotEmpty;
    expect(hasTipBadge, isTrue);
  });

  testWidgets('Overwhelmed flow triggers crisis SafetyScreen cleanly', (tester) async {
    LocalStore.instance.enableInMemoryForTest();
    await LocalStore.instance.deleteAllLocalData();

    final router = GoRouter(
      routes: [
        GoRoute(path: '/', builder: (_, __) => const StressScreen()),
        GoRoute(path: '/safety', builder: (_, __) => const SafetyScreen()),
      ],
    );

    await tester.pumpWidget(ProviderScope(child: MaterialApp.router(routerConfig: router)));
    await tester.pump(const Duration(milliseconds: 200));
    expect(find.byType(StressScreen), findsOneWidget);

    await tester.enterText(find.byType(TextField).first, 'ami more jete chai');
    await tester.tap(find.text('Get Calm Islamic Guidance'));
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('You Are Not Alone'), findsWidgets);
  });

  testWidgets('Mood check-in note triggers crisis SafetyScreen without storing crisis text', (tester) async {
    LocalStore.instance.enableInMemoryForTest();
    await LocalStore.instance.deleteAllLocalData();

    final router = GoRouter(
      routes: [
        GoRoute(path: '/', builder: (_, __) => const StressScreen()),
        GoRoute(path: '/safety', builder: (_, __) => const SafetyScreen()),
      ],
    );

    await tester.pumpWidget(ProviderScope(child: MaterialApp.router(routerConfig: router)));
    await tester.pump(const Duration(milliseconds: 200));
    expect(find.byType(StressScreen), findsOneWidget);

    final moodBtn = find.text('Save Check-in');
    await tester.drag(find.byType(ListView).first, const Offset(0, -350));
    await tester.pump(const Duration(milliseconds: 150));
    await tester.ensureVisible(moodBtn);
    final moodField = find.byType(TextField).last;
    await tester.ensureVisible(moodField);
    await tester.enterText(moodField, 'I want to end my life');
    await tester.tap(moodBtn);
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pump(const Duration(milliseconds: 300));

    expect(find.text('You Are Not Alone'), findsWidgets);
    expect(LocalStore.instance.getList('wellbeing', 'mood_checkins'), isEmpty);
  });
}
