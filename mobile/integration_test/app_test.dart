import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:integration_test/integration_test.dart';

import 'package:study_buddy/core/storage/local_store.dart';
import 'package:study_buddy/main.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('End-to-end offline student journey', (tester) async {
    GoogleFonts.config.allowRuntimeFetching = false;
    final tmp = await Directory.systemTemp.createTemp('sb_integ_');
    await LocalStore.instance.init(testPath: tmp.path);
    await LocalStore.instance.deleteAllLocalData();

    await tester.pumpWidget(const ProviderScope(child: StudyBuddyApp()));
    await tester.pumpAndSettle();

    final startBtn = find.text('Start as Muslim Student');
    await tester.scrollUntilVisible(startBtn, 300.0, scrollable: find.byType(Scrollable).first);
    await tester.tap(startBtn);
    await tester.pumpAndSettle();

    expect(find.text("Today's Ayah"), findsOneWidget);
    await tester.tap(find.text('Planner'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Generate Prayer-Aware Plan'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Focused Study'), findsWidgets);
  });
}
