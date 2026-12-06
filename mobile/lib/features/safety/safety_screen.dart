import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/providers/app_providers.dart';

/// Rule 6: Never hardcode helpline phone numbers in the app.
/// Fetches country helplines from the DB API when online (and caches locally),
/// and ALWAYS displays the generic local emergency services fallback.
class SafetyScreen extends ConsumerStatefulWidget {
  const SafetyScreen({super.key, this.languageOverride});

  final String? languageOverride;

  @override
  ConsumerState<SafetyScreen> createState() => _SafetyScreenState();
}

class _SafetyScreenState extends ConsumerState<SafetyScreen> {
  bool _loading = false;

  @override
  void initState() {
    super.initState();
    _refreshFromServer();
  }

  Future<void> _refreshFromServer() async {
    setState(() => _loading = true);
    final country = ref.read(settingsProvider).countryCode.toUpperCase();
    final remote = await ref.read(apiClientProvider).fetchHelplines(country);
    if (remote != null && remote.isNotEmpty) {
      await ref.read(localStoreProvider).cacheHelplines(remote);
    }
    if (mounted) setState(() => _loading = false);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final settings = ref.watch(settingsProvider);
    final store = ref.watch(localStoreProvider);
    final lang = widget.languageOverride ?? settings.language;
    final country = settings.countryCode.toUpperCase();

    final matching = store.syncedHelplines.where((h) {
      final c = (h['country_code'] as String? ?? '').toUpperCase();
      return c == country || c == 'INTL';
    }).toList();

    final gentleMessage = lang == 'bn'
        ? 'আপনি এখন খুব কঠিন সময়ের মধ্য দিয়ে যাচ্ছেন, এবং আপনার জীবন অত্যন্ত মূল্যবান। দয়া করে এই মুহূর্তে একা থাকবেন না।'
        : 'You are carrying a lot right now, and your life matters. Please do not stay alone with this.';

    final trustedPrompt = lang == 'bn'
        ? 'এখনই আপনার মা-বাবা, ঘনিষ্ঠ বন্ধু, শিক্ষক বা ক্যাম্পাস কাউন্সেলরের সাথে কথা বলুন।'
        : 'Please reach out to a parent, close friend, teacher, or university counselor right now.';

    final emergencyFallback = lang == 'bn'
        ? 'আপনি যদি তাৎক্ষণিক বিপদে থাকেন, অনুগ্রহ করে এখনই আপনার স্থানীয় জরুরি সেবায় যোগাযোগ করুন।'
        : 'If you are in immediate danger, contact your local emergency services right now.';

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.t('crisisTitle')),
        backgroundColor: const Color(0xFFE7F1EC),
        actions: [
          IconButton(
            tooltip: 'Refresh helplines',
            icon: const Icon(Icons.refresh),
            onPressed: _refreshFromServer,
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Card(
            color: const Color(0xFFE7F1EC),
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.favorite, color: Color(0xFF1E6B4F), size: 28),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          l10n.t('crisisTitle'),
                          style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Text(gentleMessage, style: Theme.of(context).textTheme.bodyLarge?.copyWith(height: 1.5)),
                  const SizedBox(height: 12),
                  Text(
                    trustedPrompt,
                    style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.w600),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          // Trusted contact card (saved strictly on device) if configured
          if (settings.trustedContactName.trim().isNotEmpty || settings.trustedContactPhone.trim().isNotEmpty) ...[
            Card(
              color: const Color(0xFFF3EFE6),
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.person_pin_circle, color: Color(0xFF1E6B4F)),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            settings.trustedContactName.trim().isNotEmpty
                                ? 'Trusted Contact: ${settings.trustedContactName.trim()}'
                                : 'Your Trusted Contact (Saved on Device)',
                            style: const TextStyle(fontWeight: FontWeight.bold),
                          ),
                        ),
                      ],
                    ),
                    if (settings.trustedContactPhone.trim().isNotEmpty) ...[
                      const SizedBox(height: 4),
                      Text(settings.trustedContactPhone.trim()),
                      const SizedBox(height: 10),
                      Wrap(
                        spacing: 8,
                        children: [
                          FilledButton.icon(
                            onPressed: () async {
                              final clean = settings.trustedContactPhone.replaceAll(RegExp(r'[^0-9+]'), '');
                              if (clean.isNotEmpty) {
                                await launchUrl(Uri.parse('tel:$clean'));
                              }
                            },
                            icon: const Icon(Icons.call),
                            label: Text('Call ${settings.trustedContactName.trim().isNotEmpty ? settings.trustedContactName.trim() : "Contact"}'),
                          ),
                          OutlinedButton.icon(
                            onPressed: () async {
                              final clean = settings.trustedContactPhone.replaceAll(RegExp(r'[^0-9+]'), '');
                              if (clean.isNotEmpty) {
                                await launchUrl(Uri.parse('sms:$clean'));
                              }
                            },
                            icon: const Icon(Icons.sms),
                            label: const Text('Message'),
                          ),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
          ],

          // Generic fallback ALWAYS visible even offline or without DB helplines
          Card(
            color: const Color(0xFFFDECEC),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Row(
                children: [
                  Icon(Icons.local_hospital, color: Colors.red.shade700),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      emergencyFallback,
                      style: TextStyle(fontWeight: FontWeight.w600, color: Colors.red.shade900),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),

          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                lang == 'bn' ? 'দেশভিত্তিক হেল্পলাইন ($country)' : 'Configured Helplines ($country)',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
              ),
              if (_loading) const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)),
            ],
          ),
          const SizedBox(height: 8),
          if (matching.isEmpty)
            const Card(
              child: Padding(
                padding: EdgeInsets.all(16),
                child: Text(
                  'Connect to the server to download verified country helplines from the database, or contact your local emergency services above.',
                ),
              ),
            )
          else
            for (final h in matching)
              Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: ListTile(
                  contentPadding: const EdgeInsets.all(14),
                  leading: CircleAvatar(
                    backgroundColor: h['is_emergency'] == true ? const Color(0xFFFDECEC) : const Color(0xFFE7F1EC),
                    child: Icon(
                      h['is_emergency'] == true ? Icons.local_hospital : Icons.support_agent,
                      color: h['is_emergency'] == true ? Colors.red.shade700 : const Color(0xFF1E6B4F),
                    ),
                  ),
                  title: Text('${h['name']} (${h['country_name']})', style: const TextStyle(fontWeight: FontWeight.w600)),
                  subtitle: Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text('${h['phone']} • ${h['hours']}\n${h['notes'] ?? ''}'),
                  ),
                  trailing: Wrap(
                    spacing: 4,
                    children: [
                      IconButton(
                        tooltip: 'Copy number',
                        icon: const Icon(Icons.copy),
                        onPressed: () {
                          Clipboard.setData(ClipboardData(text: h['phone'] as String));
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(content: Text('Copied ${h['phone']}')),
                          );
                        },
                      ),
                      IconButton(
                        tooltip: 'Call',
                        icon: const Icon(Icons.phone, color: Color(0xFF1E6B4F)),
                        onPressed: () async {
                          final phone = (h['phone'] as String).replaceAll(RegExp(r'[^0-9+]'), '');
                          if (phone.isNotEmpty) {
                            await launchUrl(Uri.parse('tel:$phone'));
                          }
                        },
                      ),
                    ],
                  ),
                ),
              ),
          const SizedBox(height: 12),
          Text(
            l10n.t('wellbeingDisclaimer'),
            style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.outline),
          ),
        ],
      ),
    );
  }
}
