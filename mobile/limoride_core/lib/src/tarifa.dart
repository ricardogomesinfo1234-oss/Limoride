import 'api.dart';

/// Tabela tarifa KM (Admin hatama iha web): hanesan folinTarifa / teksTarifa iha static/js/mapa.js.
class TabelaTarifa {
  final List<List<double>> lista; // [[km, folin], ...]
  final double aumenta;
  final double? kmHahu;

  TabelaTarifa.fromJson(Map<String, dynamic> j)
      : lista = ((j['lista'] as List?) ?? [])
            .map((r) => [(r[0] as num).toDouble(), (r[1] as num).toDouble()])
            .toList(),
        aumenta = ((j['aumenta'] as num?) ?? 0).toDouble(),
        kmHahu = (j['km_hahu'] as num?)?.toDouble();

  double folin(double km) {
    if (lista.isEmpty) return 0;
    if (kmHahu != null) {
      final tan = (km - kmHahu! - 0.000001).ceil();
      return lista[0][1] + aumenta * (tan < 0 ? 0 : tan);
    }
    // Liña dahuluk ne'ebé km >= distansia (km tabela bele desimál, ex. 1.50 km)
    final dist = km - 0.000001;
    for (final r in lista) {
      if (r[0] >= dist) return r[1];
    }
    final ikus = lista.last;
    final tan = (dist - ikus[0]).ceil();
    return ikus[1] + aumenta * (tan < 0 ? 0 : tan);
  }

  String teks([int maks = 3]) {
    if (lista.isEmpty) return '';
    final partes = kmHahu != null
        ? ['${km(kmHahu!)} km \$${lista[0][1].toStringAsFixed(2)}']
        : lista.take(maks).map((r) => '${km(r[0])} km \$${r[1].toStringAsFixed(2)}').toList();
    if (aumenta > 0) partes.add('+\$${aumenta.toStringAsFixed(2)}/km');
    return partes.join(' · ');
  }

  static String km(double v) => v == v.roundToDouble() ? v.toStringAsFixed(0) : v.toString();
}

class Tarifa {
  static TabelaTarifa? ojek, ojekBoot, taksi; // ojek = Motor Kiik

  static Future<void> karrega() async {
    try {
      final j = await Api.i.get('tarifa/');
      ojek = TabelaTarifa.fromJson((j['ojek'] as Map).cast());
      if (j['ojek_boot'] != null) ojekBoot = TabelaTarifa.fromJson((j['ojek_boot'] as Map).cast());
      taksi = TabelaTarifa.fromJson((j['taksi'] as Map).cast());
    } catch (_) {}
  }

  /// Tabela tuir kategoria: ojek_boot (Motor Boot) / ojek (Motor Kiik) / taksi
  static TabelaTarifa? ba(String kategoria) =>
      kategoria == 'taksi' ? taksi : (kategoria == 'ojek_boot' ? (ojekBoot ?? ojek) : ojek);
}
