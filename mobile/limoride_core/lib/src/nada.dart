import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/services.dart';

/// Nada pedidu (toka hanesan telefone) bainhira aplikasaun loke. Aplikasaun taka: notifikasaun FCM mak toka.
class Nada {
  static const _asset = 'packages/limoride_core/assets/pedidu.wav';
  static final AudioPlayer _loop = AudioPlayer()..audioCache = AudioCache(prefix: '');
  static bool _toka = false;

  static bool get tokaHela => _toka;

  /// Toka to'o para() (driver: pedidu foun to'o Simu / Rejeita)
  static Future<void> tokaLoop() async {
    if (_toka) return;
    _toka = true;
    try {
      await _loop.setReleaseMode(ReleaseMode.loop);
      await _loop.play(AssetSource(_asset), volume: 1.0);
    } catch (_) {}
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

  /// Toka dala ida (kliente: driver hetan / simu)
  static Future<void> tokaDalaIda() async {
    final p = AudioPlayer()..audioCache = AudioCache(prefix: '');
    try {
      await p.play(AssetSource(_asset), volume: 0.8);
    } catch (_) {}
    HapticFeedback.mediumImpact();
  }
}
