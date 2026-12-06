import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';

class NotificationService {
  NotificationService._();
  static final NotificationService instance = NotificationService._();

  final FlutterLocalNotificationsPlugin _plugin = FlutterLocalNotificationsPlugin();
  bool _initialized = false;
  bool permissionsGranted = false;

  Future<void> init() async {
    if (_initialized) return;
    try {
      const androidInit = AndroidInitializationSettings('@mipmap/ic_launcher');
      const darwinInit = DarwinInitializationSettings(
        requestAlertPermission: false,
        requestBadgePermission: false,
        requestSoundPermission: false,
      );
      const settings = InitializationSettings(android: androidInit, iOS: darwinInit);
      await _plugin.initialize(settings);
      _initialized = true;
    } catch (e) {
      debugPrint('Notification init skipped: $e');
    }
  }

  /// Handles Android 13+ runtime notification permission, exact-alarm fallback, and iOS permission flow.
  Future<bool> requestPermissions() async {
    if (!_initialized) return false;
    try {
      if (Platform.isAndroid) {
        final androidImpl = _plugin.resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>();
        final notifOk = await androidImpl?.requestNotificationsPermission() ?? true;
        // Android 12+/14+ exact alarms may be denied by user; app safely uses inexact scheduling if false
        await androidImpl?.requestExactAlarmsPermission();
        permissionsGranted = notifOk;
        return notifOk;
      }
      if (Platform.isIOS) {
        final iosImpl = _plugin.resolvePlatformSpecificImplementation<IOSFlutterLocalNotificationsPlugin>();
        final ok = await iosImpl?.requestPermissions(alert: true, badge: true, sound: true) ?? false;
        permissionsGranted = ok;
        return ok;
      }
      permissionsGranted = true;
      return true;
    } catch (e) {
      debugPrint('Notification permission flow skipped: $e');
      return false;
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
