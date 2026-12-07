import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

import '../gps.dart';
import '../konstante.dart';

/// Viajen la'o: simu = ba foti kliente (rota ba fatin kliente), kaer = kliente sa'e ona,
/// la'o hamutuk ba destinu. Butaun: Pasajeiru sa'e / Remata, telefone, chat, navigasaun, kansela, multa.
class ViajenEkran extends StatefulWidget {
  final int pediduId;
  const ViajenEkran({super.key, required this.pediduId});

  @override
  State<ViajenEkran> createState() => _ViajenEkranState();
}

class _ViajenEkranState extends State<ViajenEkran> {
  final _mapa = MapController();
  bool _mapaPronto = false, _fitOna = false, _hein = false;
  Pedidu? _p;
  LatLng? _hau;
  Timer? _timer;
  StreamSubscription<LatLng>? _gps;
  final _rota = RotaCache();
  String? _statusIkus;

  @override
  void initState() {
    super.initState();
    _hau = Gps.ikus;
    _gps = Gps.pozisaun.listen((p) {
      if (!mounted) return;
      setState(() => _hau = p);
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
    super.dispose();
  }

  Future<void> _karrega() async {
    try {
      final p = Pedidu.fromJson(await Api.i.get('pedidu/${widget.pediduId}/'));
      if (!mounted) return;
      if (_statusIkus != null && _statusIkus != p.status && p.status == 'kansela') {
        _timer?.cancel();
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
        title: const Text("To'o destinu ona?"),
        content: const Text('Viajen remata no aplikasaun kurangu husi depozitu.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Seidauk')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Remata')),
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
        title: const Text('Viajen remata!'),
        content: Text('Simu osan husi kliente:\n${folin(p.tarifa)}',
            textAlign: TextAlign.center, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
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
        title: const Text('Pedidu kansela'),
        content: Text(p.kanselaRazaun.isEmpty ? 'Kliente kansela pedidu.' : p.kanselaRazaun),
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
      appBar: AppBar(title: Text(p == null ? 'Viajen' : (p.status == 'kaer' ? 'Ba destinu' : 'Ba foti kliente'))),
      body: p == null
          ? const Center(child: CircularProgressIndicator())
          : Column(children: [Expanded(child: _mapaWidget(p)), _panel(p)]),
    );
  }

  Widget _mapaWidget(Pedidu p) {
    final hau = _hau ?? p.driverPozisaun;
    final tula = p.status == 'kaer' && hau != null; // kliente sa'e ona: la'o hamutuk
    return FlutterMap(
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
        tileOsm(),
        if (_rota.rota != null && p.ativu)
          PolylineLayer(polylines: [Polyline(points: _rota.rota!.pontu, strokeWidth: 6, color: Kor.azul)]),
        MarkerLayer(markers: [
          markaDestinu(p.destinu, naran: p.destinuNaran),
          if (hau != null) markaOjek(hau, jenis: p.driverJenis, kor: Kor.laranja),
          markaKliente(tula ? hau! : p.foti, tula: tula),
        ]),
      ],
    );
  }

  Widget _panel(Pedidu p) {
    final baDestinu = p.status == 'kaer';
    final alvu = baDestinu ? p.destinu : p.foti;
    return Material(
      elevation: 10,
      color: Colors.white,
      borderRadius: const BorderRadius.vertical(top: Radius.circular(22)),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
          child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            PassuViajen(p.status),
            const SizedBox(height: 10),
            Row(children: [
              const CircleAvatar(backgroundColor: Kor.azul, child: Icon(Icons.person, color: Colors.white)),
              const SizedBox(width: 12),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(p.klienteNaran, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 17)),
                  Text(
                    baDestinu ? 'Ba: ${p.destinuNaran}' : 'Foti kliente${_rota.rota != null ? ' · ${_rota.rota!.teks}' : ''}',
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(color: Colors.black54),
                  ),
                ]),
              ),
              Text(folin(p.tarifa), style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: Kor.navy)),
            ]),
            if (baDestinu && _rota.rota != null)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text('Destinu: ${_rota.rota!.teks}', style: const TextStyle(color: Colors.black54)),
              ),
            const SizedBox(height: 10),
            Row(mainAxisAlignment: MainAxisAlignment.spaceAround, children: [
              BotaunIkon(Icons.call, 'Telefone',
                  kor: Kor.matak,
                  onTap: p.klienteTelefone.isEmpty ? null : () => telefone(context, p.klienteTelefone)),
              BotaunIkon(Icons.chat, 'Chat',
                  badge: p.chatFoun,
                  onTap: !p.chat
                      ? null
                      : () => Navigator.push(context, MaterialPageRoute(
                            builder: (_) => ChatEkran(pediduId: p.id, titulu: p.klienteNaran, lalais: lalaisDriver),
                          ))),
              BotaunIkon(Icons.navigation, 'Navigasaun',
                  kor: Kor.azul, onTap: () => navigasaun(alvu.latitude, alvu.longitude)),
              BotaunIkon(Icons.cancel, 'Halangan',
                  kor: Kor.mean,
                  onTap: p.status != 'simu'
                      ? null
                      : () async {
                          if (await kanselaPedidu(context, p.id) && mounted) Navigator.pop(context);
                        }),
            ]),
            if (p.multaHein > 0) ...[
              const SizedBox(height: 8),
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(foregroundColor: Kor.mean, side: const BorderSide(color: Kor.mean)),
                onPressed: _hein ? null : () => _aksaun('multa-lunas'),
                icon: const Icon(Icons.payments),
                label: Text('Simu ona multa ${folin(p.multaHein)} husi kliente'),
              ),
            ],
            const SizedBox(height: 10),
            if (p.status == 'simu')
              ElevatedButton.icon(
                style: ElevatedButton.styleFrom(backgroundColor: Kor.navy),
                onPressed: _hein || p.multaHein > 0 ? null : () => _aksaun('kaer'),
                icon: const Icon(Icons.person_add_alt_1),
                label: const Text("Pasajeiru sa'e ona"),
              )
            else if (p.status == 'kaer')
              ElevatedButton.icon(
                style: ElevatedButton.styleFrom(backgroundColor: Kor.matak),
                onPressed: _hein ? null : _konfirmaRemata,
                icon: const Icon(Icons.flag),
                label: const Text('Remata viajen'),
              )
            else
              OutlinedButton(onPressed: () => Navigator.pop(context), child: const Text('Fila')),
          ]),
        ),
      ),
    );
  }
}
