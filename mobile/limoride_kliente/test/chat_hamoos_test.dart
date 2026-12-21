import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:limoride_core/limoride_core.dart';

/// Server falsu: chat ho mensajem rua (ida ha'u-nian, ida driver nian)
final _haruka = <String>[];
Map<String, dynamic>? _ikus;

Future<http.Response> _server(http.Request r) async {
  final p = r.url.path;
  Object j = {};
  if (p.endsWith('/hamoos/')) {
    _haruka.add('$p ${r.body}');
    j = {'ok': true};
  } else if (p.endsWith('/chat/foun/')) {
    j = {'n': _ikus == null ? 0 : 1, 'hatudu': true, 'ikus': _ikus};
  } else if (p.endsWith('/chat/')) {
    j = {
      'mensajem': r.url.queryParameters['depois'] == '0'
          ? [
              {'id': 1, 'ita': true, 'tipu': 'teks', 'teks': 'Alamat sala', 'ora': '08:00'},
              {'id': 2, 'ita': false, 'tipu': 'teks', 'teks': 'Hau mai ona', 'ora': '08:01'},
            ]
          : [],
      'bele_haruka': true, 'lee_to_o': 0, 'hamoos': [], 'subar': [],
    };
  }
  return http.Response(jsonEncode(j), 200, headers: {'content-type': 'application/json; charset=utf-8'});
}

void main() {
  testWidgets('Avizu mensajem foun -> loke chat -> hamoos ba hotu no ba hau', (t) async {
    // Plugin (som, mikrofone) la iha iha tes
    for (final k in ['xyz.luan/audioplayers', 'xyz.luan/audioplayers.global', 'com.llfbandit.record/messages']) {
      t.binding.defaultBinaryMessenger.setMockMethodCallHandler(MethodChannel(k), (_) async => null);
    }
    await http.runWithClient(() async {
      await t.pumpWidget(MaterialApp(home: Scaffold(appBar: AppBar(actions: const [ChatIkonButaun()]))));
      await t.pump(const Duration(seconds: 1));
      _ikus = {'id': 2, 'pedidu': 7, 'naran': 'Budi', 'teks': 'Hau mai ona'};
      await t.pump(const Duration(seconds: 6));
      await t.pump();
      expect(find.text('Budi'), findsOneWidget); // avizu iha leten
      await t.tap(find.text('Budi'));
      await t.pump();
      await t.pump(const Duration(seconds: 1));
      expect(find.byType(ChatEkran), findsOneWidget);
      expect(ChatEkran.lokeHela, 7);

      // Mensajem driver nian: ba ha'u de'it
      await t.longPress(find.text('Hau mai ona'));
      await t.pump(const Duration(seconds: 1));
      expect(find.byIcon(Icons.delete_forever), findsNothing);
      await t.tapAt(const Offset(5, 5));
      await t.pump(const Duration(seconds: 1));

      // Mensajem rasik: ba hotu
      await t.longPress(find.text('Alamat sala'));
      await t.pump(const Duration(seconds: 1));
      await t.tap(find.byIcon(Icons.delete_forever));
      await t.pump(const Duration(seconds: 1));
      await t.pump();
      expect(find.text('Alamat sala'), findsNothing);
      expect(find.byIcon(Icons.block), findsOneWidget);
      expect(_haruka.single, contains('chat/mensajem/1/hamoos/'));
      expect(_haruka.single, contains('hotu'));
      await t.pumpWidget(const SizedBox());
      await t.pump(const Duration(seconds: 10));
      expect(ChatEkran.lokeHela, null);
    }, () => MockClient(_server));
  });
}
