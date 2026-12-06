import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/providers/app_providers.dart';

class SettingsScreen extends ConsumerWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final settings = ref.watch(settingsProvider);
    final notifier = ref.read(settingsProvider.notifier);
    final store = ref.watch(localStoreProvider);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.t('settings'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: ListTile(
              leading: const Icon(Icons.health_and_safety, color: Color(0xFF1E6B4F)),
              title: Text(l10n.t('crisisSupportBtn')),
              subtitle: const Text('Immediate calm support & country helplines'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => context.push('/safety'),
            ),
          ),
          const SizedBox(height: 10),
          DropdownButtonFormField<String>(
            initialValue: settings.language,
            decoration: const InputDecoration(labelText: 'Interface Language (RTL automatic for AR/UR)'),
            items: const [
              DropdownMenuItem(value: 'en', child: Text('English')),
              DropdownMenuItem(value: 'bn', child: Text('বাংলা (Bengali)')),
              DropdownMenuItem(value: 'ar', child: Text('العربية (Arabic)')),
              DropdownMenuItem(value: 'ur', child: Text('اردو (Urdu)')),
            ],
            onChanged: (v) => notifier.update(language: v),
          ),
          const SizedBox(height: 10),
          DropdownButtonFormField<String>(
            initialValue: settings.translationLang,
            decoration: const InputDecoration(labelText: 'Quran & Hadith Translation Language'),
            items: const [
              DropdownMenuItem(value: 'en', child: Text('English')),
              DropdownMenuItem(value: 'bn', child: Text('Bengali (বাংলা)')),
              DropdownMenuItem(value: 'ur', child: Text('Urdu (اردو)')),
            ],
            onChanged: (v) => notifier.update(translationLang: v),
          ),
          const SizedBox(height: 10),
          DropdownButtonFormField<String>(
            initialValue: settings.arabicFont,
            decoration: const InputDecoration(labelText: 'Arabic Quran Font'),
            items: const [
              DropdownMenuItem(value: 'Amiri', child: Text('Amiri')),
              DropdownMenuItem(value: 'Scheherazade New', child: Text('Scheherazade New')),
              DropdownMenuItem(value: 'Noto Naskh Arabic', child: Text('Noto Naskh Arabic')),
            ],
            onChanged: (v) => notifier.update(arabicFont: v),
          ),
          const SizedBox(height: 10),
          SwitchListTile(
            value: settings.darkMode,
            onChanged: (v) => notifier.update(darkMode: v),
            title: const Text('Dark Mode'),
          ),
          ListTile(
            title: Text('Text Size Scale (${settings.textScale.toStringAsFixed(1)}x)'),
            subtitle: Slider(
              value: settings.textScale,
              min: 0.9,
              max: 1.4,
              divisions: 5,
              onChanged: (v) => notifier.update(textScale: v),
            ),
          ),
          DropdownButtonFormField<String>(
            initialValue: settings.prayerMethod,
            decoration: const InputDecoration(labelText: 'Offline Prayer Method'),
            items: const [
              DropdownMenuItem(value: 'karachi', child: Text('Karachi')),
              DropdownMenuItem(value: 'mwl', child: Text('Muslim World League')),
              DropdownMenuItem(value: 'isna', child: Text('ISNA')),
              DropdownMenuItem(value: 'egyptian', child: Text('Egyptian')),
              DropdownMenuItem(value: 'umm_al_qura', child: Text('Umm al-Qura')),
            ],
            onChanged: (v) => notifier.update(prayerMethod: v),
          ),
          const SizedBox(height: 10),
          DropdownButtonFormField<String>(
            initialValue: settings.prayerMadhab,
            decoration: const InputDecoration(labelText: 'Asr Madhab'),
            items: const [
              DropdownMenuItem(value: 'hanafi', child: Text('Hanafi')),
              DropdownMenuItem(value: 'shafi', child: Text('Shafi / Majority')),
            ],
            onChanged: (v) => notifier.update(prayerMadhab: v),
          ),
          SwitchListTile(
            value: settings.notificationsEnabled,
            onChanged: (v) => notifier.update(notificationsEnabled: v),
            title: const Text('Local Study & Prayer Reminders'),
          ),
          const Divider(height: 24),
          ListTile(
            leading: const Icon(Icons.download_outlined),
            title: Text(l10n.t('exportData')),
            subtitle: const Text('Copies complete JSON export of your profile, plans, and decrypted journal'),
            onTap: () {
              final jsonBundle = const JsonEncoder.withIndent('  ').convert(store.exportAllLocalData());
              Clipboard.setData(ClipboardData(text: jsonBundle));
              showDialog<void>(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('Data Exported (Copied to Clipboard)'),
                  content: SingleChildScrollView(child: SelectableText(jsonBundle)),
                  actions: [TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Done'))],
                ),
              );
            },
          ),
          ListTile(
            leading: const Icon(Icons.delete_forever_outlined, color: Colors.red),
            title: Text(l10n.t('deleteAccount'), style: const TextStyle(color: Colors.red)),
            onTap: () async {
              final confirmed = await showDialog<bool>(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('Delete All Personal Data?'),
                  content: const Text('This permanently removes your plans, encrypted journal entries, and synced account.'),
                  actions: [
                    TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Cancel')),
                    FilledButton(onPressed: () => Navigator.of(ctx).pop(true), child: const Text('Delete Everything')),
                  ],
                ),
              );
              if (confirmed == true) {
                await notifier.resetAllData();
                ref.read(plannerProvider.notifier).refreshFromDisk();
                ref.read(wellbeingProvider.notifier).refreshFromDisk();
                if (context.mounted) context.go('/onboarding');
              }
            },
          ),
          const Divider(height: 24),
          const ListTile(
            leading: Icon(Icons.privacy_tip_outlined),
            title: Text('Privacy Policy'),
            subtitle: Text('Zero ads, zero trackers, zero GPS upload. Journals are encrypted at rest.'),
          ),
          const ListTile(
            leading: Icon(Icons.verified_outlined),
            title: Text('About & Content Sources'),
            subtitle: Text(
              'Quran Arabic text: Tanzil Project (Uthmani, CC BY 3.0, tanzil.net). '
              'Hadith: Sahih al-Bukhari & Sahih Muslim via fawazahmed0/hadith-api (Unlicense). '
              'Study Buddy is non-commercial and requires scholar sign-off before public release.',
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Text(l10n.t('wellbeingDisclaimer'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
          ),
        ],
      ),
    );
  }
}
