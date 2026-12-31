import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Konfigurasaun aplikasaun. Troka enderesu server bainhira build:
///   flutter run --dart-define=API_URL=https://domain-seluk.com/api/v1/
class Konfig {
  // Server utama LIMORIDE: dililimodia.com (PythonAnywhere = testu uluk, la uza ona).
  static const String apiPadraun = 'https://dililimodia.com/api/v1/';
  static const String apiUrl = String.fromEnvironment('API_URL', defaultValue: apiPadraun);

  /// Server LIMORIDE hotu (domain rasik prepara ona). Server agora hateten 'api' foun -> aplikasaun muda
  /// automátiku (Api.verifikaServer). Build ho API_URL seluk (laptop): la muda.
  static const List<String> serverHotu = [apiPadraun, 'https://tulahau.pythonanywhere.com/api/v1/'];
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
  static Color get fundu => dk(const Color(0xFFF4F6FB), const Color(0xFF10121C));
  static const Color matak = Color(0xFF16A34A);
  static const Color mean = Color(0xFFDC2626);
  static const Color kinur = Color(0xFF6B7280);
  static const Color azul = Color(0xFF2563EB);

  /// Kór tuir modu: [naroman] iha modu naroman, [nakukun] iha modu nakukun (Tema.nakukun).
  static Color dk(Color naroman, Color nakukun) => Tema.nakukun.value ? nakukun : naroman;

  /// Fundu kartaun / kaixa (branku / nakukun)
  static Color get kaixa => dk(Colors.white, const Color(0xFF181B2A));
  static Color get teks => dk(Colors.black87, const Color(0xFFE5E7EB));
  static Color get teksMamar => dk(Colors.black54, const Color(0xFFA3A8C3));
  static Color get teksKinur => dk(Colors.black38, const Color(0xFF7D829E));

  /// Navy ba testu / ikon iha fundu kaixa (navy klaru iha modu nakukun atu haree)
  static Color get navyTeks => dk(navy, const Color(0xFFAAB0FF));
}

/// Modu nakukun / naroman: rai iha telemovel; troka = aplikasaun hotu pinta fali.
class Tema {
  static final ValueNotifier<bool> nakukun = ValueNotifier<bool>(false);

  static Future<void> karrega() async {
    final p = await SharedPreferences.getInstance();
    nakukun.value = p.getBool('tema_nakukun') ?? false;
  }

  static Future<void> troka() async {
    nakukun.value = !nakukun.value;
    // Widget ne'ebé uza Kor.kaixa / Kor.teks (la depende ba Theme) mos tenke build fali
    WidgetsBinding.instance.addPostFrameCallback((_) {
      void reb(Element e) {
        e.markNeedsBuild();
        e.visitChildren(reb);
      }

      WidgetsBinding.instance.rootElement?.visitChildren(reb);
    });
    final p = await SharedPreferences.getInstance();
    await p.setBool('tema_nakukun', nakukun.value);
  }
}
