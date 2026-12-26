import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';
import 'package:url_launcher/url_launcher.dart';

import '../gps.dart';
import '../konstante.dart';

/// Viajen la'o (hanesan mapa "Ita-nia Lokasaun" + detalle pedidu web):
/// simu = ba foti kliente, kaer = kliente sa'e ona, la'o hamutuk ba destinu.
/// Rota + instrusaun dalan, Pasajeiru kaer / Remata, telefone, chat, navigasaun, Google Maps, halangan, multa,
/// tabela detalle.
class ViajenEkran extends StatefulWidget {
  final int pediduId;
  const ViajenEkran({super.key, required this.pediduId});

  @override
  State<ViajenEkran> createState() => _ViajenEkranState();
}

class _ViajenEkranState extends State<ViajenEkran> {
  final _mapa = MapController();
  bool _mapaPronto = false, _fitOna = false, _hein = false, _instrusaun = true;
  Pedidu? _p;
  LatLng? _hau;
  Timer? _timer;
  StreamSubscription<LatLng>? _gps;
  final _rota = RotaCache();
  String? _statusIkus;
  final _voz = NavVoz(); // voz navigasaun (La'o los / 5 metru tan lisuk karuk / To'o ona)

  @override
  void initState() {
    super.initState();
    _hau = Gps.ikus;
    _voz.hahu().then((_) {
      if (mounted) setState(() {});
    });
    _gps = Gps.pozisaun.listen((p) {
      if (!mounted) return;
      setState(() => _hau = p);
      _voz.pozisaun(p);
      if (_p != null) _atualizaRota(_p!);
    });
    Gps.hahu(); // GPS tenke la'o durante viajen
    _karrega();
    _timer = Timer.periodic(Konfig.polling, (_) => _karrega());
  }

  @override
  void dispose() {
    _timer?.cancel();
    _gps?.cancel();
    _voz.para();
    super.dispose();
  }

  Future<void> _karrega() async {
    try {
      final p = Pedidu.fromJson(await Api.i.get('pedidu/${widget.pediduId}/'));
      if (!mounted) return;
      if (_statusIkus != null && _statusIkus != p.status && p.status == 'kansela') {
        _timer?.cancel();
        Nada.tokaDalaIda();
        _dialogKansela(p);
      }
      _statusIkus = p.status;
      _hau ??= p.driverPozisaun;
      setState(() => _p = p);
      _atualizaRota(p);
    } catch (_) {}
  }

  Future<void> _atualizaRota(Pedidu p) async {
    final hau = _hau ?? p.driverPozisaun;
    if (hau == null || !p.ativu) return;
    final ba = p.status == 'kaer' ? p.destinu : p.foti;
    final r = await _rota.atualiza(hau, ba);
    if (r != null) _voz.rota(r, ba, p.status == 'kaer' ? 'destinu' : 'foti'); // instrusaun foun ba voz
    if (r != null && mounted) setState(() {});
    if (!_mapaPronto) return;
    if (!_fitOna) {
      _fitOna = true;
      fitPontu(_mapa, [hau, ba]);
    } else {
      tuirKendaraan(_mapa, hau);
    }
  }

