import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import 'konfig.dart';
import 'lian.dart';

/// Erro husi server (testu iha 'mensajem' bele hatudu direta ba uza-na'in).
class ApiErro implements Exception {
  final String mensajem;
  final String kodigu;
  final int status;
  final Map<String, dynamic>? kampu;

  ApiErro(this.mensajem, {this.kodigu = '', this.status = 0, this.kampu});

  @override
  String toString() => mensajem;
}

/// Kualidade sinyal (husi pedidu API ikus): matak = di'ak, kinur = neineik, mean = la iha internet
enum Sinyal { diak, neineik, laIha }

/// Ligasaun ho API Django (DRF). Token rai iha telemovel (SharedPreferences).
class Api {
  Api._();
  static final Api i = Api._();

  final http.Client _klien = http.Client();
  String? token;
  String lian = 'tet';

  /// Sinyal agora (indikador iha leten ekran). Muda automátiku kada pedidu API.
  final sinyal = ValueNotifier<Sinyal>(Sinyal.diak);

  /// Koko fali automátiku bainhira la iha sinyal (rede / tempu), to'o [total] (padraun 30 segundu).
  /// Erro seluk (ex: dadus sala, driver la disponivel) la koko fali: hatudu kedas.
  Future<T> kokoFali<T>(Future<T> Function() f, {Duration total = const Duration(seconds: 30)}) async {
    final remata = DateTime.now().add(total);
    while (true) {
      try {
        return await f();
      } on ApiErro catch (e) {
        final rede = e.kodigu == 'rede' || e.kodigu == 'tempu';
        if (!rede || DateTime.now().isAfter(remata)) rethrow;
        await Future.delayed(const Duration(seconds: 3));
      }
    }
  }

  /// Valia bainhira server hatán 401 (token la validu): aplikasaun ba ekran login
  void Function()? onLaAutoriza;

  bool get tamaOna => token != null && token!.isNotEmpty;

  Future<void> karrega() async {
    final p = await SharedPreferences.getInstance();
    token = p.getString('token');
    lian = p.getString('lian') ?? 'tet';
  }

  Future<void> raiToken(String? valor) async {
    token = valor;
    final p = await SharedPreferences.getInstance();
    if (valor == null) {
      await p.remove('token');
    } else {
      await p.setString('token', valor);
    }
  }

  Map<String, String> get headers => {
        'Accept': 'application/json',
        'X-Lian': lian,
        if (tamaOna) 'Authorization': 'Token $token',
      };

  Uri _uri(String dalan, [Map<String, String>? query]) {
    final uri = Uri.parse(Konfig.apiUrl + dalan);
    return query == null ? uri : uri.replace(queryParameters: query);
  }

  Future<Map<String, dynamic>> get(String dalan, {Map<String, String>? query}) =>
      _halo(() => _klien.get(_uri(dalan, query), headers: headers));

  Future<Map<String, dynamic>> post(String dalan, [Map<String, dynamic>? dadus]) =>
      _halo(() => _klien.post(_uri(dalan),
          headers: {...headers, 'Content-Type': 'application/json'}, body: jsonEncode(dadus ?? {})));

  Future<Map<String, dynamic>> delete(String dalan, [Map<String, dynamic>? dadus]) =>
      _halo(() => _klien.delete(_uri(dalan),
          headers: {...headers, 'Content-Type': 'application/json'}, body: jsonEncode(dadus ?? {})));

  /// Haruka file (foto chat): multipart
  Future<Map<String, dynamic>> postArkivu(
      String dalan, Map<String, String> kampu, String naranKampu, String dalanArkivu) {
    return _halo(() async {
      final req = http.MultipartRequest('POST', _uri(dalan))
        ..headers.addAll(headers)
        ..fields.addAll(kampu)
        ..files.add(await http.MultipartFile.fromPath(naranKampu, dalanArkivu));
      return http.Response.fromStream(await req.send());
    }, tempu: const Duration(seconds: 60));
  }

  Future<Map<String, dynamic>> _halo(Future<http.Response> Function() pedidu,
      {Duration tempu = const Duration(seconds: 20)}) async {
    http.Response r;
    final hahu = DateTime.now();
    try {
      r = await pedidu().timeout(tempu);
    } on SocketException {
      sinyal.value = Sinyal.laIha;
      throw ApiErro(t('app_erro_rede', 'La iha internet. Haree koneksaun no koko fali.'), kodigu: 'rede');
    } on TimeoutException {
      sinyal.value = Sinyal.laIha;
      throw ApiErro(t('app_erro_tempu', 'Server la hatán. Koko fali.'), kodigu: 'tempu');
    } on http.ClientException {
      sinyal.value = Sinyal.laIha;
      throw ApiErro(t('app_erro_rede', 'La iha internet. Haree koneksaun no koko fali.'), kodigu: 'rede');
    }
    // Server hatán: liu segundu 4 = sinyal neineik
    sinyal.value = DateTime.now().difference(hahu).inSeconds >= 4 ? Sinyal.neineik : Sinyal.diak;
    dynamic j;
    try {
      j = jsonDecode(utf8.decode(r.bodyBytes));
    } catch (_) {
      j = null;
    }
    if (r.statusCode >= 200 && r.statusCode < 300) {
      return j is Map ? j.cast<String, dynamic>() : <String, dynamic>{};
    }
    if (r.statusCode == 401) {
      onLaAutoriza?.call();
    }
    final mapa = j is Map ? j : null;
    throw ApiErro(
      (mapa?['erro'] ?? '${t('app_erro_server', 'Erro server. Koko fali.')} (${r.statusCode})').toString(),
      kodigu: (mapa?['kodigu'] ?? '').toString(),
      status: r.statusCode,
      kampu: (mapa?['kampu'] as Map?)?.cast<String, dynamic>(),
    );
  }
}
