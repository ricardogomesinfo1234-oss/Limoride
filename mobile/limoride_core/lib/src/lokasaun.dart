import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';

/// Husu izin GPS. False = GPS taka ka izin la fó.
Future<bool> husuIzinLokasaun() async {
  if (!await Geolocator.isLocationServiceEnabled()) return false;
  var izin = await Geolocator.checkPermission();
  if (izin == LocationPermission.denied) izin = await Geolocator.requestPermission();
  return izin == LocationPermission.always || izin == LocationPermission.whileInUse;
}

/// Pozisaun agora (null = la hetan)
Future<LatLng?> pozisaunAgora() async {
  if (!await husuIzinLokasaun()) return null;
  try {
    final p = await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, timeLimit: Duration(seconds: 15)),
    );
    return LatLng(p.latitude, p.longitude);
  } catch (_) {
    final ikus = await Geolocator.getLastKnownPosition();
    return ikus == null ? null : LatLng(ikus.latitude, ikus.longitude);
  }
}

/// Pozisaun live (aplikasaun kliente: pontu azul iha mapa)
Stream<LatLng> pozisaunLive() => Geolocator.getPositionStream(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, distanceFilter: 10),
    ).map((p) => LatLng(p.latitude, p.longitude));
