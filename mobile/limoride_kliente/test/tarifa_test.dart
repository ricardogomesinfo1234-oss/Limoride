import 'package:flutter_test/flutter_test.dart';
import 'package:limoride_core/limoride_core.dart';

/// TabelaTarifa.folin tenke hanesan folin_tuir_tabela (Ojek/distansia.py) no folinTarifa (static/js/mapa.js).
void main() {
  TabelaTarifa tb(Map<String, dynamic> j) => TabelaTarifa.fromJson(j);
  List<String> folin(TabelaTarifa t) => [1, 2.3, 5, 5.56, 10].map((km) => t.folin(km.toDouble()).toStringAsFixed(2)).toList();

  test("Aumenta \$0 '6 km \$6' -> \$1/km", () {
    final t = tb({'lista': [[6, 6.0]], 'aumenta': 0.0, 'km_hahu': 6.0});
    expect(folin(t), ['1.00', '3.00', '5.00', '6.00', '10.00']);
    expect(t.teks(), '\$1.00/km');
  });

  test("Aumenta \$0 '300 km \$500' -> \$1.67/km", () {
    expect(folin(tb({'lista': [[300, 500.0]], 'aumenta': 0.0, 'km_hahu': 300.0})),
        ['1.67', '5.00', '8.33', '10.00', '16.67']);
  });

  test('Tarifa normál 1 km \$3 + \$3/km la troka', () {
    expect(folin(tb({'lista': [[1, 3.0]], 'aumenta': 3.0, 'km_hahu': 1.0})), ['3.00', '9.00', '15.00', '18.00', '30.00']);
  });

  test('Manuál KM barak ho aumenta \$0: liu liña ikus sura ho folin kada km liña ikus', () {
    expect(folin(tb({'lista': [[1, 2.0], [2, 3.0], [3, 4.0]], 'aumenta': 0.0})), ['2.00', '4.00', '6.67', '8.00', '13.33']);
  });

  test('Manuál metru: 500 m, 1 km, 1.5 km, 2 km + \$0.50/km', () {
    final t = tb({'lista': [[0.5, 0.5], [1, 1.0], [1.5, 1.25], [2, 1.5]], 'aumenta': 0.5});
    expect([0.3, 0.5, 0.8, 1.2, 2, 2.4, 4].map((km) => t.folin(km.toDouble()).toStringAsFixed(2)).toList(),
        ['0.50', '0.50', '1.00', '1.25', '1.50', '2.00', '2.50']);
    expect(t.teks(4), '500 m \$0.50 · 1 km \$1.00 · 1.5 km \$1.25 · 2 km \$1.50 · +\$0.50/km');
  });

  test('teksDistansia: la to\'o 1000 m = metru, 1000 m ba leten = km', () {
    expect([0.1, 0.35, 0.999, 1.0, 1.25, 2.5, 10].map(teksDistansia).toList(),
        ['100 m', '350 m', '999 m', '1 km', '1.25 km', '2.5 km', '10 km']);
  });

  test('Tabela metru: +\$0.25 kada 500 m depois 2 km (pasu 0.5)', () {
    final t = tb({
      'lista': [[0.5, 0.5], [0.75, 0.75], [1.0, 1.0], [1.5, 1.25], [2.0, 1.5]],
      'aumenta': 0.5, 'pasu': 0.5,
    });
    expect([0.3, 0.6, 1.2, 2, 2.3, 2.5, 3, 3.2, 10].map((k) => t.folin(k.toDouble()).toStringAsFixed(2)).toList(),
        ['0.50', '0.75', '1.25', '1.50', '1.75', '1.75', '2.00', '2.25', '5.50']);
    expect(t.teks(), '500 m \$0.50 · 750 m \$0.75 · 1 km \$1.00 · +\$0.25/500 m');
    final oto = tb({'lista': [[1.0, 1.0]], 'aumenta': 0.5, 'km_hahu': 1.0, 'pasu': 0.5});
    expect([1.5, 1.6].map((k) => oto.folin(k).toStringAsFixed(2)).toList(), ['1.25', '1.50']);
  });
}
