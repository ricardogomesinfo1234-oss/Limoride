import 'package:flutter/material.dart';

/// Konfigurasaun aplikasaun. Troka enderesu server bainhira build:
///   flutter run --dart-define=API_URL=https://domain-seluk.com/api/v1/
class Konfig {
  static const String apiPadraun = 'https://tulahau.pythonanywhere.com/api/v1/';
  static const String apiUrl = String.fromEnvironment('API_URL', defaultValue: apiPadraun);

  /// Server LIMORIDE hotu (domain rasik prepara ona). Server agora hateten 'api' foun -> aplikasaun muda
  /// automátiku (Api.verifikaServer). Build ho API_URL seluk (laptop): la muda.
  static const List<String> serverHotu = [apiPadraun, 'https://dililomidia.com/api/v1/'];
  static const bool muda = apiUrl == apiPadraun;

  /// Rota iha dalan (OSRM públiku, la presiza API key)
  static const String osrmUrl = 'https://router.project-osrm.org/route/v1/driving/';

  /// Mapa OpenStreetMap (grátis, la presiza API key)
  static const String tileUrl = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
  // Mapa satelite (Esri World Imagery) + naran fatin
  static const String tileSatelite =
      'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
  static const String tileNaranFatin =
      'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}';
  static const String userAgent = 'tl.limoride.app';

  /// Sentru mapa (Dili) bainhira GPS seidauk iha
  static const double dililat = -8.5569;
  static const double dililng = 125.5603;

  /// Polling (segundu): pedidu / mapa / chat
  static const Duration polling = Duration(seconds: 3);
  static const Duration pollingMapa = Duration(seconds: 6);
}

/// Kór logo LIMORIDE
class Kor {
  static const Color navy = Color(0xFF1C1C5E);
  static const Color navyNakukun = Color(0xFF121240);
  static const Color navyKlaru = Color(0xFF2B2B8A);
  static const Color laranja = Color(0xFFF6A53A);
  static const Color laranjaKlaru = Color(0xFFFFD28A);
  static const Color fundu = Color(0xFFF4F6FB);
  static const Color matak = Color(0xFF16A34A);
  static const Color mean = Color(0xFFDC2626);
  static const Color kinur = Color(0xFF6B7280);
  static const Color azul = Color(0xFF2563EB);
}
