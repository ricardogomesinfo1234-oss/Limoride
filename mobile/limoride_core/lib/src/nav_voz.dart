import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:latlong2/latlong.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'lian.dart';
import 'mapa.dart';

/// Voz navigasaun driver (hanesan NavVoz iha web static/js/mapa.js), lian tuir hili uza-na'in:
/// - La'o los: dala 3 de'it kada dalan los (kada segundu 30); liu lisuk = hahú fali.
/// - Lisuk: "100 metru tan, lisuk karuk" -> "30 metru tan, ..." -> "5 metru tan, lisuk karuk" (molok to'o tikungan).
/// - To'o: "Ita to'o ona fatin kliente" / "Ita to'o ona destinu".
/// Tetun: voz Portugés (telemovel la iha voz Tetun).
class NavVoz {
  static const _lianVoz = {'tet': 'pt-PT', 'id': 'id-ID', 'en': 'en-US', 'pt': 'pt-PT'};
  final FlutterTts _tts = FlutterTts();
  bool ativu = true;
  List<Passu> _passu = [];
  final _ann100 = <int>{}, _ann30 = <int>{}, _ann5 = <int>{};
  final _dMin = <int, double>{}; // distansia kiik liu ba kada lisuk (hatene liu ona)
  LatLng? _alvu;
  String _tipuAlvu = '';
  final _to_oOna = <String>{};
  int _los = 0;
  DateTime _losIkus = DateTime.fromMillisecondsSinceEpoch(0);
  String _lianAtual = '';

  /// Panah arah iha mapa: tipu (los / karuk / loos / ... / to_o) + metru ba lisuk tuir mai
  final panah = ValueNotifier<(String, double)?>(null);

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
    _ann5.clear();
    _dMin.clear();
  }

  /// Distansia (metru) bainhira koalia "5 metru tan": GPS kada segundu ida, motor la'o ~8 m/s
  static const metruAvizu5 = 22.0;

  String _fraze(String tipu) => t('voz_$tipu');

  /// GPS foun: koalia instrusaun tuir distansia
  void pozisaun(LatLng pos) {
    final alvu = _alvu;
    if (alvu == null) return;
    // To'o fatin alvu
    if (distansiaKm(pos, alvu) * 1000 <= 25) {
      panah.value = ('to_o', 0);
      if (_to_oOna.add(_tipuAlvu)) {
        koalia(_tipuAlvu == 'foti' ? t('voz_to_o_foti') : t('voz_to_o_destinu'));
      }
      return;
    }
    // Pontu ne'ebé liu ona hasai: dalan los < 15 m; lisuk: depois avizu "5 metru tan" no (< 15 m ka dook fali)
    while (_passu.isNotEmpty) {
      final p = _passu.first;
      final dp = distansiaKm(pos, p.pontu!) * 1000;
      final k = p.pontu.hashCode;
      final lisuk = p.tipu != 'los' && p.tipu != 'to_o';
      final liu = lisuk ? _ann5.contains(k) && (dp < 15 || dp > (_dMin[k] ?? dp) + 20) : dp < 15;
      if (!liu) break;
      _passu.removeAt(0);
      if (p.tipu != 'los') _los = 0;
    }
    final idx = _passu.indexWhere((p) => p.tipu != 'los' && p.tipu != 'to_o');
    final tuir = idx < 0 ? null : _passu[idx];
    final d = tuir == null ? double.infinity : distansiaKm(pos, tuir.pontu!) * 1000;
    final xave = tuir == null ? -1 : tuir.pontu.hashCode;
    if (tuir != null) _dMin[xave] = d < (_dMin[xave] ?? double.infinity) ? d : _dMin[xave]!;
    // Panah arah: lisuk tuir mai (<= 100 m) ka la'o los
    panah.value = tuir != null && d <= 100
        ? (tuir.tipu, d)
        : ('los', d.isFinite ? d : distansiaKm(pos, alvu) * 1000);
    // "5 metru tan, lisuk karuk/loos" (avizu ikus molok tikungan)
    if (tuir != null && d <= metruAvizu5 && !_ann5.contains(xave)) {
      _ann5.add(xave);
      _ann30.add(xave);
      _ann100.add(xave);
      koalia('${t('voz_metru_tan').replaceAll('{n}', '5')} ${_fraze(tuir.tipu)}');
      return;
    }
    if (tuir != null && d <= 40 && !_ann30.contains(xave)) {
      _ann30.add(xave);
      _ann100.add(xave);
      koalia('${t('voz_metru_tan').replaceAll('{n}', '${(d / 10).round() * 10}')} ${_fraze(tuir.tipu)}');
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

/// Panah arah navigasaun (leten mapa): los / ba liman karuk / ba liman los / to'o ona.
/// Lisuk <= 22 m ("5 metru tan"): kor laranja.
class PanahNav extends StatelessWidget {
  final ValueListenable<(String, double)?> panah;
  const PanahNav(this.panah, {super.key});

  static const _rotasaun = {'los': 0.0, 'karuk': -90.0, 'loos': 90.0, 'karuk_uitoan': -45.0, 'loos_uitoan': 45.0};

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<(String, double)?>(
      valueListenable: panah,
      builder: (context, v, _) {
        if (v == null) return const SizedBox.shrink();
        final (tipu, metru) = v;
        final to_o = tipu == 'to_o';
        final dekat = !to_o && tipu != 'los' && metru <= 22;
        final ikon = switch (tipu) {
          'fila' => Icons.u_turn_left,
          'rotunda' => Icons.roundabout_left,
          'to_o' => Icons.flag,
          _ => Icons.arrow_upward,
        };
        final kor = to_o ? const Color(0xFF16A34A) : (dekat ? const Color(0xFFF6A53A) : const Color(0xFF1C1C5E));
        final testuKor = dekat ? const Color(0xFF1F2937) : Colors.white;
        final distansia = metru >= 1000
            ? '${(metru / 1000).toStringAsFixed(1)} km'
            : '${(metru / 5).round() * 5 < 5 ? 5 : (metru / 5).round() * 5} m';
        return AnimatedContainer(
          duration: const Duration(milliseconds: 250),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
          decoration: BoxDecoration(
            color: kor,
            borderRadius: BorderRadius.circular(14),
            boxShadow: const [BoxShadow(color: Colors.black38, blurRadius: 10, offset: Offset(0, 3))],
          ),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            AnimatedRotation(
              turns: (_rotasaun[tipu] ?? 0) / 360,
              duration: const Duration(milliseconds: 250),
              child: Icon(ikon, color: testuKor, size: 38),
            ),
            const SizedBox(width: 10),
            Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
              if (!to_o)
                Text(distansia, style: TextStyle(color: testuKor, fontSize: 20, fontWeight: FontWeight.w900)),
              Text(to_o ? t('voz_to_o', "To'o ona") : t('voz_$tipu'),
                  style: TextStyle(color: testuKor, fontSize: 14, fontWeight: FontWeight.w600)),
            ]),
          ]),
        );
      },
    );
  }
}
