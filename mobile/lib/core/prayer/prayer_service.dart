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
  }) {
    final target = date ?? DateTime.now();
    final coords = Coordinates(latitude, longitude);
    final comps = DateComponents.from(target);
    final times = PrayerTimes(coords, comps, _paramsFor(method, madhab));
    return {
      'Fajr': times.fajr,
      'Dhuhr': times.dhuhr,
      'Asr': times.asr,
      'Maghrib': times.maghrib,
      'Isha': times.isha,
    };
  }

  static List<PrayerWindow> buildBlockedWindows({
    String method = 'karachi',
    String madhab = 'hanafi',
    bool ramadanMode = false,
  }) {
    final t = computeDailyTimes(method: method, madhab: madhab);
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

  static String currentHijriLabel([DateTime? date]) {
    final hijri = HijriCalendar.fromDate(date ?? DateTime.now());
    return '${hijri.hDay} ${hijri.longMonthName} ${hijri.hYear} AH';
  }

  static String? activePrayerNow({String method = 'karachi', String madhab = 'hanafi'}) {
    final now = DateTime.now();
    final t = computeDailyTimes(method: method, madhab: madhab, date: now);
    for (final entry in t.entries) {
      final end = entry.value.add(const Duration(minutes: 25));
      if (!now.isBefore(entry.value) && now.isBefore(end)) {
        return entry.key;
      }
    }
    return null;
  }
}
