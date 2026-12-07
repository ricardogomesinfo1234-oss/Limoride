import 'dart:async';

import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import '../gps.dart';
import 'depozitu.dart';
import 'login.dart';
import 'pedidu_foun.dart';
import 'troka_password.dart';
import 'viajen.dart';

/// Dashboard driver: Online/Offline (GPS), pedidu foun (ekran tomak + toka), viajen la'o, saldo depozitu.
class DashboardEkran extends StatefulWidget {
  const DashboardEkran({super.key});

  @override
  State<DashboardEkran> createState() => _DashboardEkranState();
}

class _DashboardEkranState extends State<DashboardEkran> with WidgetsBindingObserver {
  Ime? _ime;
  Timer? _timer;
  String _status = 'la_aktivu';
  double? _saldo;
  bool _bloku = false, _muda = false, _pedidufounLoke = false;
  Pedidu? _aktivu;
  int? _viajenLoke;
  int _chatFoun = 0;
  String? _erro;
  StreamSubscription? _notifKlik, _notifFg;

  bool get _online => _status == 'aktivu' || _status == 'antar';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _karregaIme();
    _koko();
    _timer = Timer.periodic(Konfig.polling, (_) => _koko());
    // Notifikasaun pedidu foun / chat: koko kedas (la hein segundu 3)
    _notifKlik = Notif.klik.listen((_) => _koko());
    _notifFg = Notif.foreground.listen((_) => _koko());
    if (Notif.inisial != null) _koko();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    _notifKlik?.cancel();
    _notifFg?.cancel();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) _koko(); // fila husi background: haree kedas pedidu foun
  }

  Future<void> _karregaIme() async {
    try {
      final ime = Ime.fromJson(await Api.i.get('ime/'));
      if (!mounted) return;
      if (ime.trokaPassword) {
        Navigator.of(context).pushAndRemoveUntil(
            MaterialPageRoute(builder: (_) => const TrokaPasswordEkran(obrigatoriu: true)), (_) => false);
        return;
      }
      setState(() {
        _ime = ime;
        _status = ime.status;
        _saldo = ime.saldo;
        _bloku = ime.bloku;
      });
      if (_online) {
        final ok = await Gps.hahu();
        if (!ok && mounted) hatuduMensajem(context, 'Loke GPS no fó izin lokasaun atu kliente haree ita.', erro: true);
      }
    } catch (e) {
      if (mounted) setState(() => _erro = e.toString());
    }
  }

  Future<void> _koko() async {
    try {
      final j = await Api.i.get('driver/pedidu/');
      if (!mounted) return;
      final pendente = (j['pendente'] as List).map((p) => Pedidu.fromJson((p as Map).cast())).toList();
      final aktivu = j['aktivu'] == null ? null : Pedidu.fromJson((j['aktivu'] as Map).cast());
      setState(() {
        _status = j['status'] as String? ?? _status;
        _saldo = (j['saldo'] as num?)?.toDouble();
        _bloku = j['bloku'] == true;
        _aktivu = aktivu;
        _chatFoun = (j['chat_foun'] as num?)?.toInt() ?? 0;
        _erro = null;
      });
      // Pedidu foun: ekran tomak toka nada to'o Simu / Rejeita (minutu 2)
      if (pendente.isNotEmpty && !_pedidufounLoke && aktivu == null) {
        _pedidufounLoke = true;
        await Navigator.push(context, MaterialPageRoute(builder: (_) => PediduFounEkran(pedidu: pendente.first)));
        _pedidufounLoke = false;
        _koko();
        return;
      }
      // Viajen la'o (ex: aplikasaun loke fali): loke mapa viajen dala ida
      if (aktivu != null && _viajenLoke != aktivu.id && !_pedidufounLoke) {
        _viajenLoke = aktivu.id;
        await Navigator.push(context, MaterialPageRoute(builder: (_) => ViajenEkran(pediduId: aktivu.id)));
        _koko();
      }
    } on ApiErro catch (e) {
      if (!mounted) return;
      if (e.kodigu == 'troka_password') {
        Navigator.of(context).pushAndRemoveUntil(
            MaterialPageRoute(builder: (_) => const TrokaPasswordEkran(obrigatoriu: true)), (_) => false);
      } else {
        setState(() => _erro = e.mensajem);
      }
    }
  }

  Future<void> _trokaStatus(String status, {String deskrisaun = ''}) async {
    if (_aktivu != null && status != 'aktivu') {
      hatuduMensajem(context, 'Remata viajen uluk molok troka status.', erro: true);
      return;
    }
    setState(() => _muda = true);
    try {
      if (status == 'aktivu') {
        final ok = await Gps.hahu();
        if (!ok) {
          if (mounted) hatuduMensajem(context, 'Loke GPS no fó izin lokasaun atu bele Online.', erro: true);
          return;
        }
      }
      final j = await Api.i.post('driver/status/', {'status': status, 'deskrisaun_halangan': deskrisaun});
      if (status != 'aktivu') await Gps.para();
      if (mounted) setState(() => _status = j['status'] as String);
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _muda = false);
    }
  }

  Future<void> _statusSeluk(String status, String naran) async {
    final teks = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(naran),
        content: TextField(controller: teks, maxLines: 3, decoration: const InputDecoration(hintText: 'Deskrisaun')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Fila')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Rai')),
        ],
      ),
    );
    if (ok == true) _trokaStatus(status, deskrisaun: teks.text.trim());
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('LIMORIDE Driver'),
        actions: [
          if (_saldo != null)
            Padding(
              padding: const EdgeInsets.only(right: 10),
              child: ActionChip(
                avatar: const Icon(Icons.account_balance_wallet, size: 18),
                label: Text(folin(_saldo!)),
                backgroundColor: _bloku ? Kor.mean.withOpacity(0.2) : Kor.laranjaKlaru,
                onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const DepozituEkran())),
              ),
            ),
        ],
      ),
      drawer: _menu(),
      body: RefreshIndicator(
        onRefresh: () async {
          await _karregaIme();
          await _koko();
        },
        child: ListView(padding: const EdgeInsets.all(14), children: [
          if (_erro != null)
            Card(color: Colors.red.shade50, child: Padding(padding: const EdgeInsets.all(12), child: Text(_erro!))),
          if (_bloku)
            Card(
              color: Kor.mean,
              child: const Padding(
                padding: EdgeInsets.all(14),
                child: Text('Depozitu hotu ona. Hatama depozitu iha admin LIMORIDE atu bele simu pedidu.',
                    style: TextStyle(color: Colors.white, fontWeight: FontWeight.w700)),
              ),
            ),
          _kartaunOnline(),
          const SizedBox(height: 10),
          Row(children: [
            Expanded(
              child: OutlinedButton.icon(
                onPressed: _muda ? null : () => _statusSeluk('moras', 'Moras'),
                icon: const Icon(Icons.sick),
                label: const Text('Moras'),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: OutlinedButton.icon(
                onPressed: _muda ? null : () => _statusSeluk('halangan', 'Iha halangan'),
                icon: const Icon(Icons.warning_amber),
                label: const Text('Halangan'),
              ),
            ),
          ]),
          const SizedBox(height: 12),
          if (_aktivu != null) _kartaunViajen(_aktivu!),
          if (_ime != null) _kartaunRankin(_ime!),
          const SizedBox(height: 10),
          const Text(
            'Online: kliente haree ita iha mapa no bele bokin. Pedidu foun toka nada maske aplikasaun taka. '
            'Simu iha minutu 2; la simu = pedidu pasa ba driver seluk.',
            style: TextStyle(color: Colors.black54, fontSize: 13),
          ),
        ]),
      ),
    );
  }

  Widget _kartaunOnline() {
    final online = _online;
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: online ? [Kor.matak, const Color(0xFF34C47C)] : [Kor.kinur, const Color(0xFF9CA3AF)],
        ),
        borderRadius: BorderRadius.circular(20),
        boxShadow: const [BoxShadow(color: Colors.black26, blurRadius: 8, offset: Offset(0, 3))],
      ),
      child: Row(children: [
        Icon(online ? Icons.wifi_tethering : Icons.wifi_tethering_off, color: Colors.white, size: 42),
        const SizedBox(width: 14),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(online ? 'ONLINE' : _statusTeks(),
                style: const TextStyle(color: Colors.white, fontSize: 24, fontWeight: FontWeight.w900)),
            Text(online ? 'Simu pedidu · GPS haruka hela' : 'La simu pedidu',
                style: const TextStyle(color: Colors.white)),
          ]),
        ),
        Transform.scale(
          scale: 1.3,
          child: Switch(
            value: online,
            activeColor: Colors.white,
            activeTrackColor: Colors.white38,
            onChanged: _muda ? null : (v) => _trokaStatus(v ? 'aktivu' : 'la_aktivu'),
          ),
        ),
      ]),
    );
  }

  String _statusTeks() {
    switch (_status) {
      case 'moras':
        return 'MORAS';
      case 'halangan':
        return 'HALANGAN';
      default:
        return 'OFFLINE';
    }
  }

  Widget _kartaunViajen(Pedidu p) {
    return Card(
      color: Kor.navy,
      child: ListTile(
        contentPadding: const EdgeInsets.all(14),
        leading: const Icon(Icons.navigation, color: Kor.laranja, size: 36),
        title: Text(p.status == 'simu' ? 'Ba foti ${p.klienteNaran}' : 'Ba ${p.destinuNaran}',
            style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800)),
        subtitle: Text('${km(p.distansiaTotalKm)} · ${folin(p.tarifa)}', style: const TextStyle(color: Colors.white70)),
        trailing: Badge(
          isLabelVisible: _chatFoun > 0,
          label: Text('$_chatFoun'),
          child: const Icon(Icons.chevron_right, color: Colors.white),
        ),
        onTap: () async {
          _viajenLoke = p.id;
          await Navigator.push(context, MaterialPageRoute(builder: (_) => ViajenEkran(pediduId: p.id)));
          _koko();
        },
      ),
    );
  }

  Widget _kartaunRankin(Ime ime) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(children: [
          FotoRede(ime.foto, size: 58, ikon: ime.jenis == 'taksi' ? Icons.local_taxi : Icons.two_wheeler),
          const SizedBox(width: 14),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(ime.naran, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
              Text(ime.plat, style: const TextStyle(color: Colors.black54)),
              const SizedBox(height: 4),
              Row(children: [
                Bintang(ime.bintang),
                const SizedBox(width: 6),
                Text('${ime.viajenTinan} viajen', style: const TextStyle(fontSize: 12.5)),
              ]),
            ]),
          ),
        ]),
      ),
    );
  }

  Widget _menu() {
    return Drawer(
      child: ListView(padding: EdgeInsets.zero, children: [
        DrawerHeader(
          decoration: const BoxDecoration(color: Kor.navy),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Logo(size: 54),
            const SizedBox(height: 10),
            Text(_ime?.naran ?? 'LIMORIDE Driver',
                style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.w700)),
            if (_ime != null) Bintang(_ime!.bintang, size: 15),
          ]),
        ),
        ListTile(
          leading: const Icon(Icons.history),
          title: const Text('Istória viajen'),
          onTap: () {
            Navigator.pop(context);
            Navigator.push(context, MaterialPageRoute(
              builder: (_) => IstoriaEkran(
                driver: true,
                onLoke: (ctx, p) => p.ativu
                    ? Navigator.push(ctx, MaterialPageRoute(builder: (_) => ViajenEkran(pediduId: p.id)))
                    : null,
              ),
            ));
          },
        ),
        ListTile(
          leading: const Icon(Icons.account_balance_wallet),
          title: const Text('Depozitu'),
          onTap: () {
            Navigator.pop(context);
            Navigator.push(context, MaterialPageRoute(builder: (_) => const DepozituEkran()));
          },
        ),
        ListTile(
          leading: const Icon(Icons.lock),
          title: const Text('Troka password'),
          onTap: () {
            Navigator.pop(context);
            Navigator.push(context, MaterialPageRoute(builder: (_) => const TrokaPasswordEkran()));
          },
        ),
        ListTile(
          leading: const Icon(Icons.logout, color: Kor.mean),
          title: const Text('Sai'),
          onTap: () async {
            if (_online) await _trokaStatus('la_aktivu');
            await Gps.para();
            await Notif.logout();
            if (!mounted) return;
            Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const LoginEkran()), (_) => false);
          },
        ),
      ]),
    );
  }
}
