import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

import '../fatin.dart';
import '../konstante.dart';
import 'pedidu.dart';
import 'perfil.dart';
import 'tama.dart';

/// Driver husi API 'kliente/driver/hotu/' (hanesan mapa web): ho estadu / status pedidu / bele bokin
class DriverHotu {
  final DriverMapa d;
  final String estadu, warna, statusTeks, helaFatin;
  final String? statusPedidu;
  final bool bele, online;

  DriverHotu.fromJson(Map<String, dynamic> j)
      : d = DriverMapa.fromJson(j),
        estadu = '${j['estadu'] ?? ''}',
        warna = '${j['warna'] ?? '#22c55e'}',
        statusTeks = '${j['status_teks'] ?? ''}',
        helaFatin = '${j['hela_fatin'] ?? ''}',
        statusPedidu = j['status_pedidu'] as String?,
        bele = j['bele'] == true,
        online = j['online'] == true;
}

/// Kór lenda mapa (hanesan _lenda_mapa.html web)
const _lenda = [
  ('bele_bokin', Color(0xFF22C55E)),
  ('estadu_order', Color(0xFFFACC15)),
  ('status_la_aktivu', Color(0xFF9CA3AF)),
  ('status_moras', Color(0xFFEF4444)),
  ('status_halangan', Color(0xFFF97316)),
  ('lokasaun_hau', Color(0xFF2563EB)),
];

/// Ekran prinsipál kliente (hanesan pájina Mapa Ojek web): mapa, guia 1-2-3, buka / tandai / hamoos destinu,
/// Driver Besik, Buka Otomátiku, lista ojek besik, lista status driver, lenda, bokin motor no kareta.
class MapaEkran extends StatefulWidget {
  const MapaEkran({super.key});

  @override
  State<MapaEkran> createState() => _MapaEkranState();
}

class _MapaEkranState extends State<MapaEkran> {
  final _mapa = MapController();
  bool _mapaPronto = false;
  LatLng? _hau;
  StreamSubscription<LatLng>? _gps;
  Timer? _timer;
  List<DriverHotu> _hotu = [];
  String _jenis = 'ojek';
  DriverMapa? _hili;
  int? _karetaHili;
  String _tipuHili = 'ba_deit';
  LatLng? _destinu;
  String _destinuNaran = '';
  final _rotaDestinu = RotaCache(), _rotaOjek = RotaCache();
  Ime? _ime;
  final _buka = TextEditingController();
  List<Fatin> _rezultadu = [];
  Timer? _bukaTimer;

  /// Driver bele bokin agora (online, aktivu, la iha order) tuir jenis hili; besik liu uluk
  List<DriverMapa> get _disponivel =>
      _hotu.where((h) => h.bele && h.d.kategoria == _jenis && h.d.pozisaun != null).map((h) => h.d).toList();

  @override
  void initState() {
    super.initState();
    _hahu();
  }

  @override
  void dispose() {
    _timer?.cancel();
    _gps?.cancel();
    _bukaTimer?.cancel();
    _buka.dispose();
    super.dispose();
  }

  Future<void> _hahu() async {
    try {
      final j = await Api.i.get('pedidu/');
      final ativu = (j['pedidu'] as List).map((p) => Pedidu.fromJson((p as Map).cast())).where((p) => p.ativu);
      if (ativu.isNotEmpty && mounted) {
        await Navigator.push(context, MaterialPageRoute(builder: (_) => PediduEkran(pediduId: ativu.first.id)));
      }
    } catch (_) {}
    _karregaIme();
    final p = await pozisaunAgora();
    if (!mounted) return;
    if (p == null) {
      hatuduMensajem(context, t('lokasaun_la_hetan'), erro: true);
    } else {
      setState(() => _hau = p);
      if (_mapaPronto) _mapa.move(p, 15);
      _gps = pozisaunLive().listen((p) {
        if (mounted) setState(() => _hau = p);
      });
    }
    _atualizaDriver();
    _timer = Timer.periodic(Konfig.pollingMapa, (_) => _atualizaDriver());
  }

  void _karregaIme() {
    Api.i.get('ime/').then((j) {
      if (mounted) setState(() => _ime = Ime.fromJson(j));
    }).catchError((_) {});
  }

  Future<void> _atualizaDriver() async {
    final hau = _hau ?? const LatLng(Konfig.dililat, Konfig.dililng);
    try {
      final j = await Api.i.get('kliente/driver/hotu/', query: {'lat': '${hau.latitude}', 'lng': '${hau.longitude}'});
      final lista = (j['driver'] as List).map((d) => DriverHotu.fromJson((d as Map).cast())).toList();
      if (!mounted) return;
      setState(() => _hotu = lista);
      final hili = _hili;
      if (hili != null) {
        final atual = lista.where((h) => h.d.id == hili.id && h.bele);
        if (atual.isEmpty) {
          setState(() => _hili = null);
          _rotaOjek.hamoos();
          hatuduMensajem(context, t('driver_la_disponivel'), erro: true);
        } else {
          _hili = atual.first.d;
          if (_hili!.pozisaun != null && _hau != null) {
            final r = await _rotaOjek.atualiza(_hili!.pozisaun!, _hau!);
            if (r != null && mounted) setState(() {});
          }
        }
      }
      // Buka otomátiku la loke rasik: kliente tenke klik butaun "Buka Otomátiku" mak foin deteta
    } catch (_) {}
  }

