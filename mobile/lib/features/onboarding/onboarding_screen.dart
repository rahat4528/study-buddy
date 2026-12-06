import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'package:study_buddy/core/notifications/notification_service.dart';
import 'package:study_buddy/core/providers/app_providers.dart';

class OnboardingScreen extends ConsumerStatefulWidget {
  const OnboardingScreen({super.key});

  @override
  ConsumerState<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends ConsumerState<OnboardingScreen> {
  final _nameController = TextEditingController(text: 'Student');
  final _subjectController = TextEditingController();
  final _examController = TextEditingController();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final _trustedNameController = TextEditingController();
  final _trustedPhoneController = TextEditingController();

  bool _selfConfirmedMuslim = true;
  bool _disclaimerAccepted = true;
  String _language = 'en';
  String _ageBand = '18_plus';
  String _educationLevel = 'university';
  String _countryCode = 'BD';
  double _dailyHours = 3.0;
  String _prayerMethod = 'karachi';
  String _prayerMadhab = 'hanafi';
  bool _notifications = true;
  bool _createAccount = false;
  DateTime _examDate = DateTime.now().add(const Duration(days: 14));
  bool _submitting = false;

  @override
  void dispose() {
    _nameController.dispose();
    _subjectController.dispose();
    _examController.dispose();
    _emailController.dispose();
    _passwordController.dispose();
    _trustedNameController.dispose();
    _trustedPhoneController.dispose();
    super.dispose();
  }

  Future<void> _finishOnboarding() async {
    if (!_selfConfirmedMuslim || !_disclaimerAccepted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please confirm the student notice and wellbeing disclaimer to continue.')),
      );
      return;
    }

    setState(() => _submitting = true);
    final settingsNotifier = ref.read(settingsProvider.notifier);
    final plannerNotifier = ref.read(plannerProvider.notifier);
    final api = ref.read(apiClientProvider);

    var isGuest = true;
    var email = '';
    final canUseCloud = _ageBand != 'under_13';
    if (canUseCloud && _createAccount && _emailController.text.contains('@') && _passwordController.text.length >= 8) {
      final res = await api.register(
        email: _emailController.text.trim(),
        password: _passwordController.text,
        displayName: _nameController.text.trim().isEmpty ? 'Student' : _nameController.text.trim(),
        language: _language,
        educationLevel: _educationLevel,
        countryCode: _countryCode,
      );
      if (res != null) {
        isGuest = false;
        email = _emailController.text.trim();
      }
    }
    if (_notifications) {
      await NotificationService.instance.requestPermissions();
    }
    // Store self-confirmation strictly on device only (never sent to server)
    await ref.read(localStoreProvider).setSetting('self_confirmed_local_only', true);

    await settingsNotifier.update(
      onboarded: true,
      displayName: _nameController.text.trim().isEmpty ? 'Student' : _nameController.text.trim(),
      language: _language,
      translationLang: _language == 'ar' ? 'en' : _language,
      educationLevel: _educationLevel,
      dailyStudyHours: _dailyHours,
      countryCode: _countryCode,
      prayerMethod: _prayerMethod,
      prayerMadhab: _prayerMadhab,
      notificationsEnabled: _notifications,
      isGuest: isGuest,
      accountEmail: email,
      ageBand: _ageBand,
      trustedContactName: _trustedNameController.text.trim(),
      trustedContactPhone: _trustedPhoneController.text.trim(),
    );

    if (_subjectController.text.trim().isNotEmpty) {
      await plannerNotifier.addSubject(_subjectController.text.trim(), difficulty: 3, priority: 4);
    }
    if (_examController.text.trim().isNotEmpty) {
      await plannerNotifier.addExam(_examController.text.trim(), _examDate);
    }

    if (mounted) {
      setState(() => _submitting = false);
      context.go('/home');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Welcome to Study Buddy')),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Card(
            color: const Color(0xFFE7F1EC),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Exam Support for Muslim Students',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'Built mainly for university students under exam stress. Grounded in the Holy Quran and Sahih al-Bukhari & Sahih Muslim only.',
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          CheckboxListTile(
            value: _selfConfirmedMuslim,
            onChanged: (v) => setState(() => _selfConfirmedMuslim = v ?? false),
            title: const Text('Self-confirmation'),
            subtitle: const Text('I understand Study Buddy is designed for Muslim students (no verification or extra religious data is collected).'),
          ),
          CheckboxListTile(
            value: _disclaimerAccepted,
            onChanged: (v) => setState(() => _disclaimerAccepted = v ?? false),
            title: const Text('Wellbeing & Scholar Notice'),
            subtitle: const Text('This app provides study and wellbeing support—not therapy or medical diagnosis. For religious rulings, consult a qualified scholar.'),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _nameController,
            decoration: const InputDecoration(labelText: 'First Name or Nickname'),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: _language,
            decoration: const InputDecoration(labelText: 'App Language (with RTL support)'),
            items: const [
              DropdownMenuItem(value: 'en', child: Text('English')),
              DropdownMenuItem(value: 'bn', child: Text('বাংলা (Bengali)')),
              DropdownMenuItem(value: 'ar', child: Text('العربية (Arabic - RTL)')),
              DropdownMenuItem(value: 'ur', child: Text('اردو (Urdu - RTL)')),
            ],
            onChanged: (v) => setState(() => _language = v ?? 'en'),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: _ageBand,
            decoration: const InputDecoration(labelText: 'Age Band (stored on device only)'),
            items: const [
              DropdownMenuItem(value: 'under_13', child: Text('Under 13 (Local-only privacy mode)')),
              DropdownMenuItem(value: '13_to_17', child: Text('13 to 17')),
              DropdownMenuItem(value: '18_plus', child: Text('18+ (University / Adult)')),
            ],
            onChanged: (v) {
              setState(() {
                _ageBand = v ?? '18_plus';
                if (_ageBand == 'under_13') {
                  _createAccount = false;
                }
              });
            },
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: _educationLevel,
            decoration: const InputDecoration(labelText: 'Education Level'),
            items: const [
              DropdownMenuItem(value: 'university', child: Text('University / Undergrad / Postgrad')),
              DropdownMenuItem(value: 'college', child: Text('College / High School')),
              DropdownMenuItem(value: 'school', child: Text('Secondary School')),
            ],
            onChanged: (v) => setState(() => _educationLevel = v ?? 'university'),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: _countryCode,
            decoration: const InputDecoration(labelText: 'Country (for local Crisis Helplines)'),
            items: const [
              DropdownMenuItem(value: 'BD', child: Text('Bangladesh (BD)')),
              DropdownMenuItem(value: 'US', child: Text('United States (US)')),
              DropdownMenuItem(value: 'GB', child: Text('United Kingdom (GB)')),
              DropdownMenuItem(value: 'MY', child: Text('Malaysia (MY)')),
              DropdownMenuItem(value: 'PK', child: Text('Pakistan (PK)')),
              DropdownMenuItem(value: 'INTL', child: Text('Other / International')),
            ],
            onChanged: (v) => setState(() => _countryCode = v ?? 'BD'),
          ),
          const SizedBox(height: 12),
          Text('Daily Study Goal: ${_dailyHours.toStringAsFixed(1)} hrs/day'),
          Slider(
            value: _dailyHours,
            min: 1.0,
            max: 10.0,
            divisions: 18,
            label: '${_dailyHours.toStringAsFixed(1)}h',
            onChanged: (v) => setState(() => _dailyHours = v),
          ),
          TextField(
            controller: _subjectController,
            decoration: const InputDecoration(labelText: 'First Course / Subject (optional)', hintText: 'e.g. Algorithms, Organic Chemistry'),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _examController,
            decoration: const InputDecoration(labelText: 'Next Exam Title (optional)', hintText: 'e.g. Midterm 1'),
          ),
          const SizedBox(height: 10),
          ListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text('Exam Date'),
            subtitle: Text(_examDate.toIso8601String().split('T').first),
            trailing: TextButton(
              onPressed: () async {
                final picked = await showDatePicker(
                  context: context,
                  initialDate: _examDate,
                  firstDate: DateTime.now(),
                  lastDate: DateTime.now().add(const Duration(days: 365)),
                );
                if (picked != null) setState(() => _examDate = picked);
              },
              child: const Text('Pick Date'),
            ),
          ),
          const Divider(),
          DropdownButtonFormField<String>(
            initialValue: _prayerMethod,
            decoration: const InputDecoration(labelText: 'Offline Prayer Calculation Method'),
            items: const [
              DropdownMenuItem(value: 'karachi', child: Text('University of Islamic Sciences, Karachi')),
              DropdownMenuItem(value: 'mwl', child: Text('Muslim World League')),
              DropdownMenuItem(value: 'isna', child: Text('ISNA (North America)')),
              DropdownMenuItem(value: 'egyptian', child: Text('Egyptian General Authority')),
              DropdownMenuItem(value: 'umm_al_qura', child: Text('Umm al-Qura')),
            ],
            onChanged: (v) => setState(() => _prayerMethod = v ?? 'karachi'),
          ),
          const SizedBox(height: 10),
          DropdownButtonFormField<String>(
            initialValue: _prayerMadhab,
            decoration: const InputDecoration(labelText: 'Asr Madhab (calculated 100% offline)'),
            items: const [
              DropdownMenuItem(value: 'hanafi', child: Text('Hanafi')),
              DropdownMenuItem(value: 'shafi', child: Text('Shafi / Majority')),
            ],
            onChanged: (v) => setState(() => _prayerMadhab = v ?? 'hanafi'),
          ),
          TextField(
            controller: _trustedNameController,
            decoration: const InputDecoration(
              labelText: 'Trusted Contact Name (optional, on device only)',
              hintText: 'e.g. Mother, Older Brother, Mentor',
            ),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _trustedPhoneController,
            keyboardType: TextInputType.phone,
            decoration: const InputDecoration(
              labelText: 'Trusted Contact Phone (optional, on device only)',
              hintText: 'For one-tap Call or SMS on the Support screen',
            ),
          ),
          const SizedBox(height: 10),
          SwitchListTile(
            value: _notifications,
            onChanged: (v) => setState(() => _notifications = v),
            title: const Text('Study & Daily Reminder Notifications'),
          ),
          if (_ageBand == 'under_13')
            const ListTile(
              contentPadding: EdgeInsets.zero,
              leading: Icon(Icons.lock, color: Color(0xFF1E6B4F)),
              title: Text('Under-13 Local-Only Mode Active'),
              subtitle: Text('No account, cloud sync, or telemetry is allowed for users under 13.'),
            )
          else ...[
            SwitchListTile(
              value: _createAccount,
              onChanged: (v) => setState(() => _createAccount = v),
              title: const Text('Create Optional Cloud Sync Account'),
              subtitle: const Text('Leave OFF to use Study Buddy 100% offline as a guest.'),
            ),
            if (_createAccount) ...[
              const SizedBox(height: 8),
              TextField(controller: _emailController, decoration: const InputDecoration(labelText: 'Email')),
              const SizedBox(height: 8),
              TextField(
                controller: _passwordController,
                obscureText: true,
                decoration: const InputDecoration(labelText: 'Password (min 8 chars)'),
              ),
            ],
          ],
          const SizedBox(height: 20),
          FilledButton(
            onPressed: _submitting ? null : _finishOnboarding,
            child: Text(_submitting ? 'Setting up...' : 'Start as Muslim Student'),
          ),
        ],
      ),
    );
  }
}
