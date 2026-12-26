import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:limoride_core/limoride_core.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:shared_preferences/shared_preferences.dart';

Future<void> mapa(WidgetTester tester) => tester.pumpWidget(const MaterialApp(
      home: Scaffold(body: FlutterMap(options: MapOptions(), children: [TileMapa(), TileNaranSatelite()])),
    ));

List<String> urlTile(WidgetTester tester) =>
    tester.widgetList<TileLayer>(find.byType(TileLayer)).map((t) => t.urlTemplate ?? '').toList();

void main() {
  final expiry = DateTime.now().add(const Duration(days: 10)).millisecondsSinceEpoch ~/ 1000;
  final google = {
    'google': true, 'expiry': expiry, 'android_cert': 'ABC',
    'mapa': 'https://tile.googleapis.com/v1/2dtiles/{z}/{x}/{y}?session=M&key=K',
    'satelite': 'https://tile.googleapis.com/v1/2dtiles/{z}/{x}/{y}?session=S&key=K',
  };

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    PackageInfo.setMockInitialValues(appName: 'LIMORIDE', packageName: 'tl.limoride.limoride_kliente', version: '1.0.41',
        buildNumber: '42', buildSignature: '');
    await Api.i.karrega();
    TipuMapa.satelite.value = false;
    PetaGoogle.konfig.value = null;
  });

  testWidgets('server la iha Google: OpenStreetMap / Esri hanesan uluk', (tester) async {
    Api.i.klien = MockClient((_) async => http.Response(jsonEncode({'google': false}), 200));
    await tester.runAsync(PetaGoogle.karrega);
    await mapa(tester);
    expect(urlTile(tester), [Konfig.tileUrl]);
    TipuMapa.satelite.value = true;
    await tester.pump();
    expect(urlTile(tester), [Konfig.tileSatelite, Konfig.tileNaranFatin]);
  });

  testWidgets('server iha Google: Google iha leten mapa grátis, satelite Google la presiza naran Esri', (tester) async {
    Api.i.klien = MockClient((r) async {
      expect(r.url.path, '/api/v1/peta/');
      return http.Response(jsonEncode(google), 200);
    });
    await tester.runAsync(PetaGoogle.karrega);
    expect(PetaGoogle.headers, {'X-Android-Package': 'tl.limoride.limoride_kliente', 'X-Android-Cert': 'ABC'});
    await mapa(tester);
    expect(urlTile(tester), [Konfig.tileUrl, google['mapa']]);
    expect(find.text('Google'), findsOneWidget);
    TipuMapa.satelite.value = true;
    await tester.pump();
    expect(urlTile(tester), [Konfig.tileSatelite, google['satelite']]);
    // Loke fali la iha internet: uza konfigurasaun rai ona
    PetaGoogle.konfig.value = null;
    Api.i.klien = MockClient((_) async => throw http.ClientException('la iha internet'));
    await tester.runAsync(PetaGoogle.karrega);
    expect(PetaGoogle.konfig.value?['satelite'], google['satelite']);
  });

  test('sesaun hotu ona: la uza', () async {
    Api.i.klien = MockClient((_) async => http.Response(jsonEncode({...google, 'expiry': 1000}), 200));
    await PetaGoogle.karrega();
    expect(PetaGoogle.konfig.value, isNull);
  });
}
