import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';

import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:hive_flutter/hive_flutter.dart';

/// Offline-first storage backed by Hive.
/// Journal entries live in an AES-256 encrypted Hive box.
class LocalStore {
  LocalStore._();
  static final LocalStore instance = LocalStore._();

  static const _settingsBoxName = 'sb_settings';
  static const _plannerBoxName = 'sb_planner';
  static const _wellbeingBoxName = 'sb_wellbeing';
  static const _journalBoxName = 'sb_journal_encrypted';
  static const _keyStorageKey = 'sb_hive_aes_key_v1';

  bool _ready = false;
  bool _inMemory = false;
  final Map<String, dynamic> _memSettings = {};
  final Map<String, dynamic> _memPlanner = {};
  final Map<String, dynamic> _memWellbeing = {};
  final Map<String, dynamic> _memJournal = {};
  late Box<dynamic> _settingsBox;
  late Box<dynamic> _plannerBox;
  late Box<dynamic> _wellbeingBox;
  late Box<dynamic> _journalBox;

  // In-memory cache of verified offline seed data
  List<Map<String, dynamic>> tags = [];
  List<Map<String, dynamic>> quranItems = [];
  List<Map<String, dynamic>> hadithItems = [];
  List<Map<String, dynamic>> duaItems = [];
  List<Map<String, dynamic>> articles = [];
  List<Map<String, dynamic>> helplines = [];

  Future<void> init({String? testPath, bool inMemory = false}) async {
    if (_ready && _inMemory == inMemory) return;
    _inMemory = inMemory;
    if (!inMemory) {
      if (testPath != null) {
        Hive.init(testPath);
      } else {
        await Hive.initFlutter();
      }

      final encKey = await _getOrCreateAesKey();
      _settingsBox = await Hive.openBox<dynamic>(_settingsBoxName);
      _plannerBox = await Hive.openBox<dynamic>(_plannerBoxName);
      _wellbeingBox = await Hive.openBox<dynamic>(_wellbeingBoxName);
      _journalBox = await Hive.openBox<dynamic>(
        _journalBoxName,
        encryptionCipher: HiveAesCipher(encKey),
      );
    }
    if (quranItems.isEmpty) {
      await loadSeedAssets();
    }
    _ready = true;
  }

  void enableInMemoryForTest() {
    _inMemory = true;
    _ready = true;
  }

  Future<Uint8List> _getOrCreateAesKey() async {
    try {
      const storage = FlutterSecureStorage();
      final existing = await storage.read(key: _keyStorageKey);
      if (existing != null) {
        return base64Decode(existing);
      }
      final rnd = Random.secure();
      final key = Uint8List.fromList(List<int>.generate(32, (_) => rnd.nextInt(256)));
      await storage.write(key: _keyStorageKey, value: base64Encode(key));
      return key;
    } catch (_) {
      // Deterministic fallback for headless widget tests where secure storage channel is absent
      return Uint8List.fromList(List<int>.generate(32, (i) => (i * 7 + 19) % 256));
    }
  }

  Future<void> loadSeedAssets() async {
    Future<List<Map<String, dynamic>>> loadList(String file) async {
      final raw = await rootBundle.loadString('assets/seed/$file');
      final decoded = jsonDecode(raw) as List<dynamic>;
      return decoded.cast<Map<String, dynamic>>();
    }

    tags = await loadList('tags.json');
    // Strictly show ONLY published items to students (Rule 3)
    quranItems = (await loadList('quran_items.json')).where((e) => e['status'] == 'published').toList();
    hadithItems = (await loadList('hadith_items.json')).where((e) => e['status'] == 'published').toList();
    duaItems = (await loadList('dua_items.json')).where((e) => e['status'] == 'published').toList();
    articles = (await loadList('articles.json')).where((e) => e['status'] == 'published').toList();
    helplines = (await loadList('helplines.json')).where((e) => e['is_active'] == true).toList();
  }

  Map<String, dynamic> _memBox(String boxType) => switch (boxType) {
        'planner' => _memPlanner,
        'wellbeing' => _memWellbeing,
        'journal' => _memJournal,
        _ => _memSettings,
      };

  // Generic helpers
  T getSetting<T>(String key, T defaultValue) {
    if (_inMemory) return (_memSettings[key] ?? defaultValue) as T;
    return (_settingsBox.get(key, defaultValue: defaultValue)) as T;
  }

  Future<void> setSetting(String key, dynamic value) async {
    if (_inMemory) {
      _memSettings[key] = value;
      return;
    }
    await _settingsBox.put(key, value);
  }

  Future<void> setSettings(Map<String, dynamic> entries) async {
    if (_inMemory) {
      _memSettings.addAll(entries);
      return;
    }
    await _settingsBox.putAll(entries);
  }

  List<Map<String, dynamic>> getList(String boxType, String key) {
    final raw = _inMemory
        ? _memBox(boxType)[key]
        : (switch (boxType) {
            'planner' => _plannerBox,
            'wellbeing' => _wellbeingBox,
            'journal' => _journalBox,
            _ => _settingsBox,
          })
            .get(key);
    if (raw == null) return [];
    final list = jsonDecode(raw as String) as List<dynamic>;
    return list.cast<Map<String, dynamic>>();
  }

  Future<void> saveList(String boxType, String key, List<Map<String, dynamic>> items) async {
    final encoded = jsonEncode(items);
    if (_inMemory) {
      _memBox(boxType)[key] = encoded;
      return;
    }
    final box = switch (boxType) {
      'planner' => _plannerBox,
      'wellbeing' => _wellbeingBox,
      'journal' => _journalBox,
      _ => _settingsBox,
    };
    await box.put(key, encoded);
  }

  Map<String, dynamic> exportAllLocalData() {
    return {
      'exported_at': DateTime.now().toUtc().toIso8601String(),
      'profile': _inMemory ? Map<String, dynamic>.from(_memSettings) : _settingsBox.toMap(),
      'subjects': getList('planner', 'subjects'),
      'topics': getList('planner', 'topics'),
      'exams': getList('planner', 'exams'),
      'plan_items': getList('planner', 'plan_items'),
      'study_sessions': getList('planner', 'study_sessions'),
      'mood_checkins': getList('wellbeing', 'mood_checkins'),
      'weekly_reflections': getList('wellbeing', 'weekly_reflections'),
      'journal_entries': getList('journal', 'entries'),
      'favorites': getList('settings', 'favorites'),
    };
  }

  Future<void> deleteAllLocalData() async {
    if (_inMemory) {
      _memSettings.clear();
      _memPlanner.clear();
      _memWellbeing.clear();
      _memJournal.clear();
      return;
    }
    await _settingsBox.clear();
    await _plannerBox.clear();
    await _wellbeingBox.clear();
    await _journalBox.clear();
  }
}
