import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:hive_flutter/hive_flutter.dart';

/// Offline-first storage backed by Hive.
/// - Local journal entries use an AES-256 encrypted Hive box.
/// - Helplines are NOT hardcoded in Dart; they come from DB sync / content packs with a generic emergency fallback.
/// - Content-pack updates are verified via SHA-256 checksum before applying.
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
  Uint8List? _cachedDeviceKey;

  // In-memory cache of verified offline seed/pack content
  List<Map<String, dynamic>> tags = [];
  List<Map<String, dynamic>> quranItems = [];
  List<Map<String, dynamic>> hadithItems = [];
  List<Map<String, dynamic>> duaItems = [];
  List<Map<String, dynamic>> articles = [];
  List<Map<String, dynamic>> bundledHelplines = [];
  List<Map<String, dynamic>> syncedHelplines = [];

  Future<void> init({String? testPath, bool inMemory = false}) async {
    if (_ready && _inMemory == inMemory) return;
    _inMemory = inMemory;
    _cachedDeviceKey = await _getOrCreateAesKey();
    if (!inMemory) {
      if (testPath != null) {
        Hive.init(testPath);
      } else {
        await Hive.initFlutter();
      }

      _settingsBox = await Hive.openBox<dynamic>(_settingsBoxName);
      _plannerBox = await Hive.openBox<dynamic>(_plannerBoxName);
      _wellbeingBox = await Hive.openBox<dynamic>(_wellbeingBoxName);
      _journalBox = await Hive.openBox<dynamic>(
        _journalBoxName,
        encryptionCipher: HiveAesCipher(_cachedDeviceKey!),
      );
    }
    if (quranItems.isEmpty) {
      await loadSeedAssets();
    }
    // Load any previously synced DB helplines cached locally, or fall back to bundled data file
    syncedHelplines = getList('settings', 'cached_helplines');
    if (syncedHelplines.isEmpty && bundledHelplines.isNotEmpty) {
      syncedHelplines = List<Map<String, dynamic>>.from(bundledHelplines);
    }
    _ready = true;
  }

  void enableInMemoryForTest() {
    _inMemory = true;
    _ready = true;
    _cachedDeviceKey ??= Uint8List.fromList(List<int>.generate(32, (i) => (i * 7 + 19) % 256));
  }

  Uint8List get deviceAesKey =>
      _cachedDeviceKey ?? Uint8List.fromList(List<int>.generate(32, (i) => (i * 7 + 19) % 256));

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
      return Uint8List.fromList(List<int>.generate(32, (i) => (i * 7 + 19) % 256));
    }
  }

  Future<void> loadSeedAssets() async {
    Future<List<Map<String, dynamic>>> loadList(String file) async {
      final raw = await rootBundle.loadString('assets/content/$file');
      final decoded = jsonDecode(raw) as List<dynamic>;
      return decoded.cast<Map<String, dynamic>>();
    }

    tags = await loadList('tags.json');
    quranItems = (await loadList('quran_items.json')).where((e) => e['status'] == 'published').toList();
    hadithItems = (await loadList('hadith_items.json')).where((e) => e['status'] == 'published').toList();
    duaItems = (await loadList('dua_items.json')).where((e) => e['status'] == 'published').toList();
    articles = (await loadList('articles.json')).where((e) => e['status'] == 'published').toList();
    try {
      bundledHelplines = (await loadList('helplines.json'))
          .where((e) => e['is_active'] != false)
          .toList();
      if (syncedHelplines.isEmpty) {
        syncedHelplines = List<Map<String, dynamic>>.from(bundledHelplines);
      }
    } catch (_) {}
  }

  static dynamic _sortJsonDeep(dynamic value) {
    if (value is Map) {
      final sortedKeys = value.keys.map((k) => k.toString()).toList()..sort();
      return {for (final k in sortedKeys) k: _sortJsonDeep(value[k])};
    }
    if (value is List) {
      return value.map(_sortJsonDeep).toList();
    }
    return value;
  }

  static String computePackSha256(Map<String, dynamic> payload) {
    final canonical = jsonEncode(_sortJsonDeep(payload));
    return sha256.convert(utf8.encode(canonical)).toString();
  }

  /// Verifies a remote signed content pack's SHA-256 checksum before applying updates.
  Future<bool> verifyAndApplyContentPack(Map<String, dynamic> pack) async {
    final payload = pack['payload'] as Map<String, dynamic>?;
    final expectedHash = pack['sha256_checksum'] as String?;
    if (payload == null || expectedHash == null) return false;
    final actualHash = computePackSha256(payload);
    if (actualHash != expectedHash) {
      return false; // Reject tampered or corrupted pack
    }

    if (payload['tags'] is List) {
      tags = (payload['tags'] as List).cast<Map<String, dynamic>>();
    }
    if (payload['quran_items'] is List) {
      quranItems = (payload['quran_items'] as List)
          .cast<Map<String, dynamic>>()
          .where((e) => e['status'] == 'published')
          .toList();
    }
    if (payload['hadith_items'] is List) {
      hadithItems = (payload['hadith_items'] as List)
          .cast<Map<String, dynamic>>()
          .where((e) => e['status'] == 'published')
          .toList();
    }
    if (payload['dua_items'] is List) {
      duaItems = (payload['dua_items'] as List)
          .cast<Map<String, dynamic>>()
          .where((e) => e['status'] == 'published')
          .toList();
    }
    if (payload['articles'] is List) {
      articles = (payload['articles'] as List)
          .cast<Map<String, dynamic>>()
          .where((e) => e['status'] == 'published')
          .toList();
    }
    if (payload['helplines'] is List) {
      syncedHelplines = (payload['helplines'] as List).cast<Map<String, dynamic>>();
      await saveList('settings', 'cached_helplines', syncedHelplines);
    }
    await setSetting('content_pack_version', pack['version'] ?? 1);
    return true;
  }

  Future<void> cacheHelplines(List<Map<String, dynamic>> helplines) async {
    syncedHelplines = helplines;
    await saveList('settings', 'cached_helplines', helplines);
  }

  Map<String, dynamic> _memBox(String boxType) => switch (boxType) {
        'planner' => _memPlanner,
        'wellbeing' => _memWellbeing,
        'journal' => _memJournal,
        _ => _memSettings,
      };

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
    syncedHelplines = List<Map<String, dynamic>>.from(bundledHelplines);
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
