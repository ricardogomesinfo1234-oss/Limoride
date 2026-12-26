import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';
import 'package:limoride_kliente/fatin.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({'token': 'x'});
    await Api.i.karrega();
  });

  test('server ho Google: fatin LIMORIDE uluk, depois Google (la husu OpenStreetMap)', () async {
    final husu = <String>[];
    Api.i.klien = MockClient((r) async {
      husu.add(r.url.path);
      expect(r.url.queryParameters['google'], '1');
      return http.Response(
          jsonEncode({
            'fatin': [{'naran': 'Merkadu Taibesi', 'detalle': 'Portaun boot', 'lat': -8.57, 'lng': 125.6}],
            'google_ativu': true,
            'google': [{'naran': 'Timor Plaza', 'detalle': 'Comoro, Dili', 'lat': -8.553, 'lng': 125.54}],
          }),
          200);
    });
    final r = await bukaFatin('pla');
    expect(r.map((f) => [f.naran, f.limoride]), [['Merkadu Taibesi', true], ['Timor Plaza', false]]);
    expect(husu, ['/api/v1/kliente/fatin/']);
  });

  test('naran fatin husi Google liu husi server', () async {
    Api.i.klien = MockClient((r) async {
      expect(r.url.path, '/api/v1/fatin/naran/');
      return http.Response(jsonEncode({'google_ativu': true, 'naran': 'Rua de Comoro, Dili'}), 200);
    });
    expect(await naranFatin(const LatLng(-8.55, 125.56)), 'Rua de Comoro, Dili');
  });
}
