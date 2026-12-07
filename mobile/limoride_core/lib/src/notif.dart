import 'dart:async';
import 'dart:io';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';

import 'api.dart';

/// Notifikasaun background: sistema (Android/iOS) mak hatudu notifikasaun FCM (toka nada kanal 'pedidu').
@pragma('vm:entry-point')
Future<void> _notifBackground(RemoteMessage mensajem) async {}

/// Notifikasaun Firebase (FCM): mosu iha ekran maske aplikasaun taka.
/// Klik notifikasaun -> stream [klik] ho dadus (tipu, pedidu_id) atu loke pájina loos.
class Notif {
  static bool ativu = false;
  static String? tokenAtual;
  static Map<String, dynamic>? inisial; // notifikasaun ne'ebé loke aplikasaun (taka molok)

  static final _klik = StreamController<Map<String, dynamic>>.broadcast();
  static final _foreground = StreamController<RemoteMessage>.broadcast();

  static Stream<Map<String, dynamic>> get klik => _klik.stream;
  static Stream<RemoteMessage> get foreground => _foreground.stream;

  /// Hahu Firebase. opsaun = DefaultFirebaseOptions.currentPlatform (husi `flutterfire configure`).
  /// Seidauk konfigura Firebase: aplikasaun la'o nafatin (polling), notifikasaun la iha.
  static Future<bool> hahu(FirebaseOptions? opsaun) async {
    try {
      await Firebase.initializeApp(options: opsaun);
    } catch (e) {
      debugPrint('Firebase la ativu: $e');
      return false;
    }
    ativu = true;
    FirebaseMessaging.onBackgroundMessage(_notifBackground);
    final fm = FirebaseMessaging.instance;
    try {
      await fm.requestPermission(alert: true, badge: true, sound: true);
      // iOS: notifikasaun mós mosu bainhira aplikasaun loke
      await fm.setForegroundNotificationPresentationOptions(alert: true, badge: true, sound: true);
      inisial = (await fm.getInitialMessage())?.data;
    } catch (e) {
      debugPrint('FCM izin: $e');
    }
    FirebaseMessaging.onMessageOpenedApp.listen((m) => _klik.add(m.data));
    FirebaseMessaging.onMessage.listen(_foreground.add);
    fm.onTokenRefresh.listen(_rejistu);
    return true;
  }

  /// Haruka token FCM telemovel ne'e ba server (depois login)
  static Future<void> rejistuToken() async {
    if (!ativu || !Api.i.tamaOna) return;
    try {
      final token = await FirebaseMessaging.instance.getToken();
      if (token != null) await _rejistu(token);
    } catch (e) {
      debugPrint('FCM token: $e');
    }
  }

  static Future<void> _rejistu(String token) async {
    tokenAtual = token;
    if (!Api.i.tamaOna) return;
    try {
      await Api.i.post('device/', {'token': token, 'platforma': Platform.isIOS ? 'ios' : 'android'});
    } catch (_) {}
  }

  /// Logout: server la haruka tan notifikasaun ba telemovel ne'e
  static Future<void> logout() async {
    try {
      await Api.i.post('auth/logout/', {'device': tokenAtual ?? ''});
    } catch (_) {}
    await Api.i.raiToken(null);
  }
}
