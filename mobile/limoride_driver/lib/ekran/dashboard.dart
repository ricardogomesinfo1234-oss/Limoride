import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

import '../gps.dart';
import 'depozitu.dart';
import 'login.dart';
import 'mapa_hotu.dart';
import 'notifikasaun.dart';
import 'pedidu_foun.dart';
import 'troka_password.dart';
import 'viajen.dart';
import '../konstante.dart';

/// Dashboard driver (hanesan dashboard web): foto, bintang, naran, plat, butaun ONLINE, Status Ojek,
/// GPS + mapa boot ho pontu ojek no Pedidu Ativu. Notifikasaun: menu okos. Pedidu foun: ekran tomak + toka.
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
  bool _bloku = false, _setor = false, _muda = false, _pedidufounLoke = false, _chatLoke = false;
  Pedidu? _aktivu;
  List<Pedidu> _pendente = [];
  int _notifFoun = 0; // badge menu okos 'Notifikasaun'
  int? _viajenLoke;
  String? _erro;
  StreamSubscription? _notifKlik, _notifFg;
  StreamSubscription<LatLng>? _gps;
  LatLng? _hau;
  final _mapa = MapController();
  bool _mapaPronto = false, _mapaFokus = false;

  bool get _online => _status == 'aktivu' || _status == 'antar';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _hau = Gps.ikus;
    _gps = Gps.pozisaun.listen((p) {
      if (!mounted) return;
      setState(() => _hau = p);
      if (_mapaPronto && !_mapaFokus) {
        _mapaFokus = true;
        _mapa.move(p, 16);
      }
    });
    _karregaIme();
    _koko();
    _timer = Timer.periodic(Konfig.polling, (_) => _koko());
    // Notifikasaun pedidu foun / chat: koko kedas (la hein segundu 3)
    _notifKlik = Notif.klik.listen(_klikNotif);
    _notifFg = Notif.foreground.listen((_) => _koko());
    final inisial = Notif.inisial; // aplikasaun loke husi klik notifikasaun
    if (inisial != null) {
      Notif.inisial = null;
      WidgetsBinding.instance.addPostFrameCallback((_) => _klikNotif(inisial));
    }
  }

  /// Klik notifikasaun chat = loke chat kedas; seluk (pedidu) = koko pedidu
  Future<void> _klikNotif(Map<String, dynamic> dadus) async {
    final id = int.tryParse('${dadus['pedidu_id'] ?? ''}');
    if (dadus['tipu'] == 'chat' && id != null && mounted) {
      if (ChatEkran.lokeHela == id) return;
      _chatLoke = true; // mapa viajen la bele mosu iha chat nia leten
      await Navigator.push(context, MaterialPageRoute(
          builder: (_) => ChatEkran(pediduId: id, titulu: '${dadus['naran'] ?? t('chat')}', lalais: lalaisDriver)));
      _chatLoke = false;
    }
    _koko();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    _notifKlik?.cancel();
    _notifFg?.cancel();
    _gps?.cancel();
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
        if (!ok && mounted) hatuduMensajem(context, t('lokasaun_la_hetan'), erro: true);
      } else {
        // Offline: pozisaun dala ida atu mapa hatudu ita-nia fatin
        final p = await pozisaunAgora();
        if (p != null && mounted) setState(() => _hau = p);
        if (p != null && _mapaPronto) _mapa.move(p, 16);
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
        _setor = j['modu_selu'] == 'setor';
        _aktivu = aktivu;
        _pendente = pendente;
        _erro = null;
      });
      _karregaNotif();
      // Pedidu foun: ekran tomak toka nada to'o Simu / Rejeita (minutu 2)
      if (pendente.isNotEmpty && !_pedidufounLoke && aktivu == null) {
        _pedidufounLoke = true;
        await Navigator.push(context, MaterialPageRoute(builder: (_) => PediduFounEkran(pedidu: pendente.first)));
        _pedidufounLoke = false;
        _koko();
        return;
      }
      // Viajen la'o (ex: depois Simu ka aplikasaun loke fali): loke mapa viajen dala ida
      if (aktivu != null && _viajenLoke != aktivu.id && !_pedidufounLoke && !_chatLoke) {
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

  DateTime _notifIkus = DateTime.fromMillisecondsSinceEpoch(0);

  /// Badge notifikasaun foun (menu okos): kada segundu 15
  Future<void> _karregaNotif() async {
    if (DateTime.now().difference(_notifIkus).inSeconds < 15) return;
    _notifIkus = DateTime.now();
    try {
      final j = await Api.i.get('driver/notifikasaun/');
      if (mounted) setState(() => _notifFoun = (j['foun_total'] as num?)?.toInt() ?? 0);
    } catch (_) {}
  }

  Future<void> _trokaStatus(String status, {String deskrisaun = ''}) async {
    if (_aktivu != null && status != 'aktivu') {
      hatuduMensajem(context, t('app_remata_uluk', 'Remata viajen uluk molok troka status.'), erro: true);
      return;
    }
    setState(() => _muda = true);
    try {
      if (status == 'aktivu') {
        final ok = await Gps.hahu();
        if (!ok) {
          if (mounted) hatuduMensajem(context, t('lokasaun_la_hetan'), erro: true);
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

  bool _fotoHaruka = false;

  /// Klik foto profile: troka foto (kamera / galeria), kliente haree foto foun
  Future<void> _trokaFoto() async {
    if (_fotoHaruka) return;
    try {
      final dalan = await hiliFoto(context, titulu: t('foto_driver_troka', 'Troka foto'));
      if (dalan == null || !mounted) return;
      setState(() => _fotoHaruka = true);
      await Api.i.postArkivu('driver/foto/', {}, 'foto_driver', dalan);
      if (!mounted) return;
      hatuduMensajem(context, t('foto_driver_ok', 'Foto profile troka ona.'));
      await _karregaIme();
    } catch (e) {
      if (mounted) hatuduMensajem(context, e is ApiErro ? e : t('foto_driver_erro', 'Foto la válidu.'), erro: true);
    } finally {
      if (mounted) setState(() => _fotoHaruka = false);
    }
  }

  /// Status Ojek (hanesan pájina Status iha web): Aktivu / La Aktivu / Moras / Halangan
  Future<void> _statusOjek() async {
    final opsaun = {
      'aktivu': (t('status_aktivu'), Icons.check_circle, Kor.matak),
      'la_aktivu': (t('status_la_aktivu'), Icons.pause_circle, Kor.kinur),
      'moras': (t('status_moras'), Icons.sick, Kor.mean),
      'halangan': (t('status_halangan'), Icons.warning_amber, Kor.laranja),
    };
    final hili = await showModalBottomSheet<String>(
      context: context,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (ctx) => SafeArea(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: Text(t('menu_status'), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
          ),
          ...opsaun.entries.map((e) => ListTile(
                leading: Icon(e.value.$2, color: e.value.$3),
                title: Text(e.value.$1, style: const TextStyle(fontWeight: FontWeight.w600)),
                trailing: _status == e.key ? Icon(Icons.radio_button_checked, color: Kor.navyTeks) : null,
                onTap: () => Navigator.pop(ctx, e.key),
              )),
          const SizedBox(height: 8),
        ]),
      ),
    );
    if (hili == null || hili == _status) return;
    if (hili == 'moras' || hili == 'halangan') {
      final teks = TextEditingController();
      if (!mounted) return;
      final ok = await showDialog<bool>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: Text(opsaun[hili]!.$1),
          content: TextField(
              controller: teks,
              maxLines: 3,
              decoration: InputDecoration(
                  hintText: t('lbl_deskrisaun_halangan'), helperText: t('halangan_bantuan'), helperMaxLines: 3)),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t('fila'))),
            FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(t('rai'))),
          ],
        ),
      );
      if (ok == true) _trokaStatus(hili, deskrisaun: teks.text.trim());
    } else {
      _trokaStatus(hili);
    }
  }

  String? _aksaunHela; // aksaun ne'ebé haruka hela (butaun klik dala ida de'it + hatudu loading)

  Future<void> _aksaun(Pedidu p, String aksaun) async {
    if (_aksaunHela != null) return;
    setState(() => _aksaunHela = aksaun);
    try {
      await Api.i.post('driver/pedidu/${p.id}/$aksaun/');
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    }
    if (mounted) setState(() => _aksaunHela = null);
    _koko();
  }

  static const _loadingKiik = SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2));

  // ---------- UI ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Kor.fundu,
      appBar: AppBar(
        titleSpacing: 0,
        toolbarHeight: 76,      // logo boot liu atu haree klaru
        title: const Row(children: [
          Logo(size: 66),
          SizedBox(width: 10),
          Text('DRIVER', style: TextStyle(color: Kor.laranja, fontWeight: FontWeight.w900, letterSpacing: 1)),
        ]),
        actions: [
          const IndikadorSinyal(),
          const ChatIkonButaun(lalais: lalaisDriver),
          const TrokaLianButaun(),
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
      // Menu okos (footer): menu hotu hanesan ikon + naran (scroll ba karuk/loos)
      bottomNavigationBar: MenuOkos(items: _menu(), ativu: 0),
      body: RefreshIndicator(
        onRefresh: () async {
          _notifIkus = DateTime.fromMillisecondsSinceEpoch(0);
          await _karregaIme();
          await _koko();
        },
        child: ListView(padding: const EdgeInsets.fromLTRB(10, 10, 10, 24), children: [
          if (_erro != null)
            _kaixa(Padding(
                padding: const EdgeInsets.all(12), child: Text(_erro!, style: const TextStyle(color: Kor.mean)))),
          if (_bloku)
            Container(
              margin: const EdgeInsets.only(bottom: 10),
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(color: Kor.mean, borderRadius: BorderRadius.circular(12)),
              child: Text(t(_setor ? 'setor_bloku' : 'api_depozitu_bloku'),
                  style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w700)),
            ),
          _kartaunDriver(),
          const SizedBox(height: 12),
          _kartaunPedidu(),
        ]),
      ),
    );
  }

  Widget _kaixa(Widget child, {String? titulu, IconData? ikon, Widget? okos}) {
    return Container(
      decoration: BoxDecoration(
        color: Kor.kaixa,
        borderRadius: BorderRadius.circular(12),
        boxShadow: const [BoxShadow(color: Colors.black12, blurRadius: 4, offset: Offset(0, 1))],
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        if (titulu != null)
          Container(
            color: Kor.dk(const Color(0xFFE8E9F5), const Color(0xFF23263F)),
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
            child: Row(children: [
              Icon(ikon, color: Kor.navyTeks, size: 20),
              const SizedBox(width: 8),
              Text(titulu, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: Kor.navyNakukun)),
            ]),
          ),
        child,
        if (okos != null) Padding(padding: const EdgeInsets.symmetric(horizontal: 8), child: okos),
      ]),
    );
  }

  /// Kartaun dahuluk (hanesan web): foto, bintang, naran, plat, ONLINE, Status Ojek, GPS, mapa
  Widget _kartaunDriver() {
    final ime = _ime;
    final online = _online;
    final ok = Gps.harukaOk;
    String gpsTeks;
    if (!online) {
      gpsTeks = t('gps_off');
    } else if (ok != null) {
      gpsTeks = '✅ ${t('gps_ok')} '
          '(${ok.hour.toString().padLeft(2, '0')}.${ok.minute.toString().padLeft(2, '0')}.${ok.second.toString().padLeft(2, '0')})';
    } else {
      gpsTeks = Gps.erro ?? t('gps_hein');
    }
    return _kaixa(Padding(
      padding: const EdgeInsets.fromLTRB(14, 16, 14, 14),
      child: Column(children: [
        // Foto + naran iha sorin (la iha okos): poupa fatin
        Row(crossAxisAlignment: CrossAxisAlignment.center, children: [
          // Klik foto = troka foto profile
          GestureDetector(
            onTap: _trokaFoto,
            child: Stack(clipBehavior: Clip.none, children: [
              Container(
                width: 84,
                height: 84,
                decoration: BoxDecoration(
                  border: Border.all(color: Kor.navy, width: 2.5),
                  borderRadius: BorderRadius.circular(10),
                ),
                clipBehavior: Clip.antiAlias,
                child: ime == null || ime.foto.isEmpty
                    ? Icon(Icons.two_wheeler, size: 48, color: Kor.navyTeks)
                    : Image.network(ime.foto,
                        headers: Api.i.headers,
                        fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) => Icon(Icons.person, size: 48, color: Kor.navyTeks)),
              ),
              Positioned(
                right: 0,
                bottom: 0,
                child: Container(
                  width: 30,
                  height: 30,
                  decoration: BoxDecoration(
                      color: Kor.navy, shape: BoxShape.circle, border: Border.all(color: Colors.white, width: 2)),
                  child: _fotoHaruka
                      ? const Padding(
                          padding: EdgeInsets.all(5),
                          child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                      : Icon(Icons.photo_camera,
                          size: 15, color: Colors.white, semanticLabel: t('foto_driver_troka', 'Troka foto')),
                ),
              ),
            ]),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(ime?.naran ?? '...',
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
              if (ime != null) ...[
                const SizedBox(height: 3),
                Row(children: [
                  Bintang(ime.bintang, size: 16),
                  const SizedBox(width: 4),
                  Flexible(
                    child: Text('${ime.viajenTinan} ${t('rankin_viajen')} ${DateTime.now().year}',
                        overflow: TextOverflow.ellipsis, style: TextStyle(color: Kor.teksMamar, fontSize: 13)),
                  ),
                ]),
                const SizedBox(height: 5),
                Wrap(spacing: 8, runSpacing: 4, crossAxisAlignment: WrapCrossAlignment.center, children: [
                  if (ime.plat.isNotEmpty)
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                      decoration: BoxDecoration(color: const Color(0xFF1F2937), borderRadius: BorderRadius.circular(7)),
                      child: Text(ime.plat,
                          style: const TextStyle(
                              color: Colors.white, fontWeight: FontWeight.w800, letterSpacing: 1, fontSize: 13)),
                    ),
                  if (ime.jenis == 'ojek')
                    Row(mainAxisSize: MainAxisSize.min, children: [
                      Icon(ikonKategoria(ime.tipuMotor == 'boot' ? 'ojek_boot' : 'ojek'), size: 18, color: Kor.navyTeks),
                      const SizedBox(width: 4),
                      Text(ime.tipuMotor == 'boot' ? t('motor_boot') : t('motor_kiik'),
                          style: TextStyle(color: Kor.navyTeks, fontWeight: FontWeight.w700, fontSize: 13)),
                    ])
                  else if (ime.jenis == 'taksi')
                    Row(mainAxisSize: MainAxisSize.min, children: [
                      Icon(ikonKategoria('taksi'), size: 17, color: Kor.navyTeks),
                      const SizedBox(width: 4),
                      Text(t('jenis_taksi', 'Kareta'),
                          style: TextStyle(color: Kor.navyTeks, fontWeight: FontWeight.w700, fontSize: 13)),
                    ]),
                ]),
              ],
            ]),
          ),
        ]),
        if (_status == 'moras' || _status == 'halangan')
          Container(
            width: double.infinity,
            margin: const EdgeInsets.only(top: 10),
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: Kor.dk(const Color(0xFFFFF3CD), const Color(0xFF3A2E10)), borderRadius: BorderRadius.circular(8)),
            child: Text('${t('lbl_deskrisaun_halangan')}: ${ime?.deskrisaunHalangan ?? ''}'),
          ),
        const SizedBox(height: 12),
        // ONLINE / OFFLINE (klik = troka) iha sorin butaun "Haruka lokasaun agora"
        Row(children: [
          Expanded(
            child: Tooltip(
              message: online
                  ? t('app_online_info', 'Ita bele simu pedidu. Klik atu para.')
                  : t('app_offline_info', 'Klik atu hahú servisu.'),
              child: GestureDetector(
                onTap: _muda ? null : () => _trokaStatus(online ? 'la_aktivu' : 'aktivu'),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 250),
                  height: 40,
                  decoration: BoxDecoration(
                    color: online ? const Color(0xFF16A34A) : const Color(0xFF6B7280),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
                    Icon(online ? Icons.toggle_on : Icons.toggle_off, color: Colors.white, size: 24),
                    const SizedBox(width: 6),
                    _muda
                        ? const SizedBox(
                            width: 18, height: 18, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                        : Text(online ? 'ONLINE' : 'OFFLINE',
                            style: const TextStyle(
                                color: Colors.white, fontSize: 15, fontWeight: FontWeight.w900, letterSpacing: .5)),
                  ]),
                ),
              ),
            ),
          ),
          if (online) ...[
            const SizedBox(width: 8),
            Expanded(
              child: OutlinedButton.icon(
                style: OutlinedButton.styleFrom(
                    foregroundColor: Kor.matak,
                    side: const BorderSide(color: Kor.matak),
                    minimumSize: const Size(0, 40),
                    padding: const EdgeInsets.symmetric(horizontal: 8)),
                onPressed: () async {
                  final ok = await Gps.harukaAgora();
                  if (mounted) {
                    setState(() {});
                    hatuduMensajem(context, ok ? t('gps_ok') : t('lokasaun_la_hetan'), erro: !ok);
                  }
                },
                icon: const Icon(Icons.near_me, size: 18),
                label: Text(t('gps_haruka_agora'), maxLines: 1, overflow: TextOverflow.ellipsis),
              ),
            ),
          ],
        ]),
        const SizedBox(height: 6),
        Row(children: [
          Icon(Icons.gps_fixed, size: 16, color: Kor.teksMamar),
          const SizedBox(width: 6),
          Expanded(child: Text(gpsTeks, style: TextStyle(color: Kor.teksMamar, fontSize: 13))),
          TextButton.icon(
            onPressed: _muda ? null : _statusOjek,
            style: TextButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 6)),
            icon: Icon(Icons.monitor_heart, color: Kor.navyTeks, size: 18),
            label: Text(t('menu_status'), style: TextStyle(color: Kor.navyTeks, fontSize: 13)),
          ),
        ]),
        const SizedBox(height: 8),
        _mapaDriver(online),
      ]),
    ));
  }

  /// Mapa kiik: pontu ojek (matak kedip bainhira online) + pedidu la'o (fatin kliente / destinu)
  Widget _mapaDriver(bool online) {
    final hau = _hau;
    final p = _aktivu;
    final sentru = hau ?? const LatLng(Konfig.dililat, Konfig.dililng);
    return ClipRRect(
      borderRadius: BorderRadius.circular(10),
      child: SizedBox(
        // Mapa boot: ~55% aas ekran (minimu 360)
        height: (MediaQuery.of(context).size.height * .55).clamp(360.0, 640.0),
        child: Stack(children: [
          FlutterMap(
            mapController: _mapa,
            options: MapOptions(
              initialCenter: sentru,
              initialZoom: hau == null ? 13 : 16,
              interactionOptions: const InteractionOptions(flags: InteractiveFlag.all & ~InteractiveFlag.rotate),
              onMapReady: () {
                _mapaPronto = true;
                if (_hau != null) {
                  _mapaFokus = true;
                  _mapa.move(_hau!, 16);
                }
              },
            ),
            children: [
              const TileMapa(), // Mapa ka Satelite
              const TileNaranSatelite(),
              MarkerLayer(markers: [
                if (p != null) markaDestinu(p.destinu, naran: p.destinuNaran),
                if (p != null && p.status == 'simu') markaKliente(p.foti),
                if (hau != null)
                  Marker(
                    point: hau,
                    width: 90,
                    height: 90,
                    child: Stack(alignment: Alignment.center, children: [
                      if (online)
                        Container(
                          width: 86,
                          height: 86,
                          decoration:
                              BoxDecoration(color: const Color(0xFF16A34A).withOpacity(0.18), shape: BoxShape.circle),
                        ),
                      PontuMapa(
                        kor: online ? const Color(0xFF16A34A) : Kor.kinur,
                        ikon: _ime?.jenis == 'taksi' ? Icons.local_taxi : Icons.two_wheeler,
                        size: 46,
                      ),
                    ]),
                  ),
              ]),
            ],
          ),
          // Troka Mapa / Satelite
          const Positioned(right: 10, top: 10, child: ButaunSatelite()),
          // Butaun zoom (hanesan mapa web)
          Positioned(
            left: 10,
            top: 10,
            child: Container(
              decoration: BoxDecoration(
                color: Kor.kaixa,
                borderRadius: BorderRadius.circular(6),
                border: Border.all(color: Colors.black26),
              ),
              child: Column(children: [
                InkWell(
                  onTap: () => _mapa.move(_mapa.camera.center, _mapa.camera.zoom + 1),
                  child: const SizedBox(width: 38, height: 38, child: Icon(Icons.add)),
                ),
                const SizedBox(width: 38, child: Divider(height: 1)),
                InkWell(
                  onTap: () => _mapa.move(_mapa.camera.center, _mapa.camera.zoom - 1),
                  child: const SizedBox(width: 38, height: 38, child: Icon(Icons.remove)),
                ),
              ]),
            ),
          ),
          Positioned(
            right: 10,
            bottom: 10,
            child: FloatingActionButton.small(
              heroTag: 'hau-driver',
              backgroundColor: Kor.kaixa,
              onPressed: () => hau == null ? null : _mapa.move(hau, 16),
              child: Icon(Icons.my_location, color: Kor.navyTeks),
            ),
          ),
        ]),
      ),
    );
  }

  /// Pedidu ativu (hanesan web): pendente = Simu / Rejeita; simu / kaer = loke mapa viajen
  Widget _kartaunPedidu() {
    final lista = [..._pendente, if (_aktivu != null) _aktivu!];
    return _kaixa(
      lista.isEmpty
          ? Padding(
              padding: const EdgeInsets.all(18),
              child: Text(t('la_iha_pedidu_ativu'), style: TextStyle(color: Kor.teksMamar)),
            )
          : Column(children: lista.map(_lianPedidu).toList()),
      titulu: t('pedidu_ativu'),
      ikon: Icons.directions_car,
    );
  }

  Widget _lianPedidu(Pedidu p) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text(p.klienteNaran, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800))),
          StatusChip(p.status, p.statusTeks),
        ]),
        const SizedBox(height: 4),
        Text('${p.destinuNaran.isEmpty ? '-' : p.destinuNaran} · ${km(p.distansiaTotalKm)} · ${folin(p.tarifa)}',
            style: TextStyle(color: Kor.teksMamar)),
        if (p.patokan.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: Text('${t('patokan', 'Patokan')}: ${p.patokan}', style: const TextStyle(fontWeight: FontWeight.w700)),
          ),
        if (p.toO)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: Text('✓ ${t('driver_to_o_titulu')} · ${t('driver_to_o_foti')}',
                style: const TextStyle(color: Kor.matak, fontWeight: FontWeight.w600)),
          ),
        if (p.multaHein > 0)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: Text('${t('multa_driver_kartaun')} ${folin(p.multaHein)}',
                style: const TextStyle(color: Kor.mean, fontWeight: FontWeight.w600)),
          ),
        const SizedBox(height: 8),
        Wrap(spacing: 8, runSpacing: 6, children: [
          if (p.status == 'pendente') ...[
            FilledButton.icon(
              style: FilledButton.styleFrom(backgroundColor: Kor.matak),
              onPressed: _aksaunHela != null ? null : () => _aksaun(p, 'simu'),
              icon: _aksaunHela == 'simu' ? _loadingKiik : const Icon(Icons.thumb_up, size: 18),
              label: Text('OK - ${t('simu')}'),
            ),
            OutlinedButton(
              style: OutlinedButton.styleFrom(
                  foregroundColor: Kor.mean, side: const BorderSide(color: Kor.mean), minimumSize: const Size(0, 40)),
              onPressed: _aksaunHela != null ? null : () => _aksaun(p, 'rejeita'),
              child: _aksaunHela == 'rejeita' ? _loadingKiik : Text(t('rejeita')),
            ),
          ] else
            FilledButton.icon(
              onPressed: () async {
                _viajenLoke = p.id;
                await Navigator.push(context, MaterialPageRoute(builder: (_) => ViajenEkran(pediduId: p.id)));
                _koko();
              },
              icon: const Icon(Icons.map, size: 18),
              label: Text(t('app_haree_rota', 'Haree rota iha mapa')),
            ),
          if (p.klienteTelefone.isNotEmpty)
            IconButton.filled(
              style: IconButton.styleFrom(backgroundColor: Kor.matak),
              onPressed: () => telefone(context, p.klienteTelefone),
              icon: const Icon(Icons.call, color: Colors.white),
            ),
        ]),
      ]),
    );
  }


  /// Item menu okos. Pájina ne'ebé loke husi menu hetan menu okos hanesan (la lakon).
  List<MenuOkosItem> _menu() => [
        MenuOkosItem(Icons.dashboard, t('menu_dashboard'), _baDashboard),
        MenuOkosItem(Icons.groups, t('mapa_driver_hotu', 'Mapa Driver'), () => _baMenu(1, const MapaHotuEkran())),
        MenuOkosItem(Icons.notifications, t('notifikasaun'), () async {
          await _baMenu(2, const NotifikasaunEkran());
          _notifIkus = DateTime.fromMillisecondsSinceEpoch(0);
          _karregaNotif();
        }, _notifFoun),
        MenuOkosItem(Icons.history, t('menu_pedidu'), () => _baMenu(3, _istoria())),
        MenuOkosItem(Icons.account_balance_wallet, t('app_depozitu', 'Depozitu'), () => _baMenu(4, const DepozituEkran())),
        MenuOkosItem(Icons.forum, t('chat'), () => _baMenu(5, const ChatListaEkran(lalais: lalaisDriver))),
        MenuOkosItem(Icons.music_note, t('menu_nada'), () => _baMenu(6, const NadaEkran())),
        MenuOkosItem(Icons.monitor_heart, t('menu_status'), _statusOjek),
        MenuOkosItem(Icons.lock, t('troka_password'), () => _baMenu(8, const TrokaPasswordEkran())),
        // Premiu (bintang): mosu de'it se admin ativa (ime.koin_ativu); iha okos liu atu menu seluk nia numeru la muda
        if (_ime?.koinAtivu == true) MenuOkosItem(Icons.card_giftcard, t('menu_koin'), () => _baMenu(9, const KoinEkran())),
        // Komentáriu / keixa: numeru tuir menu Premiu (opsionál) iha leten
        MenuOkosItem(Icons.rate_review, t('menu_komentariu'),
            () => _baMenu(_ime?.koinAtivu == true ? 10 : 9, const KomentariuEkran())),
        MenuOkosItem(Icons.logout, t('menu_sai'), _sai),
      ];

  /// Loke pájina husi menu okos (menu hatudu nafatin iha okos, item [ativu] hili)
  Future<void> _baMenu(int ativu, Widget ekran) =>
      lokeHusiMenu(context, ModalRoute.of(context), ekran, MenuOkos(items: _menu(), ativu: ativu));

  /// Item Dashboard: taka pájina menu ne'ebé loke hela, fila ba dashboard
  void _baDashboard() {
    final rota = ModalRoute.of(context);
    if (rota != null) Navigator.of(context).popUntil((r) => r == rota);
  }

  Widget _istoria() => IstoriaEkran(
        driver: true,
        onLoke: (ctx, p) =>
            p.ativu ? Navigator.push(ctx, MaterialPageRoute(builder: (_) => ViajenEkran(pediduId: p.id))) : null,
      );

  /// Sai (logout) husi menu okos: para GPS no status la aktivu uluk
  Future<void> _sai() async {
    if (_online) await _trokaStatus('la_aktivu');
    await Gps.para();
    await Notif.logout();
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const LoginEkran()), (_) => false);
  }
}
