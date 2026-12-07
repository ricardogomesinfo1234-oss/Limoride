import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/services.dart';

import 'api.dart';

/// Nada notifikasaun tuir hili uza-na'in (hanesan pájina Nada web): klasiku, sinu, marimba, alarme,
/// kmaan, dijital, la_iha (vibra de'it). Aplikasaun taka: notifikasaun FCM toka nada hanesan.
class Nada {
  static String nadaPedidu = 'klasiku';
  static String nadaChat = 'sinu';
  static final AudioPlayer _loop = AudioPlayer()..audioCache = AudioCache(prefix: '');
  static bool _toka = false;

  static bool get tokaHela => _toka;

  static String _asset(String naran) => 'packages/limoride_core/assets/nada/$naran.wav';

  /// Karrega nada ne'ebé uza-na'in hili husi server
  static Future<void> karrega() async {
    try {
      final j = await Api.i.get('nada/');
      nadaPedidu = j['nada_pedidu'] as String? ?? 'klasiku';
      nadaChat = j['nada_chat'] as String? ?? 'sinu';
    } catch (_) {}
  }

  /// Toka to'o para() (driver: pedidu foun to'o Simu / Rejeita)
  static Future<void> tokaLoop() async {
    if (_toka) return;
    _toka = true;
    if (nadaPedidu != 'la_iha') {
      try {
        await _loop.setReleaseMode(ReleaseMode.loop);
        await _loop.play(AssetSource(_asset('pedidu_$nadaPedidu')), volume: 1.0);
      } catch (_) {}
    }
    _vibra();
  }

  static Future<void> _vibra() async {
    while (_toka) {
      await HapticFeedback.heavyImpact();
      await Future.delayed(const Duration(milliseconds: 900));
    }
  }

  static Future<void> para() async {
    _toka = false;
    try {
      await _loop.stop();
    } catch (_) {}
  }

  /// Toka dala ida. tipu = 'pedidu' (status / driver hetan) ka 'chat'
  static Future<void> tokaDalaIda([String tipu = 'pedidu']) async {
    final naran = tipu == 'chat' ? nadaChat : nadaPedidu;
    HapticFeedback.mediumImpact();
    if (naran == 'la_iha') return;
    await rona(naran);
  }

  /// Rona nada ida (pájina Nada: koko molok hili)
  static Future<void> rona(String naran) async {
    if (naran == 'la_iha') {
      HapticFeedback.heavyImpact();
      return;
    }
    final p = AudioPlayer()..audioCache = AudioCache(prefix: '');
    try {
      await p.play(AssetSource(_asset('nada_$naran')), volume: 0.9);
    } catch (_) {}
  }
}
