import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:limoride_core/limoride_core.dart';
import 'package:shared_preferences/shared_preferences.dart';

// tuan = server padraun aplikasaun (agora dililimodia.com); foun = server seluk ne'ebé bele sai utama
const tuan = 'https://dililimodia.com/api/v1/';
const foun = 'https://tulahau.pythonanywhere.com/api/v1/';

/// Server falsu: mapa URL -> resposta /server/ (null = la hatán, ex. domain seidauk iha)
void servidor(Map<String, Map<String, dynamic>?> mapa, {List<String>? husu}) {
  Api.i.klien = MockClient((r) async {
    husu?.add(r.url.toString());
    final base = r.url.toString().replaceFirst(RegExp(r'server/$'), '');
    if (!mapa.containsKey(base) || mapa[base] == null) throw http.ClientException('host la iha');
    return http.Response(jsonEncode(mapa[base]), 200, headers: {'content-type': 'application/json'});
  });
}

Future<void> hahu([Map<String, Object> rai = const {}]) async {
  SharedPreferences.setMockInitialValues(rai);
  await Api.i.karrega();
}

void main() {
  test('aplikasaun foun ba dililimodia.com kedas (la liu husi PythonAnywhere)', () async {
    await hahu();
    expect(Konfig.apiPadraun, 'https://dililimodia.com/api/v1/');
    expect(Api.i.apiUrl, 'https://dililimodia.com/api/v1/');
  });

  test('server tuan la hateten buat ida: kontinua server tuan', () async {
    await hahu();
    final husu = <String>[];
    servidor({tuan: {'ok': true, 'api': ''}, foun: null}, husu: husu);
    await Api.i.verifikaServer();
    expect(Api.i.apiUrl, tuan);
    expect(husu, ['${tuan}server/']); // la koko domain foun se server tuan hatán
  });

  test('server tuan hateten api foun no server foun hatán: muda no rai', () async {
    await hahu();
    servidor({tuan: {'ok': true, 'api': foun}, foun: {'ok': true, 'api': foun}});
    await Api.i.verifikaServer();
    expect(Api.i.apiUrl, foun);
    expect((await SharedPreferences.getInstance()).getString('api_url'), foun);
    await hahu({'api_url': foun}); // loke fali aplikasaun: uza server foun kedas
    expect(Api.i.apiUrl, foun);
  });

  test('server foun seidauk moris (domain la iha): la muda', () async {
    await hahu();
    servidor({tuan: {'ok': true, 'api': foun}, foun: null});
    await Api.i.verifikaServer();
    expect(Api.i.apiUrl, tuan);
  });

  test('server tuan mate: muda de\'it se server foun hateten nia mak utama', () async {
    await hahu();
    servidor({tuan: null, foun: {'ok': true, 'api': ''}}); // server foun seidauk prontu
    await Api.i.verifikaServer();
    expect(Api.i.apiUrl, tuan);
    servidor({tuan: null, foun: {'ok': true, 'api': foun}});
    await Api.i.verifikaServer();
    expect(Api.i.apiUrl, foun);
  });

  test('URL sala ka la\'ós https: la uza', () async {
    await hahu({'api_url': 'http://ema-seluk.com/api/v1/'});
    expect(Api.i.apiUrl, tuan);
    servidor({tuan: {'ok': true, 'api': 'http://ema-seluk.com/api/v1/'}});
    await Api.i.verifikaServer();
    expect(Api.i.apiUrl, tuan);
  });
}
