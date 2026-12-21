import 'dart:async';

import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

/// Pedidu foun: ekran tomak, toka nada (hanesan telefone) to'o driver Simu / Rejeita.
/// Minutu 2 de'it: liu tempu = sistema pasa pedidu ba driver besik seluk.
class PediduFounEkran extends StatefulWidget {
  final Pedidu pedidu;
  const PediduFounEkran({super.key, required this.pedidu});

  @override
  State<PediduFounEkran> createState() => _PediduFounEkranState();
}

class _PediduFounEkranState extends State<PediduFounEkran> {
  late int _resta = widget.pedidu.resta ?? 120;
  late final int _total = _resta < 1 ? 120 : _resta;
  Timer? _relojiu, _koko;
  bool _hein = false, _takaOna = false;

  Pedidu get p => widget.pedidu;

  @override
  void initState() {
    super.initState();
    Nada.tokaLoop();
    _relojiu = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!mounted) return;
      setState(() => _resta--);
      if (_resta <= 0) _taka(t('app_liu_tempu', 'Liu tempu: pedidu pasa ba driver seluk.'));
    });
    // Kliente kansela ka pedidu muda: para toka
    _koko = Timer.periodic(Konfig.polling, (_) async {
      try {
        final atual = Pedidu.fromJson(await Api.i.get('pedidu/${p.id}/'));
        if (atual.status != 'pendente') {
          _taka(atual.status == 'kansela' ? t('notif_pedidu_kansela_kliente') : t('pedidu_${atual.status}'));
        }
      } catch (_) {}
    });
  }

  @override
  void dispose() {
    _relojiu?.cancel();
    _koko?.cancel();
    Nada.para();
    super.dispose();
  }

  void _taka(String mensajem) {
    if (_takaOna) return; // taka dala ida de'it (relójiu no polling bele bolu hamutuk)
    _takaOna = true;
    _relojiu?.cancel();
    _koko?.cancel();
    Nada.para();
    if (!mounted) return;
    hatuduMensajem(context, mensajem);
    Navigator.pop(context);
  }

  Future<void> _simu() async {
    setState(() => _hein = true);
    await Nada.para();
    try {
      await Api.i.post('driver/pedidu/${p.id}/simu/');
      _relojiu?.cancel();
      _koko?.cancel();
      if (!mounted) return;
      _takaOna = true;
      Navigator.pop(context, true); // dashboard loke mapa viajen (dala ida de'it)
    } catch (e) {
      if (!mounted) return;
      setState(() => _hein = false);
      hatuduMensajem(context, e, erro: true);
      if (e is ApiErro && e.status == 409) _taka(e.mensajem);
    }
  }

  Future<void> _rejeita() async {
    setState(() => _hein = true);
    await Nada.para();
    try {
      await Api.i.post('driver/pedidu/${p.id}/rejeita/');
    } catch (_) {}
    _taka(t('pedidu_rejeita'));
  }

  Future<void> _halangan() async {
    await Nada.para();
    if (!mounted) return;
    final ok = await kanselaPedidu(context, p.id, titulu: t('butaun_halangan'));
    if (ok) {
      _taka(t('kansela_ok'));
    } else if (mounted && !_takaOna) {
      Nada.tokaLoop(); // fila toka bainhira la kansela
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Kor.navy,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            const SizedBox(height: 10),
            Row(children: [
              const Icon(Icons.notifications_active, color: Kor.laranja, size: 34),
              const SizedBox(width: 10),
              Expanded(
                child: Text(t('pedidu_foun_alerta'), style: const TextStyle(color: Colors.white, fontSize: 24, fontWeight: FontWeight.w900)),
              ),
              SizedBox(
                width: 64,
                height: 64,
                child: Stack(alignment: Alignment.center, children: [
                  CircularProgressIndicator(
                    value: (_resta / _total).clamp(0, 1).toDouble(),
                    strokeWidth: 6,
                    color: _resta <= 30 ? Kor.mean : Kor.laranja,
                    backgroundColor: Colors.white24,
                  ),
                  Text(minutuSegundu(_resta), style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800)),
                ]),
              ),
            ]),
            const SizedBox(height: 24),
            Container(
              padding: const EdgeInsets.all(18),
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(22)),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Row(children: [
                  const CircleAvatar(backgroundColor: Kor.azul, child: Icon(Icons.person, color: Colors.white)),
                  const SizedBox(width: 12),
                  Expanded(child: Text(p.klienteNaran, style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w800))),
                ]),
                const Divider(height: 26),
                _lina(Icons.my_location, t('ba_kliente_km'), km(p.baKlienteKm)),
                _lina(Icons.flag, t('destinu'), p.destinuNaran.isEmpty ? '-' : p.destinuNaran),
                if (p.patokan.isNotEmpty) _lina(Icons.signpost, t('patokan', 'Patokan'), p.patokan),
                _lina(Icons.route, t('viajen_km'), '${km(p.distansiaTotalKm)} (${p.tipuViajenTeks})'),
                if (p.multaHein > 0)
                  Padding(
                    padding: const EdgeInsets.only(top: 6),
                    child: Text('${t('multa_driver_kartaun')} ${folin(p.multaHein)}',
                        style: const TextStyle(color: Kor.mean, fontWeight: FontWeight.w600)),
                  ),
                const SizedBox(height: 10),
                Center(
                  child: Text(folin(p.tarifa),
                      style: const TextStyle(fontSize: 40, fontWeight: FontWeight.w900, color: Kor.navy)),
                ),
              ]),
            ),
            const Spacer(),
            SizedBox(
              height: 64,
              child: ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: Kor.matak,
                  textStyle: const TextStyle(fontSize: 22, fontWeight: FontWeight.w900),
                ),
                onPressed: _hein ? null : _simu,
                icon: const Icon(Icons.check_circle, size: 30),
                label: Text(t('simu').toUpperCase()),
              ),
            ),
            const SizedBox(height: 12),
            Row(children: [
              Expanded(
                child: OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(foregroundColor: Colors.white, side: const BorderSide(color: Colors.white54)),
                  onPressed: _hein ? null : _rejeita,
                  icon: const Icon(Icons.close),
                  label: Text(t('rejeita')),
                ),
              ),
              const SizedBox(width: 10),
              // Halangan (hanesan web): kansela ho razaun -> kliente simu notifikasaun kedas
              Expanded(
                child: OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(foregroundColor: Kor.laranjaKlaru, side: const BorderSide(color: Kor.laranja)),
                  onPressed: _hein ? null : _halangan,
                  icon: const Icon(Icons.warning_amber),
                  label: Text(t('butaun_halangan')),
                ),
              ),
            ]),
          ]),
        ),
      ),
    );
  }

  Widget _lina(IconData ikon, String label, String valor) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 5),
        child: Row(children: [
          Icon(ikon, color: Kor.navy, size: 22),
          const SizedBox(width: 10),
          Text('$label: ', style: const TextStyle(color: Colors.black54, fontSize: 15)),
          Expanded(child: Text(valor, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700))),
        ]),
      );
}
