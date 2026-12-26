import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

/// Buka naran fatin: fatin LIMORIDE (Admin hatama) uluk, depois Google (liu husi server, key la iha aplikasaun)
/// ka OpenStreetMap Nominatim (server la iha Google / server tuan). Ex. "Aimutin", "Pasar Comoro".
class Fatin {
  final String naran, deskrisaun;
  final LatLng pozisaun;
  final bool limoride;
  const Fatin(this.naran, this.deskrisaun, this.pozisaun, {this.limoride = false});
}

const _nominatim = 'https://nominatim.openstreetmap.org';

Future<List<Fatin>> bukaFatin(String teks, {LatLng? besik}) async {
  if (teks.trim().length < 2) return [];
  final server = await _bukaServer(teks.trim());
  final google = server.google;
  if (google != null && google.isNotEmpty) return [...server.limoride, ...google];
  return [...server.limoride, ...await _bukaOsm(teks, besik)];
}

List<Fatin> _lista(dynamic lista, {bool limoride = false}) => ((lista as List?) ?? []).map((f) {
      final m = (f as Map).cast<String, dynamic>();
      return Fatin(m['naran'] as String, (m['detalle'] as String?) ?? '',
          LatLng((m['lat'] as num).toDouble(), (m['lng'] as num).toDouble()),
          limoride: limoride);
    }).toList();

/// Fatin LIMORIDE + Google husi server. google = null: server la iha Google (uza OpenStreetMap).
Future<({List<Fatin> limoride, List<Fatin>? google})> _bukaServer(String teks) async {
  try {
    final j = await Api.i.get('kliente/fatin/', query: {'q': teks, 'google': '1'});
    return (limoride: _lista(j['fatin'], limoride: true), google: j['google_ativu'] == true ? _lista(j['google']) : null);
  } catch (_) {
    return (limoride: <Fatin>[], google: null); // la iha internet: rezultadu OpenStreetMap de'it
  }
}

Future<List<Fatin>> _bukaOsm(String teks, LatLng? besik) async {
  final q = {
    'format': 'jsonv2',
    'q': teks.trim(),
    'countrycodes': 'tl',
    'limit': '8',
    'accept-language': 'pt,id,en',
    if (besik != null) 'viewbox': '${besik.longitude - 0.3},${besik.latitude + 0.3},${besik.longitude + 0.3},${besik.latitude - 0.3}',
  };
  try {
    final r = await http
        .get(Uri.parse('$_nominatim/search').replace(queryParameters: q), headers: {'User-Agent': Konfig.userAgent})
        .timeout(const Duration(seconds: 10));
    return (jsonDecode(r.body) as List).map((f) {
      final m = (f as Map).cast<String, dynamic>();
      final naran = (m['name'] as String?)?.isNotEmpty == true
          ? m['name'] as String
          : (m['display_name'] as String).split(',').first;
      return Fatin(naran, m['display_name'] as String,
          LatLng(double.parse(m['lat'] as String), double.parse(m['lon'] as String)));
    }).toList();
  } catch (_) {
    return [];
  }
}

/// Naran fatin husi koordenada (klik iha mapa): Google liu husi server, ka OpenStreetMap
Future<String> naranFatin(LatLng p) async {
  try {
    final j = await Api.i.get('fatin/naran/', query: {'lat': '${p.latitude}', 'lng': '${p.longitude}'});
    final naran = '${j['naran'] ?? ''}';
    if (j['google_ativu'] == true && naran.isNotEmpty) return naran;
  } catch (_) {} // server tuan (la iha endpoint) / la iha internet
  return _naranOsm(p);
}

Future<String> _naranOsm(LatLng p) async {
  try {
    final r = await http
        .get(
          Uri.parse('$_nominatim/reverse').replace(queryParameters: {
            'format': 'jsonv2',
            'lat': '${p.latitude}',
            'lon': '${p.longitude}',
            'zoom': '17',
            'accept-language': 'pt,id,en',
          }),
          headers: {'User-Agent': Konfig.userAgent},
        )
        .timeout(const Duration(seconds: 6));
    final m = jsonDecode(r.body) as Map<String, dynamic>;
    final naran = (m['name'] as String?) ?? '';
    if (naran.isNotEmpty) return naran;
    final enderesu = (m['address'] as Map?)?.cast<String, dynamic>() ?? {};
    return (enderesu['road'] ?? enderesu['suburb'] ?? enderesu['village'] ?? enderesu['city'] ?? '').toString();
  } catch (_) {
    return '';
  }
}
