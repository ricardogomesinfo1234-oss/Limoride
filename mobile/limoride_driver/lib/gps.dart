import 'dart:async';
import 'dart:io';

import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

/// GPS driver: haruka pozisaun ba server kada segundu 5 bainhira Online.
/// Android: notifikasaun "LIMORIDE Driver online" (foreground service) atu GPS la'o nafatin maske aplikasaun
/// iha background. iOS: background location (tenke ativa 'Location updates' iha Xcode).
class Gps {
  static StreamSubscription<Position>? _sub;
  static DateTime _harukaIkus = DateTime.fromMillisecondsSinceEpoch(0);
  static final _pozisaun = StreamController<LatLng>.broadcast();
  static LatLng? ikus;

  /// Oras ikus server simu GPS (dashboard: "GPS aktif, lokasi haruka ba mapa (oras)")
  static DateTime? harukaOk;
  static String? erro;

  static Stream<LatLng> get pozisaun => _pozisaun.stream;
  static bool get ativu => _sub != null;

  static LocationSettings _konfig() {
    if (Platform.isAndroid) {
      return AndroidSettings(
        accuracy: LocationAccuracy.high,
        distanceFilter: 3,
        // Kada segundu 1: voz navigasaun "5 metru tan lisuk" iha tempu (haruka ba server sei kada segundu 5)
        intervalDuration: const Duration(seconds: 1),
        foregroundNotificationConfig: const ForegroundNotificationConfig(
          notificationTitle: 'LIMORIDE Driver online',
          notificationText: 'GPS haruka hela ba kliente. Taka: troka status ba Offline.',
          notificationIcon: AndroidResource(name: 'ic_notifikasaun', defType: 'drawable'),
          enableWakeLock: true,
          setOngoing: true,
        ),
      );
    }
    if (Platform.isIOS) {
      return AppleSettings(
        accuracy: LocationAccuracy.high,
        distanceFilter: 3,
        activityType: ActivityType.automotiveNavigation,
        pauseLocationUpdatesAutomatically: false,
        showBackgroundLocationIndicator: true,
        allowBackgroundLocationUpdates: true,
      );
    }
    return const LocationSettings(accuracy: LocationAccuracy.high, distanceFilter: 3);
  }

  /// Hahu GPS (Online). False = GPS taka / izin la fó.
  static Future<bool> hahu() async {
    if (_sub != null) return true;
    if (!await husuIzinLokasaun()) return false;
    _sub = Geolocator.getPositionStream(locationSettings: _konfig()).listen(_simu, onError: (_) {});
    final agora = await pozisaunAgora();
    if (agora != null) _haruka(agora, forsa: true);
    return true;
  }

  static final _filtru = FiltruGps();

  static void _simu(Position p) {
    if (_filtru.simu(p.accuracy)) _haruka(LatLng(p.latitude, p.longitude)); // GPS sala liu 50 m: la haruka
  }

  static Future<void> _haruka(LatLng p, {bool forsa = false}) async {
    ikus = p;
    _pozisaun.add(p);
    final agora = DateTime.now();
    if (!forsa && agora.difference(_harukaIkus).inSeconds < 5) return;
    _harukaIkus = agora;
    try {
      await Api.i.post('driver/lokasaun/', {'lat': p.latitude, 'lng': p.longitude});
      harukaOk = DateTime.now();
      erro = null;
    } catch (e) {
      erro = e.toString();
    }
  }

  /// Butaun "Haruka lokasaun agora" (hanesan web): foti GPS agora no haruka kedas
  static Future<bool> harukaAgora() async {
    final p = await pozisaunAgora();
    if (p == null) return false;
    await _haruka(p, forsa: true);
    return erro == null;
  }

  static Future<void> para() async {
    await _sub?.cancel();
    _sub = null;
  }
}
