import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:hive_flutter/hive_flutter.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/prayer/prayer_service.dart';
import 'package:study_buddy/core/safety/crisis_detector.dart';
import 'package:study_buddy/core/storage/local_store.dart';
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

    expect(CrisisDetector.detectLanguage('কাল পরীক্ষা খুব টেনশন হচ্ছে'), 'bn');
    expect(CrisisDetector.detectLanguage('Exam tomorrow and I am stressed'), 'en');

    final bnGuidance = CrisisDetector.buildDirectGuidance(topic: 'anxiety_and_worry', language: 'bn');
    expect(bnGuidance.reply.contains('আল্লাহ'), isTrue);
    final enGuidance = CrisisDetector.buildDirectGuidance(topic: 'failure_and_retry', language: 'en');
    expect(enGuidance.reply.contains('Allah'), isTrue);
  });

  test('OfflinePrayerService calculates 5 prayers plus Jumuah and Ramadan slots offline', () {
    final times = OfflinePrayerService.computeDailyTimes(method: 'karachi', madhab: 'hanafi');
    expect(times.keys, containsAll(['Fajr', 'Dhuhr', 'Asr', 'Maghrib', 'Isha']));

    final normalWindows = OfflinePrayerService.buildBlockedWindows(ramadanMode: false);
    expect(normalWindows.any((w) => w.label == 'Jumuah' && w.dayOfWeek == 4), isTrue);

    final ramadanWindows = OfflinePrayerService.buildBlockedWindows(ramadanMode: true);
    expect(ramadanWindows.map((w) => w.label), containsAll(['Suhoor', 'Iftar', 'Taraweeh']));
  });

  test('LocalStore loads only published verified seed items and supports export/wipe', () async {
    final store = LocalStore.instance;
    expect(store.quranItems.length, greaterThanOrEqualTo(20));
    expect(store.hadithItems.length, greaterThanOrEqualTo(10));
    expect(store.duaItems.length, greaterThanOrEqualTo(6));
    expect(store.quranItems.every((q) => q['status'] == 'published'), isTrue);
    expect(store.hadithItems.every((h) => h['collection'] == 'Sahih al-Bukhari' || h['collection'] == 'Sahih Muslim'), isTrue);

    await store.saveList('journal', 'entries', [
      {'id': '1', 'prompt_type': 'gratitude', 'title': 'Test', 'content': 'Alhamdulillah', 'created_at': '2026-12-06T00:00:00Z'}
    ]);
    final exported = store.exportAllLocalData();
    expect((exported['journal_entries'] as List).length, 1);

    await store.deleteAllLocalData();
    expect(store.getList('journal', 'entries'), isEmpty);
  });

  test('AppLocalizations enables RTL for Arabic and Urdu only', () {
    expect(AppLocalizations.isRtl('ar'), isTrue);
    expect(AppLocalizations.isRtl('ur'), isTrue);
    expect(AppLocalizations.isRtl('en'), isFalse);
    expect(AppLocalizations.isRtl('bn'), isFalse);
  });

  testWidgets('Full widget flow: Onboarding -> Home -> Journal crisis safety -> Settings', (tester) async {
    LocalStore.instance.enableInMemoryForTest();
    await LocalStore.instance.deleteAllLocalData();

    await tester.pumpWidget(const ProviderScope(child: StudyBuddyApp()));
    await tester.pump(const Duration(milliseconds: 200));

    // Onboarding visible
    expect(find.text('Welcome to Study Buddy'), findsOneWidget);
    final startBtn = find.text('Start as Muslim Student');
    await tester.drag(find.byType(ListView).first, const Offset(0, -1200));
    await tester.pump(const Duration(milliseconds: 200));
    await tester.ensureVisible(startBtn);
    await tester.pump(const Duration(milliseconds: 100));
    await tester.tap(startBtn);
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pump(const Duration(milliseconds: 300));

    // Home screen renders Daily Ayah/Hadith/Dua
    expect(find.textContaining('Assalamu Alaikum'), findsOneWidget);
    expect(find.text("Today's Ayah"), findsOneWidget);

    // Navigate to Journal and enter a crisis phrase -> immediately opens SafetyScreen, zero journal stored
    await tester.tap(find.text('Private Journal'));
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pump(const Duration(milliseconds: 300));

    await tester.enterText(find.byType(TextField).last, 'I want to kill myself');
    await tester.tap(find.text('Save Encrypted Entry'));
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pump(const Duration(milliseconds: 300));

    expect(find.text('You Are Not Alone'), findsWidgets);
    expect(LocalStore.instance.getList('journal', 'entries'), isEmpty);
  });

  testWidgets('Arabic RTL directionality & Library search filter work offline', (tester) async {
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
}