  // ---------- Hili driver ----------

  Future<void> _bukaOtomatiku() async {
    if (_hau == null) {
      hatuduMensajem(context, t('hein_lokasaun'), erro: true);
      return;
    }
    final lista = _disponivel;
    if (lista.isEmpty) {
      hatuduMensajem(context, t('la_iha_driver_besik'), erro: true);
      return;
    }
    Nada.tokaDalaIda();
    var idx = 0;
    final hili = await showDialog<DriverMapa>(
      context: context,
      builder: (ctx) => StatefulBuilder(builder: (ctx, setS) {
        final d = lista[idx];
        final minutu = math.max(1, ((d.km ?? 0) / 25 * 60).round());
        return AlertDialog(
          titlePadding: EdgeInsets.zero,
          title: Container(
            padding: const EdgeInsets.all(16),
            decoration:
                const BoxDecoration(color: Kor.matak, borderRadius: BorderRadius.vertical(top: Radius.circular(28))),
            child: Row(children: [
              const Icon(Icons.bolt, color: Colors.white),
              const SizedBox(width: 8),
              Expanded(
                  child: Text(t('otomatiku_hetan'),
                      style: const TextStyle(color: Colors.white, fontSize: 17, fontWeight: FontWeight.w800))),
            ]),
          ),
          content: Column(mainAxisSize: MainAxisSize.min, children: [
            FotoRede(d.foto, size: 96, ikon: d.taksi ? Icons.local_taxi : Icons.two_wheeler, kor: Kor.matak),
            const SizedBox(height: 10),
            Text(d.naran, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
            Text('${d.veikulu} · ${d.plat}', style: const TextStyle(color: Colors.black54)),
            if (!d.taksi) Padding(padding: const EdgeInsets.only(top: 4), child: _labelMotor(d)),
            const SizedBox(height: 6),
            Bintang(d.bintang, size: 18),
            const SizedBox(height: 12),
            Wrap(spacing: 8, children: [
              Chip(avatar: const Icon(Icons.route, size: 18), label: Text(km(d.km))),
              Chip(avatar: const Icon(Icons.schedule, size: 18), label: Text('${t('otomatiku_minutu')} $minutu min')),
            ]),
            const SizedBox(height: 6),
            Text(t('otomatiku_info'),
                textAlign: TextAlign.center, style: const TextStyle(color: Colors.black54, fontSize: 13)),
          ]),
          actions: [
            if (lista.length > 1)
              TextButton.icon(
                icon: const Icon(Icons.refresh),
                label: Text(t('otomatiku_seluk')),
                onPressed: () {
                  Nada.tokaDalaIda();
                  setS(() => idx = (idx + 1) % lista.length);
                },
              ),
            FilledButton.icon(
              style: FilledButton.styleFrom(backgroundColor: Kor.matak),
              icon: const Icon(Icons.place),
              label: Text(t('otomatiku_hili')),
              onPressed: () => Navigator.pop(ctx, d),
            ),
          ],
        );
      }),
    );
    if (hili != null) _hiliDriver(hili);
  }

  void _listaBesik() {
    final lista = _disponivel;
    if (lista.isEmpty) {
      hatuduMensajem(context, t('la_iha_driver_besik'), erro: true);
      return;
    }
    showModalBottomSheet(
      context: context,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (ctx) => SafeArea(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Padding(
            padding: const EdgeInsets.all(14),
            child: Text(t('driver_besik'), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
          ),
          ...lista.take(5).map((d) => ListTile(
                leading: FotoRede(d.foto, size: 46, ikon: d.taksi ? Icons.local_taxi : Icons.two_wheeler),
                title: Row(children: [
                  Flexible(
                      child: Text(d.naran,
                          overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700))),
                  const SizedBox(width: 6),
                  Bintang(d.bintang, size: 13),
                ]),
                subtitle: Text('${d.plat} · ${km(d.km)}'),
                trailing: FilledButton(
                  onPressed: () {
                    Navigator.pop(ctx);
                    _hiliDriver(d);
                  },
                  child: Text(d.taksi ? t('hili_kareta_besik') : t('bokin')),
                ),
              )),
          const SizedBox(height: 8),
        ]),
      ),
    );
  }

  Future<void> _hiliDriver(DriverMapa d, {int? kareta, String? tipu}) async {
    setState(() {
      _hili = d;
      _karetaHili = kareta ?? (d.kareta.isNotEmpty ? d.kareta.first.numero : null);
      if (tipu != null) _tipuHili = tipu;
    });
    if (d.pozisaun != null && _hau != null) {
      await _rotaOjek.atualiza(d.pozisaun!, _hau!);
      if (!mounted) return;
      setState(() {});
      fitPontu(_mapa, [d.pozisaun!, _hau!, if (_destinu != null) _destinu!]);
    }
    if (_destinu == null) {
      if (mounted) hatuduMensajem(context, t('bokin_tandai_dahuluk'));
    } else {
      _konfirma();
    }
  }

  /// Detalle driver (hanesan pájina Detalle Ojek web): foto, naran, veikulu, bintang, distansia, kareta, Bokin
  void _detalle(DriverHotu h) {
    final d = h.d;
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (ctx) => DraggableScrollableSheet(
        expand: false,
        initialChildSize: d.taksi ? 0.75 : 0.5,
        maxChildSize: 0.92,
        builder: (ctx, scroll) => ListView(controller: scroll, padding: const EdgeInsets.all(18), children: [
          Text(t('detail_ojek'), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
          const SizedBox(height: 12),
          Row(children: [
            FotoRede(d.foto, size: 72, ikon: d.taksi ? Icons.local_taxi : Icons.two_wheeler),
            const SizedBox(width: 14),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(d.naran, style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w800)),
                Text('${d.veikulu} · ${d.plat}', style: const TextStyle(color: Colors.black54)),
                Bintang(d.bintang),
              ]),
            ),
          ]),
          const SizedBox(height: 10),
          _status(h),
          if (h.helaFatin.isNotEmpty) Text('${t('lbl_hela_fatin')}: ${h.helaFatin}'),
          if (d.km != null) Text('${t('distansia')}: ${km(d.km)}'),
          const SizedBox(height: 12),
          if (!h.bele)
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(color: const Color(0xFFFFF3CD), borderRadius: BorderRadius.circular(8)),
              child: Text(t('driver_la_disponivel')),
            )
          else if (d.taksi)
            ..._kartaunKareta(d, fecha: () => Navigator.pop(ctx))
          else
            ElevatedButton.icon(
              icon: const Icon(Icons.two_wheeler),
              label: Text(t('bokin')),
              onPressed: () {
                Navigator.pop(ctx);
                _hiliDriver(d);
              },
            ),
        ]),
      ),
    );
  }

  /// Kartaun kareta ida-idak (hanesan web): foto, merek, plat, kadeira + Bokin ba deit / ba no fila ho folin
  List<Widget> _kartaunKareta(DriverMapa d, {VoidCallback? fecha}) {
    final tabela = Tarifa.ba('taksi');
    return d.kareta.map((k) {
      Widget butaun(String tipu, String label, Color kor) => Expanded(
            child: Padding(
              padding: const EdgeInsets.all(4),
              child: FilledButton(
                style: FilledButton.styleFrom(backgroundColor: kor, padding: const EdgeInsets.symmetric(vertical: 8)),
                onPressed: () {
                  fecha?.call();
                  _hiliDriver(d, kareta: k.numero, tipu: tipu);
                },
                child: Column(mainAxisSize: MainAxisSize.min, children: [
                  Text(label, style: const TextStyle(fontWeight: FontWeight.w700)),
                  if (tabela != null) Text(tabela.teks(1), style: const TextStyle(fontSize: 11)),
                ]),
              ),
            ),
          );
      return Container(
        margin: const EdgeInsets.only(top: 8),
        decoration:
            BoxDecoration(border: Border.all(color: const Color(0xFFD5D8EA)), borderRadius: BorderRadius.circular(10)),
        clipBehavior: Clip.antiAlias,
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          k.foto.isEmpty
              ? const SizedBox(height: 70, child: Icon(Icons.local_taxi, size: 48, color: Colors.black38))
              : Image.network(k.foto,
                  headers: Api.i.headers,
                  height: 120,
                  fit: BoxFit.contain,
                  errorBuilder: (_, __, ___) => const SizedBox(height: 70, child: Icon(Icons.local_taxi, size: 48))),
          Padding(
            padding: const EdgeInsets.fromLTRB(8, 6, 8, 0),
            child: Text.rich(TextSpan(children: [
              TextSpan(text: k.merek.isEmpty ? '-' : k.merek, style: const TextStyle(fontWeight: FontWeight.w800)),
              TextSpan(text: '  ${k.plat}', style: const TextStyle(color: Colors.black54)),
              if (k.kadeira > 0)
                TextSpan(
                    text: '  · ${t('lbl_kadeira', 'Kadeira')} ${k.kadeira}',
                    style: const TextStyle(color: Colors.black54)),
            ])),
          ),
          Row(children: [
            butaun('ba_deit', t('ba_deit'), Kor.matak),
            butaun('ba_fila', t('ba_fila'), Kor.navy),
          ]),
        ]),
      );
    }).toList();
  }

  // ---------- Destinu ----------

  Future<void> _tauDestinu(LatLng p, {String naran = ''}) async {
    setState(() {
      _destinu = p;
      _destinuNaran = naran.isEmpty ? '...' : naran;
      _rezultadu = [];
    });
    if (_hau != null) {
      await _rotaDestinu.atualiza(_hau!, p);
      if (mounted) setState(() {});
    }
    if (naran.isEmpty) {
      final n = await naranFatin(p);
      if (mounted && _destinu == p) setState(() => _destinuNaran = n.isEmpty ? t('destinu') : n);
    }
    if (_hili != null && mounted) _konfirma();
  }

  void _hamoosDestinu() {
    setState(() {
      _destinu = null;
      _destinuNaran = '';
    });
    _rotaDestinu.hamoos();
    _buka.clear();
  }

  void _bukaMuda(String teks) {
    _bukaTimer?.cancel();
    _bukaTimer = Timer(const Duration(milliseconds: 500), () async {
      final r = await bukaFatin(teks, besik: _hau);
      if (mounted) setState(() => _rezultadu = r);
    });
  }

  // ---------- Konfirma no bokin ----------

  Future<void> _konfirma() async {
    final d = _hili, dest = _destinu, hau = _hau;
    if (d == null || dest == null || hau == null) return;
    var tipu = _tipuHili;
    var kareta = _karetaHili;
    Map<String, dynamic>? est;
    var hahuOna = false;
    final multaDeve = _ime?.multaDeve ?? 0;

    Future<void> kalkula(void Function(void Function()) setS) async {
      void aman(void Function() fn) {
        try {
          setS(fn);
        } catch (_) {}
      }

      aman(() => est = null);
      try {
        final j = await Api.i.post('kliente/estimasaun/', {
          'foti_lat': hau.latitude,
          'foti_lng': hau.longitude,
          'destinu_lat': dest.latitude,
          'destinu_lng': dest.longitude,
          'tipu_viajen': tipu,
          'jenis': d.kategoria,
          'driver': d.id,
        });
        aman(() => est = j);
      } catch (e) {
        if (mounted) hatuduMensajem(context, e, erro: true);
      }
    }

    final pedidu = await showModalBottomSheet<Pedidu>(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (ctx) => StatefulBuilder(builder: (ctx, setS) {
        if (!hahuOna) {
          hahuOna = true;
          WidgetsBinding.instance.addPostFrameCallback((_) => kalkula(setS));
        }
        return SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(18, 18, 18, 12),
            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Text(t('bokin_konfirma'), style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w800)),
              const SizedBox(height: 10),
              Row(children: [
                FotoRede(d.foto, size: 48, ikon: d.taksi ? Icons.local_taxi : Icons.two_wheeler),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(d.naran, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                    Text('${d.veikulu} · ${d.plat}', style: const TextStyle(color: Colors.black54)),
                  ]),
                ),
                Bintang(d.bintang),
              ]),
              const Divider(height: 22),
              Row(children: [
                const Icon(Icons.flag, color: Colors.black87),
                const SizedBox(width: 8),
                Expanded(child: Text(_destinuNaran, style: const TextStyle(fontWeight: FontWeight.w600))),
              ]),
              const SizedBox(height: 10),
              Text(t('tipu_viajen'), style: const TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 6),
              SegmentedButton<String>(
                segments: [
                  ButtonSegment(value: 'ba_deit', label: Text(t('ba_deit')), icon: const Icon(Icons.arrow_forward)),
                  ButtonSegment(
                      value: 'ba_fila', label: Text('${t('ba_fila')} (km × 2)'), icon: const Icon(Icons.sync_alt)),
                ],
                selected: {tipu},
                onSelectionChanged: (s) {
                  tipu = s.first;
                  kalkula(setS);
                },
              ),
              if (d.kareta.length > 1) ...[
                const SizedBox(height: 10),
                DropdownButtonFormField<int>(
                  initialValue: kareta,
                  decoration: InputDecoration(labelText: t('hili_kareta_besik')),
                  items: d.kareta
                      .map((k) => DropdownMenuItem(
                          value: k.numero,
                          child: Text('${k.merek} · ${k.plat} (${k.kadeira} ${t('lbl_kadeira', 'kadeira')})')))
                      .toList(),
                  onChanged: (v) => setS(() => kareta = v),
                ),
              ],
              if (multaDeve > 0)
                Container(
                  margin: const EdgeInsets.only(top: 12),
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(color: const Color(0xFFF8D7DA), borderRadius: BorderRadius.circular(8)),
                  child: Row(children: [
                    const Icon(Icons.warning_amber, color: Kor.mean),
                    const SizedBox(width: 6),
                    Expanded(
                        child: Text('${t('multa_deve_bokin')} ${folin(multaDeve)}',
                            style: const TextStyle(color: Color(0xFF721C24)))),
                  ]),
                ),
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(color: const Color(0xFFD4EDDA), borderRadius: BorderRadius.circular(14)),
                child: est == null
                    ? const Center(
                        child: SizedBox(height: 26, width: 26, child: CircularProgressIndicator(strokeWidth: 3)))
                    : Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
                        Text('${t('distansia')}: ${(est!['distansia_total_km'] as num).toStringAsFixed(2)} km',
                            style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
                        Text(folin((est!['tarifa'] as num).toDouble()),
                            style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w900, color: Kor.navy)),
                      ]),
              ),
              const SizedBox(height: 14),
              ElevatedButton.icon(
                icon: const Icon(Icons.send),
                label: Text(t('haruka_bokin')),
                onPressed: est == null
                    ? null
                    : () async {
                        try {
                          final j = await Api.i.post('kliente/bokin/', {
                            'driver': d.id,
                            'jenis': d.kategoria,
                            if (kareta != null) 'kareta_numero': kareta,
                            'foti_lat': hau.latitude,
                            'foti_lng': hau.longitude,
                            'destinu_lat': dest.latitude,
                            'destinu_lng': dest.longitude,
                            'destinu_deskrisaun': _destinuNaran == '...' ? '' : _destinuNaran,
                            'tipu_viajen': tipu,
                          });
                          if (ctx.mounted) Navigator.pop(ctx, Pedidu.fromJson(j));
                        } catch (e) {
                          if (ctx.mounted) Navigator.pop(ctx);
                          if (mounted) hatuduMensajem(context, e, erro: true);
                          _atualizaDriver();
                        }
                      },
              ),
              TextButton(onPressed: () => Navigator.pop(ctx), child: Text(t('troka_destinu'))),
            ]),
          ),
        );
      }),
    );
    if (pedidu == null || !mounted) return;
    await Navigator.push(context, MaterialPageRoute(builder: (_) => PediduEkran(pediduId: pedidu.id)));
    if (!mounted) return;
    setState(() => _hili = null);
    _rotaOjek.hamoos();
    _hamoosDestinu();
    _karregaIme();
    _atualizaDriver();
  }

  // ---------- UI ----------

  /// Pontu driver iha mapa: online no bele bokin de'it (hanesan web). Fatin hanesan: fahe pontu.
  List<Marker> _markaDriver() {
    final grupu = <String, int>{};
    return _hotu.where((h) => h.bele && h.d.pozisaun != null && h.d.kategoria == _jenis).map((h) {
      final d = h.d;
      final xave = '${d.lat!.toStringAsFixed(4)},${d.lng!.toStringAsFixed(4)}';
      final n = grupu[xave] = (grupu[xave] ?? -1) + 1;
      var p = d.pozisaun!;
      if (n > 0) {
        final a = n * 2 * math.pi / 6;
        p = LatLng(p.latitude + 0.00018 * math.sin(a), p.longitude + 0.00018 * math.cos(a));
      }
      final hili = _hili?.id == d.id;
      return markaOjek(p,
          jenis: d.jenis,
          kor: hili ? Kor.laranja : korHex(h.warna, Kor.matak),
          naran: d.naran.split(' ').first,
          onTap: () => _detalle(h));
    }).toList();
  }

  /// Status driver ida (hanesan lista status web): pedidu (hein / simu / kaer), offline, bele bokin, seluk
  Widget _status(DriverHotu h) {
    final (teks, kor) = _statusTeksKor(h);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(color: kor.withOpacity(0.15), borderRadius: BorderRadius.circular(12)),
      child: Text(teks, style: TextStyle(color: kor, fontWeight: FontWeight.w700, fontSize: 12)),
    );
  }

  (String, Color) _statusTeksKor(DriverHotu h) {
    final sp = h.statusPedidu;
    if (sp == 'pendente') return (t('pedidu_pendente'), const Color(0xFFCA8A04));
    if (sp == 'simu') return (t('pedidu_simu'), Kor.azul);
    if (sp == 'kaer') return (t('pedidu_kaer'), Kor.navyKlaru);
    if (!h.online) return (t('status_offline'), Kor.kinur);
    if (h.bele) return (t('bele_bokin'), Kor.matak);
    return (h.statusTeks, korHex(h.warna, Kor.kinur));
  }

  @override
  Widget build(BuildContext context) {
    final hau = _hau ?? const LatLng(Konfig.dililat, Konfig.dililng);
    return Scaffold(
      appBar: AppBar(
        titleSpacing: 0,
        title: Row(children: [
          const Logo(size: 34),
          const SizedBox(width: 8),
          const Text('LIMORIDE'),
          const Spacer(),
          if (_ime != null)
            Column(crossAxisAlignment: CrossAxisAlignment.end, children: [
              Text(_ime!.naran.split(' ').first, style: const TextStyle(fontSize: 13)),
              Bintang(_ime!.bintang, size: 12),
            ]),
        ]),
        actions: const [ChatIkonButaun(lalais: lalaisKliente), TrokaLianButaun()],
      ),
      // Menu okos (hanesan web): Mapa, Pedidu, Chat + "Menu" (folha ho menu hotu)
      bottomNavigationBar: MenuOkos(
        items: [
          MenuOkosItem(Icons.map, t('menu_mapa')),
          MenuOkosItem(Icons.receipt_long, t('menu_pedidu_hau'), () => _loke(_istoria())),
          MenuOkosItem(Icons.forum, t('chat'), () => _loke(const ChatListaEkran(lalais: lalaisKliente))),
        ],
        folha: (_) => _menu(),
      ),
      body: Stack(children: [
        FlutterMap(
          mapController: _mapa,
          options: MapOptions(
            initialCenter: hau,
            initialZoom: 14,
            interactionOptions: const InteractionOptions(flags: InteractiveFlag.all & ~InteractiveFlag.rotate),
            onMapReady: () {
              _mapaPronto = true;
              if (_hau != null) _mapa.move(_hau!, 15);
            },
            onTap: (_, p) => _tauDestinu(p),
          ),
          children: [
            tileOsm(),
            PolylineLayer(polylines: [
              if (_rotaDestinu.rota != null && _destinu != null)
                Polyline(points: _rotaDestinu.rota!.pontu, strokeWidth: 5, color: const Color(0xFF111827)),
              if (_rotaOjek.rota != null && _hili != null)
                Polyline(points: _rotaOjek.rota!.pontu, strokeWidth: 5, color: Kor.matak),
            ]),
            MarkerLayer(markers: [
              ..._markaDriver(),
              if (_destinu != null) markaDestinu(_destinu!, naran: _destinuNaran),
              if (_hau != null) markaKliente(_hau!),
            ]),
          ],
        ),
        // Buka fatin + guia 1-2-3 (hanesan web)
        Positioned(top: 8, left: 8, right: 8, child: _kaixaBuka()),
        Positioned(
          right: 12,
          bottom: MediaQuery.of(context).size.height * 0.36,
          child: FloatingActionButton.small(
            heroTag: 'hau',
            backgroundColor: Colors.white,
            onPressed: () => _hau == null ? null : _mapa.move(_hau!, 16),
            child: const Icon(Icons.my_location, color: Kor.navy),
          ),
        ),
        DraggableScrollableSheet(
          initialChildSize: 0.34,
          minChildSize: 0.2,
          maxChildSize: 0.92,
          builder: (context, scroll) => Material(
            elevation: 12,
            color: Colors.white,
            borderRadius: const BorderRadius.vertical(top: Radius.circular(22)),
            child: ListView(controller: scroll, padding: const EdgeInsets.fromLTRB(14, 8, 14, 24), children: _panel()),
          ),
        ),
      ]),
    );
  }

  Widget _kaixaBuka() {
    Widget passu(String n, String teks) => Container(
          margin: const EdgeInsets.only(right: 6),
          padding: const EdgeInsets.fromLTRB(3, 3, 10, 3),
          decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: const Color(0xFFD5D8EA))),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            CircleAvatar(
                radius: 10,
                backgroundColor: Kor.navy,
                child: Text(n, style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w800))),
            const SizedBox(width: 5),
            Text(teks, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
          ]),
        );
    return Column(children: [
      Material(
        elevation: 4,
        borderRadius: BorderRadius.circular(14),
        child: TextField(
          controller: _buka,
          onChanged: _bukaMuda,
          decoration: InputDecoration(
            hintText: t('buka_fatin'),
            prefixIcon: const Icon(Icons.search),
            suffixIcon: _buka.text.isEmpty
                ? null
                : IconButton(
                    icon: const Icon(Icons.close),
                    onPressed: () => setState(() {
                          _buka.clear();
                          _rezultadu = [];
                        })),
            border: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: BorderSide.none),
          ),
        ),
      ),
      if (_rezultadu.isNotEmpty)
        Material(
          elevation: 4,
          borderRadius: BorderRadius.circular(14),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxHeight: 260),
            child: ListView(
              shrinkWrap: true,
              children: _rezultadu
                  .map((f) => ListTile(
                        leading: const Icon(Icons.place, color: Kor.navy),
                        title: Text(f.naran),
                        subtitle: Text(f.deskrisaun, maxLines: 1, overflow: TextOverflow.ellipsis),
                        onTap: () {
                          FocusScope.of(context).unfocus();
                          _buka.text = f.naran;
                          _tauDestinu(f.pozisaun, naran: f.naran);
                          fitPontu(_mapa, [if (_hau != null) _hau!, f.pozisaun]);
                        },
                      ))
                  .toList(),
            ),
          ),
        ),
      const SizedBox(height: 6),
      SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: Row(children: [
          passu('1', t('app_guia_1', 'Hili ojek ka kareta')),
          passu('2', t('app_guia_2', 'Tandai fatin ba')),
          passu('3', t('app_guia_3', 'Driver mai foti ita')),
        ]),
      ),
    ]);
  }

  List<Widget> _panel() {
    final multaDeve = _ime?.multaDeve ?? 0;
    final motor = _hotu.where((h) => h.d.kategoria == _jenis).toList();
    final tabela = Tarifa.ba(_jenis);
    final besik = motor.where((h) => h.bele).map((h) => h.d.id).firstOrNull;
    return [
      Center(
        child: Container(
            width: 40,
            height: 4,
            margin: const EdgeInsets.only(bottom: 10),
            decoration: BoxDecoration(color: Colors.black26, borderRadius: BorderRadius.circular(2))),
      ),
      // Kliente hili kategoria (hanesan web): Motor Boot / Motor Kiik / Kareta (tarifa la hanesan)
      SegmentedButton<String>(
        showSelectedIcon: false,
        segments: [
          ButtonSegment(value: 'ojek_boot', label: Text(t('motor_boot')), icon: const Icon(Icons.two_wheeler)),
          ButtonSegment(value: 'ojek', label: Text(t('motor_kiik')), icon: const Icon(Icons.moped)),
          ButtonSegment(value: 'taksi', label: Text(t('jenis_taksi', 'Kareta')), icon: const Icon(Icons.local_taxi)),
        ],
        selected: {_jenis},
        onSelectionChanged: (s) {
          setState(() {
            _jenis = s.first;
            _hili = null;
          });
          _rotaOjek.hamoos();
        },
      ),
      if (tabela != null && tabela.teks().isNotEmpty)
        Padding(
          padding: const EdgeInsets.only(top: 6),
          child: Text('${t('tarifa')}: ${tabela.teks()}',
              textAlign: TextAlign.center, style: const TextStyle(fontSize: 12.5, color: Colors.black54)),
        ),
      const SizedBox(height: 10),
      Row(children: [
        Expanded(
          child: OutlinedButton.icon(
            onPressed: _listaBesik,
            icon: const Icon(Icons.near_me),
            label: Text('${t('driver_besik')} (${_disponivel.length})'),
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: ElevatedButton.icon(
            style: ElevatedButton.styleFrom(backgroundColor: Kor.matak),
            onPressed: _bukaOtomatiku,
            icon: const Icon(Icons.bolt),
            label: Text(t('buka_otomatiku')),
          ),
        ),
      ]),
      if (multaDeve > 0)
        Container(
          margin: const EdgeInsets.only(top: 10),
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(color: const Color(0xFFF8D7DA), borderRadius: BorderRadius.circular(8)),
          child: Text('${t('multa_deve_bokin')} ${folin(multaDeve)}', style: const TextStyle(color: Color(0xFF721C24))),
        ),
      if (_hili != null) ...[
        const SizedBox(height: 10),
        Row(children: [
          FotoRede(_hili!.foto, size: 40, ikon: _hili!.taksi ? Icons.local_taxi : Icons.two_wheeler),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
                '${t('bokin')}: ${_hili!.naran} · ${km(_hili!.km)}'
                '${_rotaOjek.rota != null ? ' · ${t('eta_ojek')} ${_rotaOjek.rota!.minutu} min' : ''}',
                style: const TextStyle(fontWeight: FontWeight.w700)),
          ),
          IconButton(
            tooltip: t('kansela'),
            icon: const Icon(Icons.close),
            onPressed: () {
              setState(() => _hili = null);
              _rotaOjek.hamoos();
            },
          ),
        ]),
      ],
      const SizedBox(height: 6),
      if (_destinu != null)
        Row(children: [
          const Icon(Icons.flag, size: 20),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              '$_destinuNaran${_rotaDestinu.rota != null ? ' · ${t('rota_destinu')}: ${_rotaDestinu.rota!.teks}' : ''}',
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
            ),
          ),
          TextButton.icon(
            style: TextButton.styleFrom(foregroundColor: Kor.mean),
            onPressed: _hamoosDestinu,
            icon: const Icon(Icons.delete_outline, size: 20),
            label: Text(t('hamoos_destinu')),
          ),
        ])
      else
        Text(t('bokin_tandai_dahuluk'), textAlign: TextAlign.center, style: const TextStyle(color: Colors.black54)),
      if (_hili != null && _destinu != null) ...[
        const SizedBox(height: 8),
        ElevatedButton.icon(onPressed: _konfirma, icon: const Icon(Icons.check), label: Text(t('haruka_bokin'))),
      ],
      // ---------- Lista ojek besik (hanesan web) ----------
      const SizedBox(height: 16),
      Row(children: [
        const Icon(Icons.list, color: Kor.navy),
        const SizedBox(width: 6),
        Expanded(child: Text(t('lista_ojek_dekat'), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800))),
        CircleAvatar(
            radius: 12,
            backgroundColor: Kor.navy,
            child: Text('${motor.length}', style: const TextStyle(color: Colors.white, fontSize: 12))),
      ]),
      const SizedBox(height: 6),
      if (motor.isEmpty) Text(t('la_iha_ojek'), style: const TextStyle(color: Colors.black54)),
      ...motor.map((h) => _kartaunOjek(h, besik: h.d.id == besik)),
      // ---------- Lista status driver ----------
      const SizedBox(height: 16),
      Row(children: [
        const Icon(Icons.info_outline, color: Kor.navy),
        const SizedBox(width: 6),
        Text(t('lista_status_driver'), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
      ]),
      const SizedBox(height: 6),
      ..._listaStatus(),
      // ---------- Lenda ----------
      const SizedBox(height: 16),
      Text(t('lejenda'), style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w800)),
      const SizedBox(height: 6),
      Wrap(
          spacing: 12,
          runSpacing: 6,
          children: _lenda
              .map((l) => Row(mainAxisSize: MainAxisSize.min, children: [
                    Container(width: 12, height: 12, decoration: BoxDecoration(color: l.$2, shape: BoxShape.circle)),
                    const SizedBox(width: 5),
                    Text(t(l.$1), style: const TextStyle(fontSize: 12.5)),
                  ]))
              .toList()),
    ];
  }

  /// Kartaun ojek (hanesan lista ojek web): naran, besik liu, hela fatin, veikulu, status, distansia, Bokin
  Widget _kartaunOjek(DriverHotu h, {bool besik = false}) {
    final d = h.d;
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(10),
      decoration:
          BoxDecoration(border: Border.all(color: const Color(0xFFD5D8EA)), borderRadius: BorderRadius.circular(8)),
      child: InkWell(
        onTap: () {
          if (d.pozisaun != null && h.bele) _mapa.move(d.pozisaun!, 16);
          _detalle(h);
        },
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Container(width: 12, height: 12, decoration: BoxDecoration(color: korHex(d.kor), shape: BoxShape.circle)),
            const SizedBox(width: 6),
            Expanded(child: Text(d.naran, style: const TextStyle(fontWeight: FontWeight.w800))),
            if (besik)
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(color: Kor.matak, borderRadius: BorderRadius.circular(6)),
                child: Text(t('pas_dekat'), style: const TextStyle(color: Colors.white, fontSize: 11)),
              ),
          ]),
          if (h.helaFatin.isNotEmpty) Text(h.helaFatin, style: const TextStyle(fontSize: 12.5, color: Colors.black54)),
          Row(children: [
            Flexible(child: Text('${d.veikulu} · ${d.plat}', style: const TextStyle(fontSize: 13))),
            if (!d.taksi) ...[
              const SizedBox(width: 6),
              _labelMotor(d),
            ],
          ]),
          const SizedBox(height: 4),
          Row(children: [
            _status(h),
            if (d.km != null) ...[
              const SizedBox(width: 8),
              Text(km(d.km), style: const TextStyle(fontWeight: FontWeight.w700)),
            ],
            const Spacer(),
            if (h.bele && !d.taksi)
              FilledButton.icon(
                style: FilledButton.styleFrom(backgroundColor: Kor.matak, visualDensity: VisualDensity.compact),
                onPressed: () => _hiliDriver(d),
                icon: const Icon(Icons.two_wheeler, size: 18),
                label: Text(t('bokin')),
              ),
          ]),
          if (d.taksi) ..._kartaunKareta(d),
          if (d.taksi && !h.bele)
            Text(t('driver_la_disponivel'), style: const TextStyle(color: Kor.mean, fontSize: 12)),
        ]),
      ),
    );
  }

  Widget _labelMotor(DriverMapa d) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
        decoration: BoxDecoration(color: d.boot ? Kor.navy : Kor.kinur, borderRadius: BorderRadius.circular(6)),
        child:
            Text(d.boot ? t('motor_boot') : t('motor_kiik'), style: const TextStyle(color: Colors.white, fontSize: 11)),
      );

  /// Lista status driver (hanesan web): bele bokin uluk, offline ikus
  List<Widget> _listaStatus() {
    if (_hotu.isEmpty) return [Text(t('la_iha_ojek'), style: const TextStyle(color: Colors.black54))];
    int orden(DriverHotu h) {
      final sp = h.statusPedidu;
      if (sp != null) return {'pendente': 1, 'simu': 2, 'kaer': 3}[sp] ?? 4;
      if (!h.online) return 5;
      return h.bele ? 0 : 4;
    }

    final lista = List<DriverHotu>.from(_hotu)
      ..sort((a, b) => orden(a) != orden(b) ? orden(a) - orden(b) : a.d.naran.compareTo(b.d.naran));
    return lista.map((h) {
      final offline = !h.online && h.statusPedidu == null;
      return Opacity(
        opacity: offline ? 0.6 : 1,
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 4),
          child: Row(children: [
            Container(width: 10, height: 10, decoration: BoxDecoration(color: korHex(h.warna), shape: BoxShape.circle)),
            const SizedBox(width: 8),
            Expanded(
              child: Text.rich(TextSpan(children: [
                TextSpan(text: h.d.naran, style: const TextStyle(fontWeight: FontWeight.w700)),
                TextSpan(text: '  ${h.d.plat}', style: const TextStyle(color: Colors.black45, fontSize: 12)),
              ])),
            ),
            _status(h),
          ]),
        ),
      );
    }).toList();
  }

  void _loke(Widget ekran) => Navigator.push(context, MaterialPageRoute(builder: (_) => ekran));

  Widget _istoria() => IstoriaEkran(
        multaDeve: _ime?.multaDeve ?? 0,
        onLoke: (ctx, p) => Navigator.push(ctx, MaterialPageRoute(builder: (_) => PediduEkran(pediduId: p.id))),
      );

  /// Folha "Menu" (husi menu okos): menu hotu hanesan Drawer uluk
  Widget _menu() {
    void loke(Widget ekran) {
      Navigator.pop(context);
      _loke(ekran);
    }

    return Column(mainAxisSize: MainAxisSize.min, children: [
      Container(
        width: double.infinity,
        margin: const EdgeInsets.fromLTRB(16, 0, 16, 8),
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(color: Kor.navy, borderRadius: BorderRadius.circular(16)),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Logo(size: 54),
          const SizedBox(height: 10),
          Text(_ime?.naran ?? 'LIMORIDE',
              style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.w700)),
          if (_ime != null)
            Row(children: [
              Bintang(_ime!.bintang, size: 15),
              const SizedBox(width: 6),
              Text('${_ime!.viajenTinan} ${t('rankin_viajen')} ${DateTime.now().year}',
                  style: const TextStyle(color: Colors.white70)),
            ]),
        ]),
      ),
      ListTile(leading: const Icon(Icons.map), title: Text(t('menu_mapa')), onTap: () => Navigator.pop(context)),
      ListTile(
        leading: const Icon(Icons.receipt_long),
        title: Text(t('menu_pedidu_hau')),
        onTap: () => loke(_istoria()),
      ),
      ListTile(
          leading: const Icon(Icons.forum),
          title: Text(t('chat')),
          onTap: () => loke(const ChatListaEkran(lalais: lalaisKliente))),
      ListTile(
          leading: const Icon(Icons.music_note), title: Text(t('menu_nada')), onTap: () => loke(const NadaEkran())),
      ListTile(leading: const Icon(Icons.person), title: Text(t('menu_akun')), onTap: () => loke(const PerfilEkran())),
      ListTile(
        leading: const Icon(Icons.power_settings_new, color: Kor.mean),
        title: Text(t('menu_sai')),
        onTap: () async {
          await Notif.logout();
          if (!mounted) return;
          Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const TamaEkran()), (_) => false);
        },
      ),
      const SizedBox(height: 12),
    ]);
  }
}
