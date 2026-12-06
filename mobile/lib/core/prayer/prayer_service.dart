import 'package:adhan/adhan.dart';
import 'package:hijri/hijri_calendar.dart';

class PrayerWindow {
  PrayerWindow({
    required this.label,
    required this.startTime,
    required this.endTime,
    this.dayOfWeek,
  });

  final String label;
  final String startTime; // HH:MM
  final String endTime; // HH:MM
  final int? dayOfWeek; // 0=Mon .. 6=Sun

  Map<String, dynamic> toJson() => {
        'label': label,
        'start_time': startTime,
        'end_time': endTime,
        if (dayOfWeek != null) 'day_of_week': dayOfWeek,
      };
}

/// Computes prayer times 100% offline using Batoul Apps' `adhan` library.
/// Coordinates are NEVER transmitted to the backend server.
class OfflinePrayerService {
  static CalculationParameters _paramsFor(String method, String madhab) {
    final params = switch (method) {
      'karachi' => CalculationMethod.karachi.getParameters(),
      'isna' => CalculationMethod.north_america.getParameters(),
      'egyptian' => CalculationMethod.egyptian.getParameters(),
      'umm_al_qura' => CalculationMethod.umm_al_qura.getParameters(),
      _ => CalculationMethod.muslim_world_league.getParameters(),
    };
    params.madhab = madhab == 'shafi' ? Madhab.shafi : Madhab.hanafi;
    return params;
  }

  static String _fmt(DateTime dt) =>
      '${dt.hour.toString().padLeft(2, '0')}:${dt.minute.toString().padLeft(2, '0')}';

  static String _fmtAdd(DateTime dt, int mins) => _fmt(dt.add(Duration(minutes: mins)));

  static Map<String, DateTime> computeDailyTimes({
    double latitude = 23.8103, // Default Dhaka coordinates locally; never uploaded
    double longitude = 90.4125,
    String method = 'karachi',
    String madhab = 'hanafi',
    DateTime? date,
    Map<String, int> offsets = const {},
  }) {
    final target = date ?? DateTime.now();
    final coords = Coordinates(latitude, longitude);
    final comps = DateComponents.from(target);
    final times = PrayerTimes(coords, comps, _paramsFor(method, madhab));
    DateTime shift(String key, DateTime dt) => dt.add(Duration(minutes: offsets[key] ?? 0));
    return {
      'Fajr': shift('Fajr', times.fajr),
      'Dhuhr': shift('Dhuhr', times.dhuhr),
      'Asr': shift('Asr', times.asr),
      'Maghrib': shift('Maghrib', times.maghrib),
      'Isha': shift('Isha', times.isha),
    };
  }

  static List<PrayerWindow> buildBlockedWindows({
    String method = 'karachi',
    String madhab = 'hanafi',
    bool ramadanMode = false,
    Map<String, int> offsets = const {},
    DateTime? date,
  }) {
    final t = computeDailyTimes(
      method: method,
      madhab: madhab,
      date: date,
      offsets: offsets,
    );
    final windows = <PrayerWindow>[
      PrayerWindow(label: 'Fajr', startTime: _fmt(t['Fajr']!), endTime: _fmtAdd(t['Fajr']!, 35)),
      PrayerWindow(label: 'Dhuhr', startTime: _fmt(t['Dhuhr']!), endTime: _fmtAdd(t['Dhuhr']!, 30)),
      PrayerWindow(
        label: 'Jumuah',
        startTime: _fmt(t['Dhuhr']!),
        endTime: _fmtAdd(t['Dhuhr']!, 80),
        dayOfWeek: 4, // Friday
      ),
      PrayerWindow(label: 'Asr', startTime: _fmt(t['Asr']!), endTime: _fmtAdd(t['Asr']!, 30)),
      PrayerWindow(label: 'Maghrib', startTime: _fmt(t['Maghrib']!), endTime: _fmtAdd(t['Maghrib']!, 30)),
      PrayerWindow(label: 'Isha', startTime: _fmt(t['Isha']!), endTime: _fmtAdd(t['Isha']!, 35)),
    ];

    if (ramadanMode) {
      final fajr = t['Fajr']!;
      final suhoorStart = fajr.subtract(const Duration(minutes: 45));
      final isha = t['Isha']!;
      windows.addAll([
        PrayerWindow(label: 'Suhoor', startTime: _fmt(suhoorStart), endTime: _fmt(fajr)),
        PrayerWindow(label: 'Iftar', startTime: _fmt(t['Maghrib']!), endTime: _fmtAdd(t['Maghrib']!, 45)),
        PrayerWindow(label: 'Taraweeh', startTime: _fmtAdd(isha, 20), endTime: _fmtAdd(isha, 100)),
      ]);
    }
    return windows;
  }

  static bool isRamadanHijri([DateTime? date]) {
    final hijri = HijriCalendar.fromDate(date ?? DateTime.now());
    return hijri.hMonth == 9;
  }

  static bool isEidDay([DateTime? date]) {
    final hijri = HijriCalendar.fromDate(date ?? DateTime.now());
    return (hijri.hMonth == 10 && hijri.hDay <= 2) ||
        (hijri.hMonth == 12 && hijri.hDay >= 10 && hijri.hDay <= 12);
  }

  static String currentHijriLabel([DateTime? date]) {
    final hijri = HijriCalendar.fromDate(date ?? DateTime.now());
    return '${hijri.hDay} ${hijri.longMonthName} ${hijri.hYear} AH';
  }

  static String? activePrayerNow({
    String method = 'karachi',
    String madhab = 'hanafi',
    Map<String, int> offsets = const {},
  }) {
    final now = DateTime.now();
    final t = computeDailyTimes(
      method: method,
      madhab: madhab,
      date: now,
      offsets: offsets,
    );
    for (final entry in t.entries) {
      final end = entry.value.add(const Duration(minutes: 25));
      if (!now.isBefore(entry.value) && now.isBefore(end)) {
        return entry.key;
      }
    }
    return null;
  }
}
