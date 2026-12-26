import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

/// Mapa Driver (menu okos, hanesan pájina web): driver haree driver hotu ne'ebé online agora
/// tuir sira-nia fatin. Filtru: Hotu / Motor Boot / Motor Kiik / Kareta. Atualiza kada segundu 10.
class MapaHotuEkran extends StatefulWidget {
  const MapaHotuEkran({super.key});

  @override
  State<MapaHotuEkran> createState() => _MapaHotuEkranState();
}

class _MapaHotuEkranState extends State<MapaHotuEkran> {
  final _mapa = MapController();
  List<Map<String, dynamic>> _driver = [];
  String _kategoria = 'hotu';
  bool _hein = true, _fitOna = false;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _karrega();
    _timer = Timer.periodic(const Duration(seconds: 10), (_) => _karrega());
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _karrega() async {
    try {
      final j = await Api.i.get('driver/mapa-hotu/');
      if (!mounted) return;
      setState(() => _driver = (j['driver'] as List).map((d) => (d as Map).cast<String, dynamic>()).toList());
      // Dala dahuluk: hatudu driver hotu iha mapa
      if (!_fitOna && _driver.isNotEmpty) {
        _fitOna = true;
        WidgetsBinding.instance.addPostFrameCallback((_) => fitPontu(_mapa, _driver.map(_pos).toList()));
      }
    } catch (e) {
      if (mounted && _hein) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted && _hein) setState(() => _hein = false);
    }
  }

  LatLng _pos(Map<String, dynamic> d) => LatLng((d['lat'] as num).toDouble(), (d['lng'] as num).toDouble());

  List<Map<String, dynamic>> get _hatudu =>
      _driver.where((d) => _kategoria == 'hotu' || d['kategoria'] == _kategoria || d['eu'] == true).toList();

  String _naranKategoria(String? k) => k == 'ojek_boot'
      ? t('motor_boot')
      : k == 'taksi'
          ? t('jenis_taksi', 'Kareta')
          : t('motor_kiik');

  void _detalle(Map<String, dynamic> d) {
    final eu = d['eu'] == true;
    showModalBottomSheet(
      context: context,
      builder: (_) => Padding(
        padding: const EdgeInsets.all(18),
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('${d['naran'] ?? ''}${eu ? ' (${t('ita_rasik', 'Ita')})' : ''}',
              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          Row(children: [
            Icon(ikonKategoria(d['kategoria']), size: 20, color: Kor.navy),
            const SizedBox(width: 6),
            Flexible(child: Text('${_naranKategoria(d['kategoria'])} · ${d['plat'] ?? ''}')),
          ]),
          const SizedBox(height: 6),
          Text(d['estadu'] == 'order' ? t('estadu_order') : t('bele_bokin'),
              style: TextStyle(color: d['estadu'] == 'order' ? Kor.laranja : Kor.matak, fontWeight: FontWeight.w600)),
        ]),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final lista = _hatudu;
    final marka = lista.map((d) {
      final eu = d['eu'] == true;
      return markaOjek(_pos(d),
          jenis: d['jenis'] ?? 'ojek',
          kor: eu ? const Color(0xFFF59E0B) : (d['estadu'] == 'order' ? Kor.laranja : korHex(d['warna'] ?? '')),
          naran: eu ? t('ita_rasik', 'Ita') : (d['naran'] ?? ''),
          kedip: !eu,
          onTap: () => _detalle(d));
    }).toList();
    return Scaffold(
      appBar: AppBar(title: Text(t('mapa_driver_hotu', 'Mapa Driver'))),
      body: Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(8, 8, 8, 4),
          child: SegmentedButton<String>(
            showSelectedIcon: false,
            style: const ButtonStyle(
              visualDensity: VisualDensity.compact,
              padding: WidgetStatePropertyAll(EdgeInsets.symmetric(horizontal: 4)),
              iconSize: WidgetStatePropertyAll(16),
            ),
            segments: [
              ButtonSegment(value: 'hotu', label: Text(t('kategoria_hotu', 'Hotu'), style: const TextStyle(fontSize: 12.5))),
              ButtonSegment(
                  value: 'ojek_boot',
                  icon: Icon(ikonKategoria('ojek_boot')),
                  label: Text(t('motor_boot'), style: const TextStyle(fontSize: 12.5))),
              ButtonSegment(
                  value: 'ojek',
                  icon: Icon(ikonKategoria('ojek')),
                  label: Text(t('motor_kiik'), style: const TextStyle(fontSize: 12.5))),
              ButtonSegment(
                  value: 'taksi',
                  icon: Icon(ikonKategoria('taksi')),
                  label: Text(t('jenis_taksi', 'Kareta'), style: const TextStyle(fontSize: 12.5))),
            ],
            selected: {_kategoria},
            onSelectionChanged: (s) => setState(() => _kategoria = s.first),
          ),
        ),
        Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Text('${t('driver_online_agora', 'Driver online agora')}: ${lista.length}',
              style: const TextStyle(fontWeight: FontWeight.w600)),
        ),
        Expanded(
          child: Stack(children: [
            FlutterMap(
              mapController: _mapa,
              options: const MapOptions(initialCenter: LatLng(-8.5569, 125.5603), initialZoom: 13),
              children: [const TileMapa(), const TileNaranSatelite(), MarkerLayer(markers: marka)],
            ),
            // Troka Mapa / Satelite
            const Positioned(right: 10, top: 10, child: ButaunSatelite()),
            if (_hein) const Center(child: CircularProgressIndicator()),
          ]),
        ),
      ]),
    );
  }
}
