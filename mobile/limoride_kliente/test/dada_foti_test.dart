import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

void main() {
  testWidgets('Kaer pontu azul depois dada: pontu muda, mapa la muda', (t) async {
    final mapa = MapController();
    var p = const LatLng(-8.5569, 125.5736);
    var hotu = 0;
    await t.pumpWidget(MaterialApp(
      home: Scaffold(
        body: StatefulBuilder(
          builder: (context, seti) => FlutterMap(
            mapController: mapa,
            options: MapOptions(initialCenter: p, initialZoom: 16),
            children: [
              MarkerLayer(markers: [
                markaKliente(p, onDada: (d) {
                  final cam = mapa.camera;
                  final s = cam.latLngToScreenPoint(p);
                  seti(() => p = cam.pointToLatLng(s + math.Point(d.dx, d.dy)));
                }, onDadaHotu: () => hotu++),
              ]),
            ],
          ),
        ),
      ),
    ));
    await t.pump();
    final sentru = mapa.camera.center;
    final uluk = t.getCenter(find.byType(PontuMapa));
    final g = await t.startGesture(uluk);
    await t.pump(const Duration(milliseconds: 700));
    for (var i = 0; i < 6; i++) {
      await g.moveBy(const Offset(-10, -15));
      await t.pump(const Duration(milliseconds: 30));
    }
    await g.up();
    await t.pump(const Duration(milliseconds: 300));
    final d = t.getCenter(find.byType(PontuMapa)) - uluk;
    expect(mapa.camera.center, sentru);
    expect(hotu, 1);
    expect(d.dx, closeTo(-60, 2));
    expect(d.dy, closeTo(-90, 2));
  });
}
