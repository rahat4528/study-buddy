import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/providers/app_providers.dart';
import 'package:study_buddy/features/content/library_screen.dart';
import 'package:study_buddy/features/duas/duas_screen.dart';
import 'package:study_buddy/features/focus/focus_screen.dart';
import 'package:study_buddy/features/home/home_screen.dart';
import 'package:study_buddy/features/journal/journal_screen.dart';
import 'package:study_buddy/features/onboarding/onboarding_screen.dart';
import 'package:study_buddy/features/planner/planner_screen.dart';
import 'package:study_buddy/features/safety/safety_screen.dart';
import 'package:study_buddy/features/settings/settings_screen.dart';
import 'package:study_buddy/features/stress/stress_screen.dart';

final routerProvider = Provider<GoRouter>((ref) {
  final onboarded = ref.read(settingsProvider).onboarded;

  return GoRouter(
    initialLocation: onboarded ? '/home' : '/onboarding',
    routes: [
      GoRoute(path: '/onboarding', builder: (_, __) => const OnboardingScreen()),
      GoRoute(path: '/library', builder: (_, __) => const LibraryScreen()),
      GoRoute(path: '/duas', builder: (_, __) => const DuasScreen()),
      GoRoute(path: '/journal', builder: (_, __) => const JournalScreen()),
      GoRoute(path: '/safety', builder: (_, __) => const SafetyScreen()),
      ShellRoute(
        builder: (context, state, child) {
          final l10n = AppLocalizations.of(context);
          final loc = state.uri.path;
          var idx = 0;
          if (loc.startsWith('/planner')) idx = 1;
          if (loc.startsWith('/focus')) idx = 2;
          if (loc.startsWith('/wellbeing')) idx = 3;
          if (loc.startsWith('/settings')) idx = 4;

          return Scaffold(
            body: child,
            bottomNavigationBar: NavigationBar(
              selectedIndex: idx,
              onDestinationSelected: (i) {
                switch (i) {
                  case 0:
                    context.go('/home');
                  case 1:
                    context.go('/planner');
                  case 2:
                    context.go('/focus');
                  case 3:
                    context.go('/wellbeing');
                  case 4:
                    context.go('/settings');
                }
              },
              destinations: [
                NavigationDestination(icon: const Icon(Icons.home_outlined), label: l10n.t('home')),
                NavigationDestination(icon: const Icon(Icons.calendar_today_outlined), label: l10n.t('planner')),
                NavigationDestination(icon: const Icon(Icons.timer_outlined), label: l10n.t('focus')),
                NavigationDestination(icon: const Icon(Icons.spa_outlined), label: l10n.t('wellbeing')),
                NavigationDestination(icon: const Icon(Icons.settings_outlined), label: l10n.t('settings')),
              ],
            ),
          );
        },
        routes: [
          GoRoute(path: '/home', builder: (_, __) => const HomeScreen()),
          GoRoute(path: '/planner', builder: (_, __) => const PlannerScreen()),
          GoRoute(path: '/focus', builder: (_, __) => const FocusScreen()),
          GoRoute(path: '/wellbeing', builder: (_, __) => const StressScreen()),
          GoRoute(path: '/settings', builder: (_, __) => const SettingsScreen()),
        ],
      ),
    ],
  );
});
