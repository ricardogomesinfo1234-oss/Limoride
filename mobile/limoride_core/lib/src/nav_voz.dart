import 'package:flutter_tts/flutter_tts.dart';
import 'package:latlong2/latlong.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'lian.dart';
import 'mapa.dart';

/// Voz navigasaun driver (hanesan NavVoz iha web static/js/mapa.js), lian tuir hili uza-na'in:
/// - La'o los: dala 3 de'it kada dalan los (kada segundu 30); liu lisuk = hahú fali.
/// - Lisuk: "100 metru tan, lisuk karuk" no "5 metru tan, lisuk karuk".
/// - To'o: "Ita to'o ona fatin kliente" / "Ita to'o ona destinu".
/// Tetun: voz Portugés (telemovel la iha voz Tetun).
class NavVoz {
  static const _lianVoz = {'tet': 'pt-PT', 'id': 'id-ID', 'en': 'en-US', 'pt': 'pt-PT'};
  final FlutterTts _tts = FlutterTts();
  bool ativu = true;
  List<Passu> _passu = [];
  final _ann100 = <int>{}, _ann30 = <int>{};
  LatLng? _alvu;
  String _tipuAlvu = '';
  final _to_oOna = <String>{};
  int _los = 0;
  DateTime _losIkus = DateTime.fromMillisecondsSinceEpoch(0);
  String _lianAtual = '';

  Future<void> hahu() async {
    final p = await SharedPreferences.getInstance();
    ativu = p.getBool('voz_navigasaun') ?? true;
    await _tts.setSpeechRate(0.5);
    await _tts.awaitSpeakCompletion(false);
  }

  Future<void> troka(bool foun) async {
    ativu = foun;
    final p = await SharedPreferences.getInstance();
    await p.setBool('voz_navigasaun', foun);
    if (!foun) await _tts.stop();
  }

  Future<void> koalia(String testu) async {
    if (!ativu || testu.isEmpty) return;
    final lian = _lianVoz[Lian.kodigu] ?? 'pt-PT';
    if (lian != _lianAtual) {
      _lianAtual = lian;
      try {
        await _tts.setLanguage(lian);
      } catch (_) {}
    }
    await _tts.stop();
    await _tts.speak(testu);
  }

  Future<void> para() => _tts.stop();

  /// Rota foun ba alvu (fatin foti ka destinu)
  void rota(Rota r, LatLng alvu, String tipuAlvu) {
    if (_tipuAlvu != tipuAlvu) {
      _los = 0;
      _losIkus = DateTime.fromMillisecondsSinceEpoch(0);
    }
    _alvu = alvu;
    _tipuAlvu = tipuAlvu;
    _passu = r.passu.where((p) => p.pontu != null && p.tipu != 'hahu').toList();
    _ann100.clear();
    _ann30.clear();
  }

  String _fraze(String tipu) => t('voz_$tipu');

  /// GPS foun: koalia instrusaun tuir distansia
  void pozisaun(LatLng pos) {
    final alvu = _alvu;
    if (alvu == null) return;
    // To'o fatin alvu
    if (distansiaKm(pos, alvu) * 1000 <= 25) {
      if (_to_oOna.add(_tipuAlvu)) {
        koalia(_tipuAlvu == 'foti' ? t('voz_to_o_foti') : t('voz_to_o_destinu'));
      }
      return;
    }
    // Pontu lisuk ne'ebé liu ona (< 15 m) hasai; liu lisuk = dalan los foun
    while (_passu.isNotEmpty && distansiaKm(pos, _passu.first.pontu!) * 1000 < 15) {
      final liu = _passu.removeAt(0);
      if (liu.tipu != 'los') _los = 0;
    }
    final idx = _passu.indexWhere((p) => p.tipu != 'los' && p.tipu != 'to_o');
    final tuir = idx < 0 ? null : _passu[idx];
    final d = tuir == null ? double.infinity : distansiaKm(pos, tuir.pontu!) * 1000;
    final xave = tuir == null ? -1 : tuir.pontu.hashCode;
    if (tuir != null && d <= 30 && !_ann30.contains(xave)) {
      _ann30.add(xave);
      _ann100.add(xave);
      final n = (d / 5).round() * 5 < 5 ? 5 : (d / 5).round() * 5;
      koalia('${t('voz_metru_tan').replaceAll('{n}', '$n')} ${_fraze(tuir.tipu)}');
      return;
    }
    if (tuir != null && d <= 100 && !_ann100.contains(xave)) {
      _ann100.add(xave);
      koalia('${t('voz_metru_tan').replaceAll('{n}', '${(d / 10).round() * 10}')} ${_fraze(tuir.tipu)}');
      return;
    }
    // La'o los: lisuk sei dook -> dala 3 de'it (kada segundu 30)
    if (d > 150 && _los < 3 && DateTime.now().difference(_losIkus).inSeconds > 30) {
      _los++;
      _losIkus = DateTime.now();
      koalia(t('voz_los'));
    }
  }
}
