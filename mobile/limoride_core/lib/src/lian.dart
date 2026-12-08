import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter/widgets.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api.dart';

/// Lian aplikasaun (hanesan web): Tetun, Indonesia, English, Português.
/// Disionáriu mai husi server (Main/disionariu.py) -> testu hanesan web; rai iha telemovel (la presiza internet).
class Lian {
  static final notifier = ValueNotifier<String>('tet');
  static Map<String, String> _teks = {};
  static List<Map<String, String>> lista = const [
    {'kodigu': 'tet', 'naran': 'Tetun'},
    {'kodigu': 'id', 'naran': 'Indonesia'},
    {'kodigu': 'en', 'naran': 'English'},
    {'kodigu': 'pt', 'naran': 'Português'},
  ];

  static String get kodigu => notifier.value;

  /// Karrega disionáriu rai ona (lalais), depois atualiza husi server iha background
  /// Disionáriu iha aplikasaun (kopia husi Main/disionariu.py): testu loos maske la iha internet
  static Map<String, dynamic>? _pakote;

  static Future<Map<String, String>> _husiPakote(String kod) async {
    try {
      _pakote ??= jsonDecode(await rootBundle.loadString('packages/limoride_core/assets/lian/disionariu.json'))
          as Map<String, dynamic>;
      return ((_pakote![kod] ?? _pakote!['tet']) as Map).cast<String, String>();
    } catch (_) {
      return {};
    }
  }

  static Future<void> karrega() async {
    final p = await SharedPreferences.getInstance();
    final kod = p.getString('lian') ?? 'tet';
    Api.i.lian = kod;
    _teks = await _husiPakote(kod);
    final rai = p.getString('lian_teks_$kod');
    if (rai != null) {
      try {
        _teks = {..._teks, ...(jsonDecode(rai) as Map).cast<String, String>()};
      } catch (_) {}
    }
    notifier.value = kod;
    _atualiza(kod); // la hein
  }

  static Future<bool> _atualiza(String kod) async {
    try {
      final j = await Api.i.get('lian/', query: {'kodigu': kod});
      final teks = (j['teks'] as Map).map((k, v) => MapEntry(k.toString(), v.toString()));
      final p = await SharedPreferences.getInstance();
      await p.setString('lian_teks_$kod', jsonEncode(teks));
      if (notifier.value == kod) {
        _teks = {..._teks, ...teks};
        // Rebuild aplikasaun ho testu foun
        notifier.value = '';
        notifier.value = kod;
        _hakerekFali();
      }
      return true;
    } catch (_) {
      return false;
    }
  }

  /// Troka lian (menu globo): aplikasaun hotu muda kedas
  static Future<void> troka(String kod) async {
    final p = await SharedPreferences.getInstance();
    await p.setString('lian', kod);
    Api.i.lian = kod;
    _teks = await _husiPakote(kod);
    final rai = p.getString('lian_teks_$kod');
    if (rai != null) {
      try {
        _teks = {..._teks, ...(jsonDecode(rai) as Map).cast<String, String>()};
      } catch (_) {}
    }
    notifier.value = kod;
    _hakerekFali(); // pájina hotu ne'ebé loke hela (mós pájina okos) muda kedas, la presiza sai/tama fali
    _atualiza(kod); // server: testu foun liu
  }

  /// Hakerek fali widget hotu iha aplikasaun (pájina hotu iha stack, dialog, menu) ho testu lian foun.
  /// La hamoos pájina ka dadus: estadu (State) hela nafatin, testu de'it mak troka.
  static void _hakerekFali() {
    void marka(Element el) {
      el.markNeedsBuild();
      el.visitChildren(marka);
    }

    WidgetsBinding.instance.addPostFrameCallback((_) {
      WidgetsBinding.instance.rootElement?.visitChildren(marka);
    });
    WidgetsBinding.instance.scheduleFrame();
  }

  static String teks(String xave, [String? padraun]) => _teks[xave] ?? padraun ?? xave;
}

/// Testu tradus (hanesan {% t 'xave' %} iha web). padraun = Tetun bainhira disionáriu seidauk iha.
String t(String xave, [String? padraun]) => Lian.teks(xave, padraun);
