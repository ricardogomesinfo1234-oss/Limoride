import 'dart:async';

import 'package:flutter/widgets.dart';

import 'api.dart';

/// Tabela tarifa KM (Admin hatama iha web): hanesan folinTarifa / teksTarifa iha static/js/mapa.js.
class TabelaTarifa {
  final List<List<double>> lista; // [[km, folin], ...]
  final double aumenta;
  final double? kmHahu;
  /// Aumenta kada pasu (km) depois liña ikus: null = kada 1 km; 0.5 = kada 500 m
  final double? pasu;

  TabelaTarifa.fromJson(Map<String, dynamic> j)
      : lista = ((j['lista'] as List?) ?? [])
            .map((r) => [(r[0] as num).toDouble(), (r[1] as num).toDouble()])
            .toList(),
        aumenta = ((j['aumenta'] as num?) ?? 0).toDouble(),
        kmHahu = (j['km_hahu'] as num?)?.toDouble(),
        pasu = (j['pasu'] as num?)?.toDouble();

  /// Folin tan ba distánsia liu: sa'e kada pasu tomak (hanesan _aumenta_pasu Python / aumentaPasu JS)
  double _aumentaPasu(double liuKm, double aum) {
    final p = pasu ?? 1;
    final n = ((liuKm - 0.000001) / p - 1e-9).ceil();
    return aum * p * (n < 0 ? 0 : n);
  }

  /// Tarifa ho Aumenta = $0 no liña ida (ex. '6 km $6'): folin kada km = folin / km
  /// (hanesan folin_kada_km_tabela Python / folinKadaKm JS). null = tarifa normál.
  double? get folinKadaKm {
    if (lista.isEmpty || aumenta > 0) return null;
    final km = kmHahu ?? (lista.length == 1 ? lista[0][0] : 0);
    return km > 0 ? lista[0][1] / km : null;
  }

  double folin(double km) {
    if (lista.isEmpty) return 0;
    final kadaKm = folinKadaKm;
    if (kadaKm != null) {
      final kmTomak = (km - 0.000001).ceil();
      return (kadaKm * (kmTomak < 1 ? 1 : kmTomak) * 100).round() / 100; // 5 km x $1 = $5
    }
    if (kmHahu != null) {
      return ((lista[0][1] + _aumentaPasu(km - kmHahu!, aumenta)) * 100).round() / 100;
    }
    // Liña dahuluk ne'ebé km >= distansia (km tabela bele desimál, ex. 1.50 km)
    final dist = km - 0.000001;
    for (final r in lista) {
      if (r[0] >= dist) return r[1];
    }
    final ikus = lista.last;
    // Aumenta $0: km liu liña ikus sura ho folin kada km liña ikus
    final double aum = aumenta > 0 ? aumenta : (ikus[0] > 0 ? ikus[1] / ikus[0] : 0);
    return ((ikus[1] + _aumentaPasu(km - ikus[0], aum)) * 100).round() / 100;
  }

  String teks([int maks = 3]) {
    if (lista.isEmpty) return '';
    final kadaKm = folinKadaKm;
    if (kadaKm != null) return '\$${kadaKm.toStringAsFixed(2)}/km';
    final partes = kmHahu != null
        ? ['${teksKm(kmHahu!)} \$${lista[0][1].toStringAsFixed(2)}']
        : lista.take(maks).map((r) => '${teksKm(r[0])} \$${r[1].toStringAsFixed(2)}').toList();
    if (aumenta > 0) {
      partes.add(pasu != null
          ? '+\$${(aumenta * pasu!).toStringAsFixed(2)}/${teksKm(pasu!)}'
          : '+\$${aumenta.toStringAsFixed(2)}/km');
    }
    return partes.join(' · ');
  }

  static String km(double v) => v == v.roundToDouble() ? v.toStringAsFixed(0) : v.toString();

  /// Distánsia badak: 0.5 -> '500 m', 1.5 -> '1.5 km' (hanesan teksKm iha mapa.js)
  static String teksKm(double v) => v < 1 ? '${(v * 1000).round()} m' : '${km(v)} km';
}

/// Distánsia viajen / rota: la to'o 1000 m = metru (100 m, 350 m); 1000 m ba leten = km (1 km, 1.25 km).
/// Hanesan teksKm() iha static/js/mapa.js no filtru |distansia iha Django.
String teksDistansia(num? km) {
  if (km == null) return '-';
  final v = km.toDouble();
  final m = (v * 1000).round();
  if (m < 1000) return '$m m';
  var s = v.toStringAsFixed(2);
  if (s.contains('.')) s = s.replaceFirst(RegExp(r'\.?0+$'), '');
  return '$s km';
}

class Tarifa {
  static TabelaTarifa? ojek, ojekBoot, taksi; // ojek = Motor Kiik
  /// Aumenta bainhira tabela foun to'o (ekran bele rona no hatudu folin foun kedas)
  static final versaun = ValueNotifier<int>(0);
  static Timer? _timer;
  static AppLifecycleListener? _rona;

  static Future<void> karrega() async {
    try {
      final j = await Api.i.get('tarifa/');
      ojek = TabelaTarifa.fromJson((j['ojek'] as Map).cast());
      if (j['ojek_boot'] != null) ojekBoot = TabelaTarifa.fromJson((j['ojek_boot'] as Map).cast());
      taksi = TabelaTarifa.fromJson((j['taksi'] as Map).cast());
      versaun.value++;
    } catch (_) {}
  }

  /// Admin troka tarifa iha sistema: aplikasaun foti tabela foun automátiku (kada minutu 2 no bainhira
  /// aplikasaun fila husi background), la presiza taka / loke fali aplikasaun.
  static void hahuAuto() {
    _timer ??= Timer.periodic(const Duration(minutes: 2), (_) {
      if (Api.i.tamaOna) karrega();
    });
    _rona ??= AppLifecycleListener(onResume: () {
      if (Api.i.tamaOna) karrega();
    });
  }

  /// Tabela tuir kategoria: ojek_boot (Motor Boot) / ojek (Motor Kiik) / taksi
  static TabelaTarifa? ba(String kategoria) =>
      kategoria == 'taksi' ? taksi : (kategoria == 'ojek_boot' ? (ojekBoot ?? ojek) : ojek);
}
