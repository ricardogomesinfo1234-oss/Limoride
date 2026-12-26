import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

import '../konstante.dart';

/// Pedidu ida (hanesan pájina detalle pedidu web): status, konta-tempu minutu 2, rota ojek, driver
/// (foto, plat, chat, telefone), tabela detalle (distansia, tarifa, multa, data), kansela, buka ojek seluk.
/// Depois sa'e: kliente no driver la'o hamutuk ba destinu.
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
  bool _toOIkus = false;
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
        hatuduMensajem(context, t('notif_pedidu_rejeita'));
        await _karrega();
        return;
      }
      if (_statusIkus != null && _statusIkus != p.status) {
        Nada.tokaDalaIda();
        if (p.status == 'remata') _remata(p);
      }
      _statusIkus = p.status;
      // Driver to'o ona fatin foti: bunyi dala ida
      if (p.toO && !_toOIkus) Nada.tokaDalaIda();
      _toOIkus = p.toO;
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
      tuirKendaraan(_mapa, ojek);
    }
  }

  void _remata(Pedidu p) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        icon: const Icon(Icons.check_circle, color: Kor.matak, size: 56),
        title: Text(t('pedidu_remata')),
        content: Text('${t('notif_pedidu_remata')}\n\n${t('tarifa')}: ${folin(p.tarifa)}', textAlign: TextAlign.center),
        actions: [
          FilledButton(
            onPressed: () {
              Navigator.pop(ctx);
              Navigator.of(context).popUntil((r) => r.isFirst);
            },
            child: Text(t('fila_ba_mapa')),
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
        title: Text(p == null ? t('pedidu') : '${t('pedidu')} #${p.id}'),
        actions: const [IndikadorSinyal(), ChatIkonButaun(lalais: lalaisKliente)],
      ),
      body: p == null
          ? Center(child: _erro == null ? const CircularProgressIndicator() : Text(_erro!))
          : Column(children: [
              Expanded(flex: 5, child: _mapaWidget(p)),
              Expanded(flex: 6, child: _panel(p)),
            ]),
    );
  }

  Widget _mapaWidget(Pedidu p) {
    final ojek = p.driverPozisaun;
    final tula = p.status == 'kaer' && ojek != null;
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
        const TileMapa(), // Mapa ka Satelite (hili iha Mapa Ojek)
        const TileNaranSatelite(),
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
          if (ojek != null && p.ativu)
            markaOjek(ojek, jenis: p.driverJenis, kor: Kor.laranja, naran: p.driverNaran.split(' ').first),
          markaKliente(tula ? ojek : p.foti, tula: tula),
        ]),
      ],
    );
  }

  Widget _lina(String label, Widget valor) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 5),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          SizedBox(width: 120, child: Text(label, style: TextStyle(fontWeight: FontWeight.w700, color: Kor.teks))),
          Expanded(child: valor),
        ]),
      );

  Widget _panel(Pedidu p) {
    final kansela = p.status == 'kansela' || p.status == 'rejeita';
    String titulu;
    switch (p.status) {
      case 'pendente':
        titulu = t('hein_ojek_simu');
        break;
      case 'simu':
        titulu = p.toO ? t('driver_to_o_titulu') : t('ojek_ba_foti');
        break;
      case 'kaer':
        titulu = t('ba_destinu');
        break;
      default:
        titulu = p.statusTeks;
    }
    return Material(
      elevation: 10,
      color: Kor.kaixa,
      borderRadius: const BorderRadius.vertical(top: Radius.circular(22)),
      child: ListView(padding: const EdgeInsets.fromLTRB(16, 14, 16, 20), children: [
        if (!kansela) PassuViajen(p.status),
        const SizedBox(height: 10),
        Row(children: [
          Expanded(child: Text(titulu, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800))),
          StatusChip(p.status, p.statusTeks),
        ]),
        if (_rota.rota != null && p.ativu)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: Text(
              p.status == 'simu' ? '${t('eta_ojek')} ${_rota.rota!.teks}' : '${t('rota_destinu')}: ${_rota.rota!.teks}',
              style: TextStyle(color: Kor.teksMamar),
            ),
          ),
        // Driver to'o ona fatin foti (hanesan web): prontu antar ba destinu ne'ebé tandai
        if (p.toO)
          Container(
            margin: const EdgeInsets.only(top: 10),
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(color: Kor.dk(const Color(0xFFD4EDDA), const Color(0xFF12301F)), borderRadius: BorderRadius.circular(12)),
            child: Column(children: [
              Row(mainAxisAlignment: MainAxisAlignment.center, children: [
                const Icon(Icons.check_circle, color: Kor.matak),
                const SizedBox(width: 6),
                Text(t('driver_to_o_titulu'),
                    style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: Kor.dk(const Color(0xFF155724), const Color(0xFFA7F3C4)))),
              ]),
              Text(t('driver_to_o_foti'), textAlign: TextAlign.center, style: TextStyle(color: Kor.dk(const Color(0xFF155724), const Color(0xFFA7F3C4)))),
            ]),
          ),
        // Konta-tempu minutu 2 (hanesan web)
        if (p.status == 'pendente')
          Container(
            margin: const EdgeInsets.only(top: 10),
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: Kor.dk(const Color(0xFFFFF3CD), const Color(0xFF3A2E10)), borderRadius: BorderRadius.circular(12)),
            child: Column(children: [
              Text('⏱ ${t('tempu_simu')} ${minutuSegundu(_resta)}',
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 17)),
              Text(t('tempu_simu_info'), textAlign: TextAlign.center, style: const TextStyle(fontSize: 12.5)),
            ]),
          ),
        // Multa kansela uluk: kliente selu ba driver molok viajen
        if (p.multaHein > 0)
          Container(
            margin: const EdgeInsets.only(top: 10),
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: Kor.dk(const Color(0xFFF8D7DA), const Color(0xFF3A1517)), borderRadius: BorderRadius.circular(10)),
            child: Text('${t('multa_kliente_selu')} ${folin(p.multaHein)}', style: TextStyle(color: Kor.dk(const Color(0xFF721C24), const Color(0xFFFECACA)))),
          ),
        // Kansela: se mak kansela, razaun, data + buka ojek seluk
        if (kansela)
          Container(
            margin: const EdgeInsets.only(top: 10),
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(color: Kor.dk(const Color(0xFFF8D7DA), const Color(0xFF3A1517)), borderRadius: BorderRadius.circular(10)),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              if (p.kanselaHusiTeks.isNotEmpty)
                Text('⊗ ${p.kanselaHusiTeks}', style: TextStyle(fontWeight: FontWeight.w800, color: Kor.dk(const Color(0xFF721C24), const Color(0xFFFECACA)))),
              if (p.kanselaRazaun.isNotEmpty) Text('${t('razaun')}: ${p.kanselaRazaun}'),
              if (p.kanselaHusiTeks.isEmpty) Text(t('driver_la_disponivel')),
              if (p.dataKansela.isNotEmpty) Text(p.dataKansela, style: const TextStyle(fontSize: 12)),
              const SizedBox(height: 8),
              FilledButton.icon(
                onPressed: () => Navigator.of(context).popUntil((r) => r.isFirst),
                icon: const Icon(Icons.search),
                label: Text(t('buka_ojek_seluk')),
              ),
            ]),
          ),
        const Divider(height: 22),
        // Driver: foto, naran, plat, chat, telefone (hanesan web)
        Row(children: [
          FotoRede(p.driverFoto, size: 56, ikon: p.taksi ? Icons.local_taxi : Icons.two_wheeler),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(p.driverNaran, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
              const SizedBox(height: 3),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                decoration: BoxDecoration(color: const Color(0xFF1F2937), borderRadius: BorderRadius.circular(6)),
                child: Text(p.plat, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w700)),
              ),
            ]),
          ),
          if (p.chat)
            IconButton.filled(
              style: IconButton.styleFrom(backgroundColor: Kor.navy),
              onPressed: () => Navigator.push(context, MaterialPageRoute(
                builder: (_) => ChatEkran(pediduId: p.id, titulu: p.driverNaran, lalais: lalaisKliente),
              )),
              icon: Badge(isLabelVisible: p.chatFoun > 0, label: Text('${p.chatFoun}'),
                  child: const Icon(Icons.forum, color: Colors.white)),
            ),
          if (p.driverTelefone.isNotEmpty)
            IconButton.filled(
              style: IconButton.styleFrom(backgroundColor: Kor.matak),
              onPressed: () => telefone(context, p.driverTelefone),
              icon: const Icon(Icons.call, color: Colors.white),
            ),
        ]),
        if (p.beleKansela) ...[
          const SizedBox(height: 10),
          OutlinedButton.icon(
            style: OutlinedButton.styleFrom(foregroundColor: Kor.mean, side: const BorderSide(color: Kor.mean)),
            icon: const Icon(Icons.cancel),
            label: Text(t('kansela')),
            onPressed: () async {
              if (await kanselaPedidu(context, p.id, multa: p.multaKanselaAgora)) _karrega();
            },
          ),
        ],
        const Divider(height: 22),
        // Tabela detalle (hanesan web)
        _lina(t('ojek'), Row(children: [
          Container(width: 10, height: 10, decoration: BoxDecoration(color: korHex(p.driverKor), shape: BoxShape.circle)),
          const SizedBox(width: 6),
          Expanded(child: Text(p.driverNaran)),
        ])),
        _lina(t('lbl_plat_motor'), Text(p.plat)),
        if (p.destinuNaran.isNotEmpty) _lina(t('destinu'), Text(p.destinuNaran)),
        if (p.patokan.isNotEmpty) _lina(t('patokan', 'Patokan'), Text(p.patokan)),
        _lina(t('tipu_viajen'), Text(p.tipuViajenTeks)),
        _lina(t('distansia'), Text(p.baFila
            ? '${p.distansiaKm.toStringAsFixed(2)} km × 2 = ${p.distansiaTotalKm.toStringAsFixed(2)} km'
            : '${p.distansiaKm.toStringAsFixed(2)} km')),
        _lina(t('tarifa'), Text(folin(p.tarifa), style: const TextStyle(fontWeight: FontWeight.w800))),
        if (p.multa > 0)
          _lina(t('multa_kansela'), Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            MultaInfo(p),
            if (p.kanselaHusiTeks.isNotEmpty) Text(p.kanselaHusiTeks, style: TextStyle(fontSize: 12, color: Kor.teksMamar)),
          ])),
        _lina(t('data'), Text(p.data)),
        if (!p.ativu)
          Padding(
            padding: const EdgeInsets.only(top: 10),
            child: OutlinedButton(
              onPressed: () => Navigator.of(context).popUntil((r) => r.isFirst),
              child: Text(t('fila_ba_mapa')),
            ),
          ),
      ]),
    );
  }
}
