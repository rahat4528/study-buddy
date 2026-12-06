import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart';

import 'package:study_buddy/core/l10n/app_localizations.dart';
import 'package:study_buddy/core/providers/app_providers.dart';

class SafetyScreen extends ConsumerWidget {
  const SafetyScreen({super.key, this.languageOverride});

  final String? languageOverride;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final settings = ref.watch(settingsProvider);
    final store = ref.watch(localStoreProvider);
    final lang = languageOverride ?? settings.language;
    final country = settings.countryCode.toUpperCase();

    final matching = store.helplines.where((h) {
      final c = (h['country_code'] as String).toUpperCase();
      return c == country || c == 'INTL';
    }).toList();
    matching.sort((a, b) {
      final aExact = (a['country_code'] as String).toUpperCase() == country ? 0 : 1;
      final bExact = (b['country_code'] as String).toUpperCase() == country ? 0 : 1;
      return aExact.compareTo(bExact);
    });

    final displayList = matching.isNotEmpty ? matching : store.helplines;

    final gentleMessage = lang == 'bn'
        ? 'আপনি এখন খুব কঠিন সময়ের মধ্য দিয়ে যাচ্ছেন, এবং আপনার জীবন অত্যন্ত মূল্যবান। দয়া করে এই মুহূর্তে একা থাকবেন না।'
        : 'You are carrying a lot right now, and your life matters. Please do not stay alone with this.';

    final trustedPrompt = lang == 'bn'
        ? 'এখনই আপনার মা-বাবা, ঘনিষ্ঠ বন্ধু, শিক্ষক বা ক্যাম্পাস কাউন্সেলরের সাথে কথা বলুন।'
        : 'Please reach out to a parent, close friend, teacher, or university counselor right now.';

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.t('crisisTitle')),
        backgroundColor: const Color(0xFFE7F1EC),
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
          const SizedBox(height: 16),
          Text(
            lang == 'bn' ? 'জরুরি ও মানসিক সহায়তা হেল্পলাইন ($country)' : 'Support & Emergency Helplines ($country)',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 8),
          for (final h in displayList)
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
