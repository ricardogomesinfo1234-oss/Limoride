import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

/// Buka naran fatin: fatin LIMORIDE (Admin hatama) uluk, depois OpenStreetMap Nominatim. Ex. "Aimutin", "Pasar Comoro".
class Fatin {
  final String naran, deskrisaun;
  final LatLng pozisaun;
  final bool limoride;
  const Fatin(this.naran, this.deskrisaun, this.pozisaun, {this.limoride = false});
}

const _nominatim = 'https://nominatim.openstreetmap.org';

Future<List<Fatin>> bukaFatin(String teks, {LatLng? besik}) async {
  if (teks.trim().length < 2) return [];
  final r = await Future.wait([_bukaLimoride(teks.trim()), _bukaOsm(teks, besik)]);
  return [...r[0], ...r[1]];
}

Future<List<Fatin>> _bukaLimoride(String teks) async {
  try {
    final j = await Api.i.get('kliente/fatin/', query: {'q': teks});
    return (j['fatin'] as List).map((f) {
      final m = (f as Map).cast<String, dynamic>();
      return Fatin(m['naran'] as String, (m['detalle'] as String?) ?? '',
          LatLng((m['lat'] as num).toDouble(), (m['lng'] as num).toDouble()),
          limoride: true);
    }).toList();
  } catch (_) {
    return []; // server tuan / la iha internet: rezultadu OpenStreetMap de'it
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

/// Naran fatin husi koordenada (klik iha mapa)
Future<String> naranFatin(LatLng p) async {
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