  Future<void> _aksaun(String naran) async {
    setState(() => _hein = true);
    try {
      final j = await Api.i.post('driver/pedidu/${widget.pediduId}/$naran/');
      if (!mounted) return;
      final p = Pedidu.fromJson(j.containsKey('pedidu') ? (j['pedidu'] as Map).cast() : j);
      setState(() => _p = p);
      if (naran == 'multa-lunas') hatuduMensajem(context, t('multa_lunas_ok'));
      _fitOna = false;
      _rota.hamoos();
      _atualizaRota(p);
      if (p.status == 'remata') _dialogRemata(p);
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _hein = false);
    }
  }

  Future<void> _konfirmaRemata() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(t('remata')),
        content: Text(t('konfirma_aksaun')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t('fila'))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(t('remata'))),
        ],
      ),
    );
    if (ok == true) _aksaun('remata');
  }

  void _dialogRemata(Pedidu p) {
    _timer?.cancel();
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => AlertDialog(
        icon: const Icon(Icons.check_circle, color: Kor.matak, size: 56),
        title: Text(t('pedidu_remata')),
        content: Text('${t('tarifa')}: ${folin(p.tarifa)}',
            textAlign: TextAlign.center, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
        actions: [
          FilledButton(
            onPressed: () {
              Navigator.pop(ctx);
              Navigator.pop(context);
            },
            child: const Text('OK'),
          ),
        ],
      ),
    );
  }

  void _dialogKansela(Pedidu p) {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => AlertDialog(
        icon: const Icon(Icons.cancel, color: Kor.mean, size: 52),
        title: Text(t('pedidu_kansela')),
        content: Text([
          if (p.kanselaHusiTeks.isNotEmpty) p.kanselaHusiTeks,
          if (p.kanselaRazaun.isNotEmpty) '${t('razaun')}: ${p.kanselaRazaun}',
        ].join('\n')),
        actions: [
          FilledButton(
            onPressed: () {
              Navigator.pop(ctx);
              Navigator.pop(context);
            },
            child: const Text('OK'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final p = _p;
    return Scaffold(
      appBar: AppBar(
        title: Text(p == null ? t('menu_lokasaun_ita') : (p.status == 'kaer' ? t('ba_destinu') : t('driver_ba_kliente'))),
        actions: [
          const IndikadorSinyal(),
          // Voz navigasaun ativa / la ativa
          IconButton(
            tooltip: t('voz_navigasaun'),
            icon: Icon(_voz.ativu ? Icons.volume_up : Icons.volume_off),
            onPressed: () async {
              await _voz.troka(!_voz.ativu);
              if (_voz.ativu) _voz.koalia(t('voz_los'));
              if (mounted) setState(() {});
            },
          ),
          const ChatIkonButaun(lalais: lalaisDriver),
        ],
      ),
      body: p == null
          ? const Center(child: CircularProgressIndicator())
          : Column(children: [Expanded(flex: 5, child: _mapaWidget(p)), Expanded(flex: 6, child: _panel(p))]),
    );
  }

  Widget _mapaWidget(Pedidu p) {
    final hau = _hau ?? p.driverPozisaun;
    final tula = p.status == 'kaer' && hau != null; // kliente sa'e ona: la'o hamutuk
    final rota = _rota.rota;
    return Stack(children: [
      FlutterMap(
        mapController: _mapa,
        options: MapOptions(
          initialCenter: hau ?? p.foti,
          initialZoom: 15,
          interactionOptions: const InteractionOptions(flags: InteractiveFlag.all & ~InteractiveFlag.rotate),
          onMapReady: () {
            _mapaPronto = true;
            _atualizaRota(p);
          },
        ),
        children: [
          const TileMapa(), // Mapa ka Satelite
          const TileNaranSatelite(),
          if (rota != null && p.ativu)
            PolylineLayer(polylines: [Polyline(points: rota.pontu, strokeWidth: 6, color: Kor.azul)]),
          MarkerLayer(markers: [
            markaDestinu(p.destinu, naran: p.destinuNaran),
            if (hau != null) markaOjek(hau, jenis: p.driverJenis, kor: Kor.laranja),
            markaKliente(tula ? hau : p.foti, tula: tula),
          ]),
        ],
      ),
      // Troka Mapa / Satelite
      const Positioned(left: 10, bottom: 12, child: ButaunSatelite()),
      // Panah arah (los / ba liman karuk / ba liman los / to'o ona) + voz tuir rota
      if (p.ativu)
        Positioned(left: 0, right: 0, bottom: 12, child: Center(child: PanahNav(_voz.panah))),
      // Instrusaun dalan (hanesan panel instrusaun iha mapa driver web)
      if (rota != null && rota.passu.isNotEmpty && p.ativu)
        Positioned(
          top: 8,
          right: 8,
          left: _instrusaun ? 8 : null,
          child: Material(
            elevation: 4,
            borderRadius: BorderRadius.circular(12),
            color: Kor.kaixa,
            child: _instrusaun
                ? ConstrainedBox(
                    constraints: const BoxConstraints(maxHeight: 170),
                    child: Column(mainAxisSize: MainAxisSize.min, children: [
                      ListTile(
                        dense: true,
                        leading: const Icon(Icons.alt_route, color: Kor.azul),
                        title: Text(rota.teks, style: const TextStyle(fontWeight: FontWeight.w800)),
                        trailing: IconButton(
                          icon: const Icon(Icons.close, size: 20),
                          onPressed: () => setState(() => _instrusaun = false),
                        ),
                      ),
                      Flexible(
                        child: ListView(
                          shrinkWrap: true,
                          padding: EdgeInsets.zero,
                          children: rota.passu
                              .map((s) => ListTile(
                                    dense: true,
                                    visualDensity: VisualDensity.compact,
                                    leading: Icon(s.ikon, color: Kor.navyTeks),
                                    title: Text(s.teks, style: const TextStyle(fontSize: 13)),
                                    trailing: Text(km(s.metru / 1000), style: const TextStyle(fontSize: 12)),
                                  ))
                              .toList(),
                        ),
                      ),
                    ]),
                  )
                : IconButton(
                    tooltip: t('arah_dalan'),
                    icon: const Icon(Icons.alt_route, color: Kor.azul),
                    onPressed: () => setState(() => _instrusaun = true),
                  ),
          ),
        ),
    ]);
  }

  Widget _lina(String label, String valor, {bool forte = false}) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 4),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          SizedBox(width: 120, child: Text(label, style: const TextStyle(fontWeight: FontWeight.w700))),
          Expanded(child: Text(valor, style: TextStyle(fontWeight: forte ? FontWeight.w800 : FontWeight.normal))),
        ]),
      );

  Widget _panel(Pedidu p) {
    final baDestinu = p.status == 'kaer';
    final alvu = baDestinu ? p.destinu : p.foti;
    return Material(
      elevation: 10,
      color: Kor.kaixa,
      borderRadius: const BorderRadius.vertical(top: Radius.circular(22)),
      child: ListView(padding: const EdgeInsets.fromLTRB(16, 14, 16, 20), children: [
        PassuViajen(p.status),
        // Driver to'o ona fatin foti: prontu antar kliente ba destinu ne'ebé tandai
        if (p.toO)
          Container(
            margin: const EdgeInsets.only(top: 10),
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: Kor.dk(const Color(0xFFD4EDDA), const Color(0xFF12301F)), borderRadius: BorderRadius.circular(10)),
            child: Row(children: [
              const Icon(Icons.check_circle, color: Kor.matak),
              const SizedBox(width: 8),
              Expanded(
                child: Text('${t('driver_to_o_titulu')} · ${t('driver_to_o_foti')}',
                    style: TextStyle(color: Kor.dk(const Color(0xFF155724), const Color(0xFFA7F3C4)), fontWeight: FontWeight.w600)),
              ),
            ]),
          ),
        const SizedBox(height: 10),
        Row(children: [
          const CircleAvatar(backgroundColor: Kor.azul, child: Icon(Icons.person, color: Colors.white)),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(p.klienteNaran, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 17)),
              Text(
                baDestinu
                    ? '${t('ba_destinu')}: ${p.destinuNaran}'
                    : p.toO
                        ? t('driver_to_o_titulu')
                        : '${t('driver_ba_kliente')}${_rota.rota != null ? ' · ${_rota.rota!.teks}' : ''}',
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(color: Kor.teksMamar),
              ),
            ]),
          ),
          Text(folin(p.tarifa), style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: Kor.navyTeks)),
        ]),
        // Patokan kliente: hatudu bainhira driver ba foti (la presiza depois kliente sa'e)
        if (p.patokan.isNotEmpty && !baDestinu)
          Container(
            margin: const EdgeInsets.only(top: 10),
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: Kor.dk(const Color(0xFFFFF3CD), const Color(0xFF3A2E10)), borderRadius: BorderRadius.circular(10)),
            child: Row(children: [
              Icon(Icons.signpost, color: Kor.navyTeks),
              const SizedBox(width: 8),
              Expanded(
                  child: Text('${t('patokan', 'Patokan')}: ${p.patokan}',
                      style: const TextStyle(fontWeight: FontWeight.w700))),
            ]),
          ),
        const SizedBox(height: 10),
        Row(mainAxisAlignment: MainAxisAlignment.spaceAround, children: [
          BotaunIkon(Icons.call, t('app_telefone', 'Telefone'),
              kor: Kor.matak,
              onTap: p.klienteTelefone.isEmpty ? null : () => telefone(context, p.klienteTelefone)),
          BotaunIkon(Icons.forum, t('chat'),
              badge: p.chatFoun,
              onTap: !p.chat
                  ? null
                  : () => Navigator.push(context, MaterialPageRoute(
                        builder: (_) => ChatEkran(pediduId: p.id, titulu: p.klienteNaran, lalais: lalaisDriver),
                      ))),
          BotaunIkon(Icons.navigation, t('navigasaun'),
              kor: Kor.azul, onTap: () => navigasaun(alvu.latitude, alvu.longitude)),
          BotaunIkon(Icons.warning_amber, t('butaun_halangan'),
              kor: Kor.mean,
              onTap: p.status != 'simu'
                  ? null
                  : () async {
                      if (await kanselaPedidu(context, p.id, titulu: t('butaun_halangan'), multa: p.multaKanselaAgora) &&
                          mounted) {
                        Navigator.pop(context);
                      }
                    }),
        ]),
        // Multa kansela uluk husi kliente: driver simu osan, klik Lunas molok Kaer (hanesan web)
        if (p.multaHein > 0) ...[
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: Kor.dk(const Color(0xFFF8D7DA), const Color(0xFF3A1517)), borderRadius: BorderRadius.circular(10)),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Text('${t('multa_driver_simu')} ${folin(p.multaHein)}', style: TextStyle(color: Kor.dk(const Color(0xFF721C24), const Color(0xFFFECACA)))),
              const SizedBox(height: 6),
              FilledButton.icon(
                style: FilledButton.styleFrom(backgroundColor: Kor.matak),
                onPressed: _hein ? null : () => _aksaun('multa-lunas'),
                icon: const Icon(Icons.check),
                label: Text(t('multa_butaun_lunas')),
              ),
            ]),
          ),
        ],
        const SizedBox(height: 10),
        if (p.status == 'simu')
          ElevatedButton.icon(
            style: ElevatedButton.styleFrom(backgroundColor: Kor.navy),
            onPressed: _hein || p.multaHein > 0 ? null : () => _aksaun('kaer'),
            icon: const Icon(Icons.person_add_alt_1),
            label: Text(t('pasajeiru_kaer')),
          )
        else if (p.status == 'kaer')
          ElevatedButton.icon(
            style: ElevatedButton.styleFrom(backgroundColor: Kor.matak),
            onPressed: _hein ? null : _konfirmaRemata,
            icon: const Icon(Icons.flag),
            label: Text(t('remata')),
          )
        else
          OutlinedButton(onPressed: () => Navigator.pop(context), child: Text(t('fila'))),
        const SizedBox(height: 8),
        OutlinedButton.icon(
          onPressed: () => launchUrl(
            Uri.parse('https://www.google.com/maps/search/?api=1&query=${p.foti.latitude},${p.foti.longitude}'),
            mode: LaunchMode.externalApplication,
          ),
          icon: const Icon(Icons.map_outlined),
          label: Text(t('loke_google_maps')),
        ),
        const Divider(height: 24),
        // Tabela detalle (hanesan pájina detalle pedidu web)
        Row(children: [
          Text('${t('pedidu')} #${p.id}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
          const Spacer(),
          StatusChip(p.status, p.statusTeks),
        ]),
        const SizedBox(height: 6),
        _lina(t('kliente'), p.klienteNaran),
        _lina(t('ojek'), p.driverNaran),
        _lina(t('lbl_plat_motor'), p.plat),
        if (p.destinuNaran.isNotEmpty) _lina(t('destinu'), p.destinuNaran),
        if (p.patokan.isNotEmpty) _lina(t('patokan', 'Patokan'), p.patokan),
        _lina(t('tipu_viajen'), p.tipuViajenTeks),
        _lina(t('distansia'), p.baFila
            ? '${p.distansiaKm.toStringAsFixed(2)} km × 2 = ${p.distansiaTotalKm.toStringAsFixed(2)} km'
            : '${p.distansiaKm.toStringAsFixed(2)} km'),
        _lina(t('tarifa'), folin(p.tarifa), forte: true),
        if (p.multa > 0)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 4),
            child: Row(children: [
              SizedBox(width: 120, child: Text(t('multa_kansela'), style: const TextStyle(fontWeight: FontWeight.w700))),
              MultaInfo(p),
            ]),
          ),
        _lina(t('data'), p.data),
      ]),
    );
  }
}
