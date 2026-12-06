import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import 'package:study_buddy/core/crypto/sync_crypto.dart';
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
              title: Text(l10n.t('needSupportNow')),
              subtitle: const Text('Immediate calm support & local emergency resources'),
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
          ListTile(
            leading: const Icon(Icons.schedule),
            title: const Text('Prayer Minute Offsets'),
            subtitle: Text(
              settings.prayerOffsets.isEmpty
                  ? 'Prayer times are calculated estimates (0 min offset).'
                  : 'Calculated estimates • Offsets: ${settings.prayerOffsets.entries.map((e) => '${e.key} ${e.value >= 0 ? '+${e.value}' : '${e.value}'}m').join(', ')}',
            ),
            trailing: const Icon(Icons.tune),
            onTap: () async {
              final draft = Map<String, int>.from(settings.prayerOffsets);
              const prayers = ['Fajr', 'Dhuhr', 'Asr', 'Maghrib', 'Isha'];
              await showDialog<void>(
                context: context,
                builder: (ctx) => StatefulBuilder(
                  builder: (ctx, setDlgState) => AlertDialog(
                    title: const Text('Adjust Prayer Minute Offsets'),
                    content: SingleChildScrollView(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Text('Prayer times are calculated estimates. Fine-tune if your local masjid differs.'),
                          const SizedBox(height: 8),
                          for (final p in prayers)
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Text(p),
                                Row(
                                  children: [
                                    IconButton(
                                      icon: const Icon(Icons.remove),
                                      onPressed: () => setDlgState(() {
                                        draft[p] = ((draft[p] ?? 0) - 1).clamp(-30, 30);
                                      }),
                                    ),
                                    Text('${draft[p] ?? 0}m'),
                                    IconButton(
                                      icon: const Icon(Icons.add),
                                      onPressed: () => setDlgState(() {
                                        draft[p] = ((draft[p] ?? 0) + 1).clamp(-30, 30);
                                      }),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                        ],
                      ),
                    ),
                    actions: [
                      TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Cancel')),
                      FilledButton(
                        onPressed: () async {
                          await notifier.update(prayerOffsets: draft);
                          if (ctx.mounted) Navigator.of(ctx).pop();
                        },
                        child: const Text('Save'),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
          ListTile(
            leading: const Icon(Icons.person_pin_circle_outlined),
            title: const Text('Trusted Contact (On Device Only)'),
            subtitle: Text(
              settings.trustedContactName.isEmpty
                  ? 'Optional contact for one-tap Call/SMS on the Safety screen'
                  : '${settings.trustedContactName} (${settings.trustedContactPhone})',
            ),
            trailing: const Icon(Icons.edit_outlined),
            onTap: () async {
              final nameCtrl = TextEditingController(text: settings.trustedContactName);
              final phoneCtrl = TextEditingController(text: settings.trustedContactPhone);
              await showDialog<void>(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('Trusted Contact (Saved Locally)'),
                  content: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      TextField(controller: nameCtrl, decoration: const InputDecoration(labelText: 'Name')),
                      const SizedBox(height: 8),
                      TextField(
                        controller: phoneCtrl,
                        keyboardType: TextInputType.phone,
                        decoration: const InputDecoration(labelText: 'Phone Number'),
                      ),
                    ],
                  ),
                  actions: [
                    TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Cancel')),
                    FilledButton(
                      onPressed: () async {
                        await notifier.update(
                          trustedContactName: nameCtrl.text.trim(),
                          trustedContactPhone: phoneCtrl.text.trim(),
                        );
                        if (ctx.mounted) Navigator.of(ctx).pop();
                      },
                      child: const Text('Save'),
                    ),
                  ],
                ),
              );
            },
          ),
          const Divider(height: 24),
          if (settings.isUnder13)
            const ListTile(
              leading: Icon(Icons.lock, color: Color(0xFF1E6B4F)),
              title: Text('Under-13 Local-Only Mode'),
              subtitle: Text('Cloud account, encrypted sync, and telemetry are disabled for users under 13.'),
            )
          else
            ListTile(
              leading: const Icon(Icons.cloud_sync_outlined),
              title: const Text('Opt-in AES-GCM Encrypted Sync'),
              subtitle: const Text('Encrypts journal & mood data on-device before upload; server never sees plaintext'),
              onTap: () async {
                final api = ref.read(apiClientProvider);
                if (api.accessToken == null) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('Using offline guest mode. Sign in during onboarding or settings to enable sync.')),
                  );
                  return;
                }
                final payload = {
                  'journal_entries': store.getList('journal', 'entries'),
                  'mood_checkins': store.getList('wellbeing', 'mood_checkins'),
                };
                final encrypted = await SyncCrypto.encryptPayload(data: payload, deviceKeyBytes: store.deviceAesKey);
                final ok = await api.uploadEncryptedBlob('journal_and_mood', encrypted);
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text(ok ? 'Encrypted backup uploaded (AES-256-GCM).' : 'Sync failed (offline).')),
                  );
                }
              },
            ),
          ListTile(
            leading: const Icon(Icons.system_update_outlined),
            title: const Text('Check Verified Content Pack Update'),
            subtitle: const Text('Downloads latest signed content pack and verifies SHA-256 checksum'),
            onTap: () async {
              final pack = await ref.read(apiClientProvider).fetchLatestContentPack();
              if (pack == null) {
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Offline or no pack reachable.')));
                }
                return;
              }
              final applied = await store.verifyAndApplyContentPack(pack);
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text(applied ? 'Verified content pack v${pack['version']} applied.' : 'Checksum verification failed!')),
                );
              }
            },
          ),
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
          ListTile(
            leading: const Icon(Icons.feedback_outlined),
            title: const Text('Send Anonymous Feedback'),
            subtitle: const Text('Opens an optional email draft with zero account or device identifiers'),
            onTap: () async {
              final uri = Uri(
                scheme: 'mailto',
                path: 'feedback@studybuddy.app',
                query: 'subject=Study%20Buddy%20Anonymous%20Feedback&body=App%20feedback%20(no%20personal%20identifiers%20included):',
              );
              final opened = await launchUrl(uri);
              if (!opened && context.mounted) {
                await Clipboard.setData(const ClipboardData(text: 'feedback@studybuddy.app'));
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('Email feedback@studybuddy.app copied to clipboard.')),
                  );
                }
              }
            },
          ),
          const ListTile(
            leading: Icon(Icons.verified_outlined),
            title: Text('About & Content Sources'),
            subtitle: Text(
              'Quran Arabic text: Tanzil Project (Uthmani, CC BY 3.0, tanzil.net). '
              'Quran Translators: Saheeh International (EN), Muhiuddin Khan (BN), Fateh Muhammad Jalandhry (UR). '
              'Hadith: Sahih al-Bukhari (Fath al-Bari numbering; Tr. Dr. M. Muhsin Khan) & '
              'Sahih Muslim (Muhammad Fu\'ad Abd al-Baqi numbering; Tr. Abdul Hamid Siddiqui) with Sunnah.com references via fawazahmed0/hadith-api (Unlicense). '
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
