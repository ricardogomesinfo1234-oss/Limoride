import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

import '../konstante.dart';

/// Pedidu ida: konta-tempu minutu 2 (driver tenke simu), driver mai foti (pontu la'o),
/// depois sa'e: kliente no driver la'o hamutuk ba destinu. Chat, telefone, kansela.
class PediduEkran extends StatefulWidget {
  final int pediduId;
  const PediduEkran({super.key, required this.pediduId});

  @override
  State<PediduEkran> createState() => _PediduEkranState();
}

class _PediduEkranState extends State<PediduEkran> {
  final _mapa = MapController();
  bool _mapaPronto = false, _fitOna = false;
  late int _id = widget.pediduId;
  Pedidu? _p;
  String? _statusIkus;
  int _resta = 0;
  Timer? _timer, _relojiu;
  final _rota = RotaCache();
  String? _erro;

  @override
  void initState() {
    super.initState();
    _karrega();
    _timer = Timer.periodic(Konfig.polling, (_) => _karrega());
    _relojiu = Timer.periodic(const Duration(seconds: 1), (_) {
      if (_resta > 0 && mounted) setState(() => _resta--);
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    _relojiu?.cancel();
    super.dispose();
  }

  Future<void> _karrega() async {
    try {
      final p = Pedidu.fromJson(await Api.i.get('pedidu/$_id/'));
      if (!mounted) return;
      // Driver la simu iha minutu 2 / rejeita: sistema pasa ba driver besik seluk
      if (p.pediduFoun != null) {
        _id = p.pediduFoun!;
        _fitOna = false;
        _rota.hamoos();
        hatuduMensajem(context, 'Driver la simu. Sistema buka driver besik seluk...');
        await _karrega();
        return;
      }
      if (_statusIkus != null && _statusIkus != p.status) {
        if (p.status == 'simu') Nada.tokaDalaIda();
        if (p.status == 'remata') _remata(p);
      }
      _statusIkus = p.status;
      setState(() {
        _p = p;
        _erro = null;
        if (p.resta != null) _resta = p.resta!;
      });
      await _atualizaRota(p);
      if (!p.ativu) _timer?.cancel();
    } catch (e) {
      if (mounted) setState(() => _erro = e.toString());
    }
  }

  /// Rota: driver -> fatin foti (simu) / driver -> destinu (kaer) / foti -> destinu (hein driver)
  Future<void> _atualizaRota(Pedidu p) async {
    final ojek = p.driverPozisaun;
    LatLng husi, ba;
    if (p.status == 'kaer' && ojek != null) {
      husi = ojek;
      ba = p.destinu;
    } else if (p.status == 'simu' && ojek != null) {
      husi = ojek;
      ba = p.foti;
    } else {
      husi = p.foti;
      ba = p.destinu;
    }
    final r = await _rota.atualiza(husi, ba);
    if (r != null && mounted) setState(() {});
    if (!_mapaPronto) return;
    if (!_fitOna) {
      _fitOna = true;
      fitPontu(_mapa, [p.foti, p.destinu, if (ojek != null) ojek]);
    } else if (ojek != null && (p.status == 'simu' || p.status == 'kaer')) {
      tuirKendaraan(_mapa, ojek); // mapa tuir kendaraan
    }
  }

  void _remata(Pedidu p) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        icon: const Icon(Icons.check_circle, color: Kor.matak, size: 56),
        title: const Text("To'o ona!"),
        content: Text('Viajen remata.\nSelu ba driver: ${folin(p.tarifa)}\n\nObrigadu uza LIMORIDE!',
            textAlign: TextAlign.center),
        actions: [
          FilledButton(
            onPressed: () {
              Navigator.pop(ctx);
              Navigator.of(context).popUntil((r) => r.isFirst);
            },
            child: const Text('Fila ba mapa'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final p = _p;
    return Scaffold(
      appBar: AppBar(title: Text(p == null ? 'Pedidu' : 'Pedidu #${p.id}')),
      body: p == null
          ? Center(child: _erro == null ? const CircularProgressIndicator() : Text(_erro!))
          : Column(children: [
              Expanded(child: _mapaWidget(p)),
              _panel(p),
            ]),
    );
  }

  Widget _mapaWidget(Pedidu p) {
    final ojek = p.driverPozisaun;
    final tula = p.status == 'kaer' && ojek != null; // kliente sa'e ona: la'o hamutuk
    return FlutterMap(
      mapController: _mapa,
      options: MapOptions(
        initialCenter: p.foti,
        initialZoom: 14,
        interactionOptions: const InteractionOptions(flags: InteractiveFlag.all & ~InteractiveFlag.rotate),
        onMapReady: () {
          _mapaPronto = true;
          _atualizaRota(p);
        },
      ),
      children: [
        tileOsm(),
        if (_rota.rota != null)
          PolylineLayer(polylines: [
            Polyline(
              points: _rota.rota!.pontu,
              strokeWidth: 5,
              color: p.status == 'pendente' ? const Color(0xFF111827) : korHex(p.driverKor, Kor.azul),
            ),
          ]),
        MarkerLayer(markers: [
          markaDestinu(p.destinu, naran: p.destinuNaran),
          if (ojek != null && p.ativu) markaOjek(ojek, jenis: p.driverJenis, kor: Kor.laranja, naran: p.driverNaran.split(' ').first),
          markaKliente(tula ? ojek : p.foti, tula: tula),
        ]),
      ],
    );
  }

  Widget _panel(Pedidu p) {
    String titulu;
    switch (p.status) {
      case 'pendente':
        titulu = 'Hein driver simu...';
        break;
      case 'simu':
        titulu = 'Driver mai foti ita';
        break;
      case 'kaer':
        titulu = 'Iha dalan ba destinu';
        break;
      case 'remata':
        titulu = "To'o ona";
        break;
      default:
        titulu = p.statusTeks;
    }
    return Material(
      elevation: 10,
      color: Colors.white,
      borderRadius: const BorderRadius.vertical(top: Radius.circular(22)),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
          child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            if (p.status != 'kansela' && p.status != 'rejeita') PassuViajen(p.status),
            const SizedBox(height: 10),
            Row(children: [
              Expanded(child: Text(titulu, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800))),
              StatusChip(p.status, p.statusTeks),
            ]),
            if (_rota.rota != null && p.ativu)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  p.status == 'simu' ? 'Driver to\'o iha ${_rota.rota!.teks}' : _rota.rota!.teks,
                  style: const TextStyle(color: Colors.black54),
                ),
              ),
            if (p.status == 'pendente')
              Container(
                margin: const EdgeInsets.only(top: 10),
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(color: Kor.laranja.withOpacity(0.15), borderRadius: BorderRadius.circular(12)),
                child: Column(children: [
                  Text('⏱ Driver tenke simu iha ${minutuSegundu(_resta)}',
                      style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                  const Text('Se driver la simu, sistema kansela no buka driver besik seluk automatiku.',
                      textAlign: TextAlign.center, style: TextStyle(fontSize: 12.5)),
                ]),
              ),
            if (p.status == 'kansela' || p.status == 'rejeita')
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  p.kanselaRazaun.isNotEmpty ? p.kanselaRazaun : 'La iha driver disponivel. Koko bokin fali.',
                  style: const TextStyle(color: Kor.mean),
                ),
              ),
            if (p.multaHein > 0)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text('Multa kansela uluk: selu ${folin(p.multaHein)} ba driver.',
                    style: const TextStyle(color: Kor.mean, fontWeight: FontWeight.w600)),
              ),
            const Divider(height: 22),
            Row(children: [
              FotoRede(p.driverFoto, size: 50, ikon: p.taksi ? Icons.local_taxi : Icons.two_wheeler),
              const SizedBox(width: 12),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(p.driverNaran, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                  Text('${p.plat} · ${km(p.distansiaTotalKm)}', style: const TextStyle(color: Colors.black54)),
                ]),
              ),
              Text(folin(p.tarifa), style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: Kor.navy)),
            ]),
            const SizedBox(height: 10),
            Row(mainAxisAlignment: MainAxisAlignment.spaceAround, children: [
              BotaunIkon(Icons.call, 'Telefone',
                  kor: Kor.matak,
                  onTap: p.driverTelefone.isEmpty ? null : () => telefone(context, p.driverTelefone)),
              BotaunIkon(Icons.chat, 'Chat',
                  badge: p.chatFoun,
                  onTap: !p.chat
                      ? null
                      : () => Navigator.push(context, MaterialPageRoute(
                            builder: (_) => ChatEkran(pediduId: p.id, titulu: p.driverNaran, lalais: lalaisKliente),
                          ))),
              BotaunIkon(Icons.cancel, 'Kansela',
                  kor: Kor.mean,
                  onTap: !p.beleKansela
                      ? null
                      : () async {
                          if (await kanselaPedidu(context, p.id)) _karrega();
                        }),
            ]),
            if (!p.ativu)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: OutlinedButton(
                  onPressed: () => Navigator.of(context).popUntil((r) => r.isFirst),
                  child: const Text('Fila ba mapa'),
                ),
              ),
          ]),
        ),
      ),
    );
  }
}
