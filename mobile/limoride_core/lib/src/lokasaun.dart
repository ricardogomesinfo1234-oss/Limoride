import 'package:flutter/foundation.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';

/// Husu izin GPS. False = GPS taka ka izin la fó.
Future<bool> husuIzinLokasaun() async {
  if (!await Geolocator.isLocationServiceEnabled()) return false;
  var izin = await Geolocator.checkPermission();
  if (izin == LocationPermission.denied) izin = await Geolocator.requestPermission();
  return izin == LocationPermission.always || izin == LocationPermission.whileInUse;
}

/// GPS sala liu metru ne'e = sinál ladi'ak
const double gpsMetruMaks = 50;

/// Metru sala GPS ikus ne'ebé uza (0 = seidauk iha): kliente haree avizu se liu [gpsMetruMaks]
final gpsMetru = ValueNotifier<double>(0);

/// Filtru GPS (hanesan FiltruGps iha mapa.js): pozisaun sala liu 50 m la uza se foin hetan pozisaun di'ak.
/// Sinál ladi'ak nafatin: simu fali depois segundu 30.
class FiltruGps {
  DateTime _oras = DateTime.fromMillisecondsSinceEpoch(0);
  double _metru = double.infinity;

  bool simu(double metru, {DateTime? agora}) {
    final a = agora ?? DateTime.now();
    if (metru > gpsMetruMaks && metru > _metru && a.difference(_oras).inSeconds < 30) return false;
    _oras = a;
    _metru = metru;
    gpsMetru.value = metru;
    return true;
  }
}

/// Pozisaun agora (null = la hetan)
Future<LatLng?> pozisaunAgora() async {
  if (!await husuIzinLokasaun()) return null;
  try {
    final p = await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, timeLimit: Duration(seconds: 15)),
    );
    gpsMetru.value = p.accuracy;
    return LatLng(p.latitude, p.longitude);
  } catch (_) {
    final ikus = await Geolocator.getLastKnownPosition();
    return ikus == null ? null : LatLng(ikus.latitude, ikus.longitude);
  }
}

/// Pozisaun live (aplikasaun kliente: pontu azul iha mapa)
Stream<LatLng> pozisaunLive() {
  final filtru = FiltruGps();
  return Geolocator.getPositionStream(
    locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, distanceFilter: 10),
  ).where((p) => filtru.simu(p.accuracy)).map((p) => LatLng(p.latitude, p.longitude));
}
