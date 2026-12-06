import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';

class NotificationService {
  NotificationService._();
  static final NotificationService instance = NotificationService._();

  final FlutterLocalNotificationsPlugin _plugin = FlutterLocalNotificationsPlugin();
  bool _initialized = false;

  Future<void> init() async {
    if (_initialized) return;
    try {
      const androidInit = AndroidInitializationSettings('@mipmap/ic_launcher');
      const darwinInit = DarwinInitializationSettings();
      const settings = InitializationSettings(android: androidInit, iOS: darwinInit);
      await _plugin.initialize(settings);
      _initialized = true;
    } catch (e) {
      // Safe fallback in headless tests / unsupported desktop shells
      debugPrint('Notification init skipped: $e');
    }
  }

  Future<void> showImmediateReminder({required int id, required String title, required String body}) async {
    if (!_initialized) return;
    try {
      const androidDetails = AndroidNotificationDetails(
        'study_buddy_reminders',
        'Study & Prayer Reminders',
        channelDescription: 'Gentle reminders for study sessions, daily ayah/hadith/dua, and prayer pauses.',
        importance: Importance.defaultImportance,
        priority: Priority.defaultPriority,
      );
      const details = NotificationDetails(android: androidDetails, iOS: DarwinNotificationDetails());
      await _plugin.show(id, title, body, details);
    } catch (e) {
      debugPrint('Notification skipped: $e');
    }
  }
}
