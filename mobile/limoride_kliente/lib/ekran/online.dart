import 'dart:async';

import 'package:flutter/material.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

import 'mapa.dart';

/// Driver Online (hanesan pájina Driver Online web): driver online agora (Motor Boot, Motor Kiik, Kareta)
/// ho distánsia, kareta / kadeira no tarifa. Bokin / Hili kareta ne'e -> fila ba mapa ho driver ne'e hili.
class DriverOnlineEkran extends StatefulWidget {
  final LatLng? hau;
  final void Function(DriverMapa d, int? kareta) onHili;
  const DriverOnlineEkran({super.key, required this.hau, required this.onHili});

  @override
  State<DriverOnlineEkran> createState() => _DriverOnlineEkranState();
}

class _DriverOnlineEkranState extends State<DriverOnlineEkran> {
  List<DriverHotu>? _lista;
  String _kategoria = 'hotu';
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    Tarifa.versaun.addListener(_tarifaFoun);
    _karrega();
    _timer = Timer.periodic(const Duration(seconds: 30), (_) => _karrega());   // online / offline troka
  }

  void _tarifaFoun() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    Tarifa.versaun.removeListener(_tarifaFoun);
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _karrega() async {
    final hau = widget.hau ?? const LatLng(Konfig.dililat, Konfig.dililng);
    try {
      final j = await Api.i.get('kliente/driver/hotu/', query: {'lat': '${hau.latitude}', 'lng': '${hau.longitude}'});
      final lista = (j['driver'] as List)
          .map((d) => DriverHotu.fromJson((d as Map).cast()))
          .where((h) => h.online)
          .toList();
      if (mounted) setState(() => _lista = lista);
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    }
  }

  int _total(String k) => (_lista ?? []).where((h) => k == 'hotu' || h.d.kategoria == k).length;

  @override
  Widget build(BuildContext context) {
    final lista = (_lista ?? []).where((h) => _kategoria == 'hotu' || h.d.kategoria == _kategoria).toList();
    return Scaffold(
      appBar: AppBar(title: Text(t('menu_driver_online'))),
      body: Column(children: [
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.fromLTRB(12, 10, 12, 4),
          child: Row(children: [
            for (final k in const ['hotu', 'ojek_boot', 'ojek', 'taksi'])
              Padding(
                padding: const EdgeInsets.only(right: 6),
                child: ChoiceChip(
                  showCheckmark: false,
                  label: Column(mainAxisSize: MainAxisSize.min, children: [
                    GambarKategoria(k, size: 36),
                    const SizedBox(height: 2),
                    Text('${t('kategoria_$k')} ${_total(k)}'),
                  ]),
                  selected: _kategoria == k,
                  onSelected: (_) => setState(() => _kategoria = k),
                ),
              ),
          ]),
        ),
        Expanded(
          child: _lista == null
              ? const Center(child: CircularProgressIndicator())
              : RefreshIndicator(
                  onRefresh: _karrega,
                  child: lista.isEmpty
                      ? ListView(children: [
                          Padding(
                            padding: const EdgeInsets.all(32),
                            child: Text(t('driver_online_mamuk'),
                                textAlign: TextAlign.center, style: TextStyle(color: Kor.teksMamar)),
                          ),
                        ])
                      : ListView(
                          padding: EdgeInsets.fromLTRB(12, 6, 12, 16 + MediaQuery.of(context).padding.bottom),
                          children: [for (final h in lista) _kartaun(h)],
                        ),
                ),
        ),
      ]),
    );
  }

  Widget _kartaun(DriverHotu h) {
    final d = h.d;
    final km = d.km == null ? '-' : (d.km! < 1 ? '${(d.km! * 1000).round()} m' : '${d.km!.toStringAsFixed(1)} km');
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: Padding(
        padding: const EdgeInsets.all(10),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            FotoRede(d.foto, size: 48, ikon: d.taksi ? Icons.local_taxi : Icons.two_wheeler),
            const SizedBox(width: 10),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(d.naran, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
                const SizedBox(height: 2),
                _estadu(h),
                const SizedBox(height: 2),
                Text(
                  '${t('kategoria_${d.kategoria}')}${d.taksi ? '' : ' · ${d.veikulu} · ${d.plat}'} · $km',
                  style: TextStyle(color: Kor.teksMamar, fontSize: 12.5),
                ),
                if (!d.taksi) _tarifa(Tarifa.ba(d.kategoria)),
              ]),
            ),
            if (h.bele && !d.taksi)
              FilledButton.icon(
                icon: const Icon(Icons.send, size: 16),
                label: Text(t('bokin')),
                onPressed: () => widget.onHili(d, null),
              ),
          ]),
          for (final k in d.kareta) ...[
            const Divider(height: 16),
            Row(children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(8),
                child: SizedBox(
                  width: 64,
                  height: 46,
                  child: k.foto.isEmpty
                      ? ColoredBox(color: Kor.dk(const Color(0xFFEEF0FB), const Color(0xFF23263F)), child: Icon(Icons.directions_car, color: Kor.teksKinur))
                      : Image.network(k.foto,
                          fit: BoxFit.contain,
                          headers: Api.i.headers,
                          errorBuilder: (_, __, ___) => Icon(Icons.directions_car, color: Kor.teksKinur)),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text('#${k.numero} ${k.merek.isEmpty ? '-' : k.merek}', style: const TextStyle(fontWeight: FontWeight.w700)),
                  Text('${k.plat} · ${k.kadeira} ${t('lbl_kadeira')}',
                      style: TextStyle(color: Kor.teksMamar, fontSize: 12.5)),
                  _tarifa(k.tarifa ?? Tarifa.taksi),
                ]),
              ),
              if (h.bele)
                FilledButton(
                  style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 10)),
                  onPressed: () => widget.onHili(d, k.numero),
                  child: Text(t('hili_kareta_nee'), style: const TextStyle(fontSize: 12.5)),
                ),
            ]),
          ],
        ]),
      ),
    );
  }

  Widget _estadu(DriverHotu h) {
    final (teks, kor) = h.bele
        ? (t('bele_bokin'), Kor.matak)
        : (h.estadu == 'order' ? (t('estadu_order'), const Color(0xFFCA8A04)) : (h.statusTeks, Kor.kinur));
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
      decoration: BoxDecoration(color: kor.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(10)),
      child: Text(teks, style: TextStyle(color: kor, fontSize: 11.5, fontWeight: FontWeight.w700)),
    );
  }

  Widget _tarifa(TabelaTarifa? tabela) {
    final teks = tabela?.teks(1) ?? '';
    if (teks.isEmpty) return const SizedBox.shrink();
    return Row(children: [
      const Icon(Icons.sell, size: 13, color: Kor.matak),
      const SizedBox(width: 4),
      Flexible(child: Text(teks, style: const TextStyle(fontSize: 12.5))),
    ]);
  }
}
