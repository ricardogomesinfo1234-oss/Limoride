import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:limoride_core/limoride_core.dart';
import 'package:package_info_plus/package_info_plus.dart';

void main() {
  testWidgets('Avizu update mosu bainhira aplikasaun loke; Depois = taka', (t) async {
    PackageInfo.setMockInitialValues(
        appName: 'x', packageName: 'x', version: '1.0.38', buildNumber: '39', buildSignature: '');
    final nav = GlobalKey<NavigatorState>();
    Uri? husu;
    await http.runWithClient(() async {
      await t.pumpWidget(MaterialApp(navigatorKey: nav, home: const Scaffold(body: Text('Mapa'))));
      VerifikaUpdate.hahu(nav, 'kliente');
      await t.pumpAndSettle();
      expect(husu!.queryParameters, {'app': 'kliente', 'versaun': '1.0.38'});
      expect(find.text('Versaun foun iha ona'), findsOneWidget);
      expect(find.text('1.0.38  →  1.0.40'), findsOneWidget);
      await t.tap(find.text('Depois'));
      await t.pumpAndSettle();
      expect(find.byType(UpdateDialog), findsNothing);
    }, () => MockClient((r) async {
          husu = r.url;
          return http.Response(
              jsonEncode({'foun': true, 'versaun': '1.0.40', 'mensajem': 'Chat', 'obrigatoriu': false, 'link': 'https://x.com'}),
              200,
              headers: {'content-type': 'application/json; charset=utf-8'});
        }));
  });

  testWidgets('Tenke update: la bele taka', (t) async {
    await t.pumpWidget(MaterialApp(
        home: Builder(
            builder: (c) => TextButton(
                onPressed: () => showDialog(
                    context: c,
                    barrierDismissible: false,
                    builder: (_) => const UpdateDialog(
                        dadus: {'versaun': '2.0', 'obrigatoriu': true, 'link': 'https://x.com'}, versaunAgora: '1.0')),
                child: const Text('loke')))));
    await t.tap(find.text('loke'));
    await t.pumpAndSettle();
    expect(find.text('Depois'), findsNothing);
    await t.binding.handlePopRoute(); // butaun back telemovel
    await t.pumpAndSettle();
    expect(find.byType(UpdateDialog), findsOneWidget);
  });
}
