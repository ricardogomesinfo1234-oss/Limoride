import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

import '../fatin.dart';
import '../konstante.dart';
import 'dadus_test.dart';
import 'online.dart';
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
/// Driver Besik, Buka Otomátiku, klik pontu (naran + foto motor/kareta), lista status driver, lenda, bokin motor no kareta.
class MapaEkran extends StatefulWidget {
  const MapaEkran({super.key});

  @override
  State<MapaEkran> createState() => _MapaEkranState();
}

class _MapaEkranState extends State<MapaEkran> {
  final _mapa = MapController();
  bool _mapaPronto = false;
  LatLng? _hau; // fatin foti: GPS, ka fatin ne'ebé kliente dada (_fotiManual)
  LatLng? _gpsIkus;
  bool _fotiManual = false;
  final _patokan = TextEditingController(); // marka ba driver (opsionál)
  StreamSubscription<LatLng>? _gps;
  Timer? _timer;
  List<DriverHotu> _hotu = [];
  String _jenis = 'hotu'; // mapa loke ho 'Hotu' uluk: driver online hotu (Motor Boot, Motor Kiik, Kareta)
  bool _kategoriaLoos(String k) => _jenis == 'hotu' || k == _jenis;
  DriverMapa? _hili;
  int? _karetaHili;
  String _karetaNaran = ''; // Kareta: naran kareta ne'ebé hili ('' = kareta hotu)
  final String _tipuHili = 'ba_deit'; // Ba de'it de'it
  LatLng? _destinu;
  String _destinuNaran = '';
  final _rotaDestinu = RotaCache(), _rotaOjek = RotaCache();
  Ime? _ime;
  final _buka = TextEditingController();
  List<Fatin> _rezultadu = [];
  Timer? _bukaTimer;

  /// Driver bele bokin agora (online, aktivu, la iha order) tuir jenis hili; besik liu uluk
  List<DriverMapa> get _disponivel =>
      _hotu.where((h) => h.bele && _driverLoos(h.d) && h.d.pozisaun != null).map((h) => h.d).toList();

  @override
  void initState() {
    super.initState();
    Tarifa.versaun.addListener(_tarifaFoun);
    _hahu();
  }

  /// Admin troka tarifa: hatudu folin foun kedas
  void _tarifaFoun() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    Tarifa.versaun.removeListener(_tarifaFoun);
    _timer?.cancel();
    _gps?.cancel();
    _bukaTimer?.cancel();
    _buka.dispose();
    _patokan.dispose();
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
      setState(() => _hau = _gpsIkus = p);
      if (_mapaPronto) _mapa.move(p, 15);
      _gps = pozisaunLive().listen((p) {
        if (!mounted) return;
        setState(() {
          _gpsIkus = p;
          if (!_fotiManual) _hau = p; // kliente dada ona: GPS la troka fatin foti
        });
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
      if (_ime == null) _karregaIme(); // app loke la iha internet: naran + fitun foti bainhira sinyal fila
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
            Text('${d.veikulu} · ${d.plat}', style: TextStyle(color: Kor.teksMamar)),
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
                textAlign: TextAlign.center, style: TextStyle(color: Kor.teksMamar, fontSize: 13)),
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
    if (hili == null) return;
    // Kareta: kliente haree kareta hotu uluk no hili ida
    if (hili.taksi && hili.kareta.isNotEmpty) {
      _hiliKareta(hili);
    } else {
      _hiliDriver(hili);
    }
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
                    if (d.taksi && d.kareta.isNotEmpty) {
                      _hiliKareta(d); // kareta: haree kareta hotu uluk
                    } else {
                      _hiliDriver(d);
                    }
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
      _karetaHili = kareta ?? (d.kareta.where(_karetaLoos).firstOrNull ?? d.kareta.firstOrNull)?.numero;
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
        builder: (ctx, scroll) => ListView(
            controller: scroll,
            padding: EdgeInsets.fromLTRB(18, 18, 18, 24 + MediaQuery.of(ctx).padding.bottom),
            children: [
              Text(t('detail_ojek'), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
              const SizedBox(height: 12),
              // Motor: foto motor rejistu (kareta: foto iha kartaun kareta okos)
              if (!d.taksi && d.fotoMotor.isNotEmpty) ...[
                ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: Container(
                    color: Kor.dk(const Color(0xFFF3F4F6), const Color(0xFF23263F)),
                    child: Image.network(d.fotoMotor,
                        headers: Api.i.headers,
                        height: 150,
                        fit: BoxFit.contain,
                        errorBuilder: (_, __, ___) =>
                            const SizedBox(height: 70, child: Icon(Icons.two_wheeler, size: 48))),
                  ),
                ),
                const SizedBox(height: 10),
              ],
              Row(children: [
                FotoRede(d.foto, size: 72, ikon: d.taksi ? Icons.local_taxi : Icons.two_wheeler),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(d.naran, style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w800)),
                    Text('${d.veikulu} · ${d.plat}', style: TextStyle(color: Kor.teksMamar)),
                    if (!d.taksi) ...[const SizedBox(height: 3), _labelMotor(d)],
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
                  decoration: BoxDecoration(color: Kor.dk(const Color(0xFFFFF3CD), const Color(0xFF3A2E10)), borderRadius: BorderRadius.circular(8)),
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

  /// Hili Kareta (Driver Besik / Buka Otomátiku): kliente haree kareta hotu driver ne'e no hili ida
  void _hiliKareta(DriverMapa d) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Kor.dk(const Color(0xFFF4F6FB), const Color(0xFF10121C)),
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (ctx) => DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.8,
        maxChildSize: 0.95,
        builder: (ctx, scroll) => ListView(
            controller: scroll,
            padding: EdgeInsets.fromLTRB(16, 16, 16, 24 + MediaQuery.of(ctx).padding.bottom),
            children: [
              Row(children: [
                Icon(Icons.local_taxi, color: Kor.navyTeks, size: 28),
                const SizedBox(width: 8),
                Expanded(
                  child: Text('${t('hili_kareta', 'Hili Kareta')} · ${d.naran}',
                      style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800, color: Kor.navyTeks)),
                ),
              ]),
              const SizedBox(height: 4),
              Text(t('hili_kareta_esplika'), style: TextStyle(color: Kor.teksMamar)),
              ..._kartaunKareta(d, fecha: () => Navigator.pop(ctx)),
            ]),
      ),
    );
  }

  /// Kartaun kareta ida-idak (hanesan web): liña ida = foto iha karuk, merek / plat / kadeira + butaun iha loos.
  /// Kompaktu: kareta barak bele haree no scroll. Toka kartaun tomak = hili kareta ne'e.
  /// Kareta: naran kareta hili ona = kareta naran ne'e de'it.
  List<Widget> _kartaunKareta(DriverMapa d, {VoidCallback? fecha}) {
    const ikonKareta = Center(child: Icon(Icons.local_taxi, size: 40, color: Color(0xFF9AA0C8)));
    final kmD = _kmDestinu();
    return d.kareta.where(_karetaLoos).map((k) {
      // Total selu kareta ne'e ba distansia destinu (folin tuir kadeira / merek: kareta kiik no boot la hanesan)
      final tabela = k.tarifa ?? Tarifa.ba('taksi');
      final total = (kmD != null && tabela != null) ? tabela.folin(kmD) : null;
      void hili() {
        fecha?.call();
        _hiliDriver(d, kareta: k.numero);
      }

      return Container(
        margin: const EdgeInsets.only(top: 10),
        decoration: BoxDecoration(
          color: Kor.kaixa,
          border: Border.all(color: Kor.dk(const Color(0xFFE3E6F3), const Color(0xFF343852)), width: 1.5),
          borderRadius: BorderRadius.circular(14),
          boxShadow: const [BoxShadow(color: Color(0x101C1C5E), blurRadius: 10, offset: Offset(0, 3))],
        ),
        clipBehavior: Clip.antiAlias,
        child: Material(
          color: Colors.transparent,
          child: InkWell(
            onTap: hili,
            child: Padding(
              padding: const EdgeInsets.all(8),
              child: Row(children: [
                // Foto kareta (karuk) ho numeru
                ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: Stack(children: [
                    Container(
                      width: 112,
                      height: 84,
                      color: Kor.dk(const Color(0xFFEEF0FB), const Color(0xFF23263F)),
                      child: k.foto.isEmpty
                          ? ikonKareta
                          : Image.network(k.foto,
                              headers: Api.i.headers, fit: BoxFit.cover, errorBuilder: (_, __, ___) => ikonKareta),
                    ),
                    Positioned(
                      top: 4,
                      left: 4,
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 1),
                        decoration: BoxDecoration(color: Kor.navy, borderRadius: BorderRadius.circular(20)),
                        child: Text('#${k.numero}',
                            style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w700)),
                      ),
                    ),
                  ]),
                ),
                const SizedBox(width: 12),
                // Teks (loos): merek, plat, kadeira + butaun hili
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(k.merek.isEmpty ? '-' : k.merek,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: Kor.navyTeks)),
                    const SizedBox(height: 4),
                    Wrap(spacing: 8, runSpacing: 4, crossAxisAlignment: WrapCrossAlignment.center, children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
                        decoration:
                            BoxDecoration(color: const Color(0xFF343A40), borderRadius: BorderRadius.circular(4)),
                        child: Text(k.plat,
                            style: const TextStyle(color: Colors.white, fontSize: 11.5, fontWeight: FontWeight.w700)),
                      ),
                      if (k.kadeira > 0)
                        Row(mainAxisSize: MainAxisSize.min, children: [
                          Icon(Icons.event_seat, size: 15, color: Kor.teksMamar),
                          Text(' ${k.kadeira} ${t('lbl_kadeira', 'Kadeira')}',
                              style: TextStyle(color: Kor.teksMamar, fontSize: 13)),
                        ]),
                    ]),
                    if (total != null) ...[
                      const SizedBox(height: 4),
                      Text.rich(TextSpan(children: [
                        TextSpan(
                            text: '${t('total_selu')} (${teksDistansia(kmD)}): ',
                            style: TextStyle(fontSize: 13, color: Kor.teks)),
                        TextSpan(
                            text: folin(total),
                            style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w900, color: Colors.black)),
                      ])),
                    ],
                    const SizedBox(height: 6),
                    SizedBox(
                      height: 34,
                      child: FilledButton.icon(
                        style: FilledButton.styleFrom(
                            backgroundColor: Kor.matak,
                            padding: const EdgeInsets.symmetric(horizontal: 12),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10))),
                        icon: const Icon(Icons.check_circle, size: 18),
                        label: Text(t('hili_kareta_nee', "Hili kareta ne'e"),
                            style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w800)),
                        onPressed: hili,
                      ),
                    ),
                  ]),
                ),
              ]),
            ),
          ),
        ),
      );
    }).toList();
  }

  // ---------- Naran kareta online (kliente hili 'Kareta') ----------

  static String _naranKareta(String merek) {
    final n = merek.trim().toLowerCase().replaceAll(RegExp(r'\s+'), ' ');
    return n.isEmpty ? '-' : n;
  }

  bool _karetaLoos(Kareta k) => _karetaNaran.isEmpty || _naranKareta(k.merek) == _karetaNaran;

  /// Driver tuir kategoria no (Kareta) naran kareta ne'ebé hili: mapa, Driver Besik no Buka Otomátiku
  bool _driverLoos(DriverMapa d) {
    if (!_kategoriaLoos(d.kategoria)) return false;
    if (_jenis == 'taksi' && _karetaNaran.isNotEmpty) return d.kareta.any(_karetaLoos);
    return true;
  }

  /// Mapa muda ba kareta naran ne'ebé hili (no ita-nia fatin), nune'e kliente haree kedas iha mapa
  void _hatuduKaretaIhaMapa() {
    if (!_mapaPronto) return;
    final pontu = [for (final d in _disponivel) d.pozisaun!, if (_hau != null) _hau!];
    if (pontu.isEmpty) return;
    if (pontu.length == 1) {
      _mapa.move(pontu.first, 16);
      return;
    }
    _mapa.fitCamera(
        CameraFit.coordinates(coordinates: pontu, padding: const EdgeInsets.fromLTRB(70, 180, 70, 70), maxZoom: 16));
  }

  /// Butaun naran kareta ne'ebé online agora: toka naran = mapa hatudu kareta naran ne'e de'it
  Widget _butaunNaranKareta() {
    final grupu = <String, ({String naran, int n})>{};
    for (final h in _hotu.where((h) => h.bele && h.d.taksi && h.d.pozisaun != null)) {
      for (final k in h.d.kareta) {
        final x = _naranKareta(k.merek);
        final g = grupu[x];
        grupu[x] = (naran: g?.naran ?? (k.merek.trim().isEmpty ? '-' : k.merek.trim()), n: (g?.n ?? 0) + 1);
      }
    }
    if (_karetaNaran.isNotEmpty && !grupu.containsKey(_karetaNaran)) {
      grupu[_karetaNaran] = (naran: _karetaNaran, n: 0);
    }
    final lista = grupu.entries.toList()
      ..sort((a, b) => a.value.naran.toLowerCase().compareTo(b.value.naran.toLowerCase()));
    final total = lista.fold<int>(0, (s, e) => s + e.value.n);

    Widget chip(String xave, String naran, int n) {
      final hili = _karetaNaran == xave;
      return ChoiceChip(
        selected: hili,
        showCheckmark: false,
        visualDensity: VisualDensity.compact,
        selectedColor: Kor.navy,
        label: Column(mainAxisSize: MainAxisSize.min, children: [
          const GambarKategoria('taksi', size: 34),
          const SizedBox(height: 2),
          Text('$naran ($n)', style: TextStyle(fontWeight: FontWeight.w700, color: hili ? Colors.white : Kor.navyTeks)),
        ]),
        onSelected: (_) {
          setState(() {
            _karetaNaran = xave;
            if (_hili != null && !_driverLoos(_hili!)) _hili = null;
          });
          _hatuduKaretaIhaMapa();
        },
      );
    }

    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(t('hili_naran_kareta', 'Hili naran kareta (online agora) atu haree iha mapa:'),
            style: TextStyle(fontSize: 12.5, color: Kor.teksMamar)),
        const SizedBox(height: 4),
        if (total == 0 && _karetaNaran.isEmpty)
          Text(t('la_iha_kareta_online', 'Agora la iha kareta online.'), style: TextStyle(color: Kor.teksMamar))
        else
          Wrap(spacing: 6, runSpacing: 6, children: [
            chip('', t('kareta_hotu', 'Kareta hotu'), total),
            for (final e in lista) chip(e.key, e.value.naran, e.value.n),
          ]),
      ]),
    );
  }

  // ---------- Destinu ----------

  /// Distansia kliente -> destinu (km tuir dalan; rota seidauk iha = liña-lurus). null = seidauk tandai destinu.
  double? _kmDestinu() {
    if (_destinu == null || _hau == null) return null;
    final km = _rotaDestinu.rota?.km ?? const Distance().as(LengthUnit.Meter, _hau!, _destinu!) / 1000;
    return (km * 100).round() / 100;
  }

  /// Folin ba destinu tuir distansia (molok hili driver / bokin): kliente hatene 'husi ne'e ba ne'ebá selu hira'.
  /// Kategoria hili ona: kategoria ne'e de'it; 'Hotu': Motor Boot / Motor Kiik / Kareta (hanesan web).
  Widget _folinDestinu() {
    final km = _kmDestinu();
    if (km == null) return const SizedBox.shrink();
    final lista = _jenis == 'hotu' ? const ['ojek_boot', 'ojek', 'taksi'] : [_jenis];
    String naran(String k) => k == 'ojek_boot' ? t('motor_boot') : (k == 'taksi' ? t('jenis_taksi', 'Kareta') : t('motor_kiik'));
    final items = [
      for (final k in lista)
        if (Tarifa.ba(k) != null) (k, Tarifa.ba(k)!.folin(km)),
    ];
    if (items.isEmpty) return const SizedBox.shrink();
    return Container(
      margin: const EdgeInsets.only(top: 8),
      padding: const EdgeInsets.all(8),
      decoration: BoxDecoration(
        color: Kor.dk(const Color(0xFFF0FDF4), const Color(0xFF12301F)),
        border: Border.all(color: Kor.dk(const Color(0xFFBBF7D0), const Color(0xFF1D5233))),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Text('${t('folin_ba_destinu', 'Folin ba destinu')} (${TabelaTarifa.teksKm(km)})',
            style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13,
                color: Kor.dk(const Color(0xFF166534), const Color(0xFFA7F3C4)))),
        const SizedBox(height: 6),
        Row(children: [
          for (final (k, f) in items)
            Expanded(
              child: Container(
                margin: const EdgeInsets.symmetric(horizontal: 3),
                padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 2),
                decoration: BoxDecoration(
                  color: Kor.dk(Colors.white, const Color(0xFF1B2030)),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Column(children: [
                  GambarKategoria(k, size: 38),
                  Text(naran(k), maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 12, color: Kor.teksMamar)),
                  Text(folin(f),
                      style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800,
                          color: Kor.dk(const Color(0xFF15803D), const Color(0xFF4ADE80)))),
                ]),
              ),
            ),
        ]),
      ]),
    );
  }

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

  // Kliente dada (geser) bandeira destinu: muda pontu tuir dedu; hakotu dada = naran fatin + rota foun
  void _dadaDestinu(Offset delta) {
    final d = _destinu;
    if (d == null) return;
    final cam = _mapa.camera;
    setState(() => _destinu = cam.offsetToCrs(cam.getOffsetFromOrigin(d) + delta));
  }

  // Kliente dada pontu azul: fatin foti loos (GPS la muda tan to'o klik butaun "Uza GPS fali")
  void _dadaFoti(Offset delta) {
    final h = _hau;
    if (h == null) return;
    final cam = _mapa.camera;
    setState(() {
      _fotiManual = true;
      _hau = cam.offsetToCrs(cam.getOffsetFromOrigin(h) + delta);
    });
  }

  /// Fatin foti muda: rota ba destinu no rota driver sura fali
  Future<void> _fotiMuda() async {
    final h = _hau;
    if (h == null) return;
    if (_destinu != null) await _rotaDestinu.atualiza(h, _destinu!);
    if (_hili?.pozisaun != null) await _rotaOjek.atualiza(_hili!.pozisaun!, h);
    if (mounted) setState(() {});
  }

  void _uzaGps() {
    if (_gpsIkus == null) return;
    setState(() {
      _fotiManual = false;
      _hau = _gpsIkus;
    });
    _mapa.move(_hau!, 16);
    _fotiMuda();
  }

  Widget _infoFoti() => ValueListenableBuilder<double>(
        valueListenable: gpsMetru,
        builder: (context, metru, child) {
          final ladiak = !_fotiManual && metru > gpsMetruMaks;
          return Row(children: [
            Icon(ladiak ? Icons.gps_off : Icons.person_pin_circle, size: 20, color: ladiak ? Kor.mean : Kor.azul),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                _fotiManual
                    ? t('foti_manual', 'Fatin foti: ita tau rasik iha mapa.')
                    : ladiak
                        ? t('gps_ladiak', "Sinál GPS la di'ak. Dada pontu azul ba ita-nia fatin loos.")
                        : t('foti_dada_app', 'Pontu azul = fatin foti. Kaer (tahan) depois dada se la loos.'),
                style: TextStyle(fontSize: 12, color: ladiak ? Kor.mean : Kor.teksMamar),
              ),
            ),
            if (_fotiManual && _gpsIkus != null)
              TextButton(onPressed: _uzaGps, child: Text(t('uza_gps', 'Uza GPS fali'))),
          ]);
        },
      );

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
    var harukaHela = false; // butaun Haruka: klik dala ida de'it (la haruka pedidu dala rua)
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
          if (kareta != null) 'kareta_numero': kareta, // folin tuir merek kareta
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
            // Tekladu loke: kampu patokan la subar
            padding: EdgeInsets.fromLTRB(18, 18, 18, 12 + MediaQuery.viewInsetsOf(ctx).bottom),
            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Text(t('bokin_konfirma'), style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w800)),
              const SizedBox(height: 10),
              Row(children: [
                FotoRede(d.foto, size: 48, ikon: d.taksi ? Icons.local_taxi : Icons.two_wheeler),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(d.naran, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                    Text('${d.veikulu} · ${d.plat}', style: TextStyle(color: Kor.teksMamar)),
                  ]),
                ),
                Bintang(d.bintang),
              ]),
              const Divider(height: 22),
              Row(children: [
                Icon(Icons.flag, color: Kor.teks),
                const SizedBox(width: 8),
                Expanded(child: Text(_destinuNaran, style: const TextStyle(fontWeight: FontWeight.w600))),
              ]),
              const SizedBox(height: 12),
              TextField(
                controller: _patokan,
                maxLength: 150,
                textInputAction: TextInputAction.done,
                decoration: InputDecoration(
                  counterText: '',
                  prefixIcon: const Icon(Icons.signpost, color: Kor.azul),
                  labelText: t('lbl_patokan', 'Patokan ba driver (opsionál)'),
                  hintText: t('patokan_ezemplu', 'Ex: kios azul nia oin, besik igreja'),
                ),
              ),
              const SizedBox(height: 10),
              Text(t('tipu_viajen'), style: const TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 6),
              // Viajen 'Ba de'it' de'it (otomátiku); 'Ba no Fila' hasai ona
              Row(children: [
                const Icon(Icons.arrow_forward, color: Kor.matak, size: 20),
                const SizedBox(width: 6),
                Expanded(child: Text(t('ba_deit'))),
              ]),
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
                  onChanged: (v) {
                    setS(() => kareta = v);
                    kalkula(setS); // folin troka tuir merek kareta foun
                  },
                ),
              ],
              if (multaDeve > 0)
                Container(
                  margin: const EdgeInsets.only(top: 12),
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(color: Kor.dk(const Color(0xFFF8D7DA), const Color(0xFF3A1517)), borderRadius: BorderRadius.circular(8)),
                  child: Row(children: [
                    const Icon(Icons.warning_amber, color: Kor.mean),
                    const SizedBox(width: 6),
                    Expanded(
                        child: Text('${t('multa_deve_bokin')} ${folin(multaDeve)}',
                            style: TextStyle(color: Kor.dk(const Color(0xFF721C24), const Color(0xFFFECACA))))),
                  ]),
                ),
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(color: Kor.dk(const Color(0xFFD4EDDA), const Color(0xFF12301F)), borderRadius: BorderRadius.circular(14)),
                child: est == null
                    ? const Center(
                        child: SizedBox(height: 26, width: 26, child: CircularProgressIndicator(strokeWidth: 3)))
                    : Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                        Text('${t('distansia')}: ${teksDistansia(est!['distansia_total_km'] as num)}',
                            style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: Colors.black)),
                        const SizedBox(height: 6),
                        Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
                          Text(t('total_selu', 'Total selu'),
                              style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w800, color: Colors.black)),
                          Text(folin((est!['tarifa'] as num).toDouble()),
                              style: const TextStyle(fontSize: 32, fontWeight: FontWeight.w900, color: Colors.black)),
                        ]),
                      ]),
              ),
              const SizedBox(height: 14),
              ElevatedButton.icon(
                // Klik dala ida: kedas hatudu "haruka hela" (uza-na'in hatene butaun la'o, la klik fali)
                icon: harukaHela
                    ? const SizedBox(
                        width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                    : const Icon(Icons.send),
                label: Text(harukaHela ? t('haruka_hela', 'Haruka hela...') : t('haruka_bokin')),
                onPressed: est == null || harukaHela
                    ? null
                    : () async {
                        setS(() => harukaHela = true);
                        var koko = 0; // dala hira haruka ona
                        try {
                          // Sinyal lakon: koko fali automátiku to'o segundu 30 (server la simu pedidu dala rua)
                          final j = await Api.i.kokoFali(() {
                            koko++;
                            return Api.i.post('kliente/bokin/', {
                              'driver': d.id,
                              'jenis': d.kategoria,
                              if (kareta != null) 'kareta_numero': kareta,
                              'foti_lat': hau.latitude,
                              'foti_lng': hau.longitude,
                              'destinu_lat': dest.latitude,
                              'destinu_lng': dest.longitude,
                              'destinu_deskrisaun': _destinuNaran == '...' ? '' : _destinuNaran,
                              'patokan': _patokan.text.trim(),
                              'tipu_viajen': tipu,
                            });
                          });
                          if (ctx.mounted) Navigator.pop(ctx, Pedidu.fromJson(j));
                        } on ApiErro catch (e) {
                          // Koko fali, maibé pedidu dahuluk to'o ona server: foti pedidu ativu (la'ós erro)
                          if (e.kodigu == 'iha_pedidu_ativu' && koko > 1) {
                            try {
                              final l = await Api.i.get('pedidu/');
                              final ativu = (l['pedidu'] as List)
                                  .map((p) => Pedidu.fromJson((p as Map).cast()))
                                  .where((p) => p.ativu);
                              if (ativu.isNotEmpty && ctx.mounted) {
                                Navigator.pop(ctx, ativu.first);
                                return;
                              }
                            } catch (_) {}
                          }
                          if (ctx.mounted) Navigator.pop(ctx);
                          if (mounted) hatuduMensajem(context, e, erro: true);
                          _atualizaDriver();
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
    return _hotu.where((h) => h.bele && h.d.pozisaun != null && _driverLoos(h.d)).map((h) {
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
        toolbarHeight: 76, // logo boot liu atu haree klaru
        title: Row(children: [
          const Logo(size: 66),
          const SizedBox(width: 8),
          const Text('OJEK ONLINE'),
          const Spacer(),
          if (_ime != null)
            Column(crossAxisAlignment: CrossAxisAlignment.end, children: [
              Text(_ime!.naran.split(' ').first, style: const TextStyle(fontSize: 13)),
              Bintang(_ime!.bintang, size: 12),
            ]),
        ]),
        actions: const [IndikadorSinyal(), ChatIkonButaun(lalais: lalaisKliente), TrokaLianButaun()],
      ),
      // Menu okos (footer, hanesan web): menu hotu hanesan ikon + naran
      bottomNavigationBar: MenuOkos(items: _menu(), ativu: 0),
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
            onTap: (_, p) {
              _tauDestinu(p);
              // Zoom besik (±50 m) hodi kliente haree fatin loos no bele dada bandeira
              if (_mapa.camera.zoom < 18) _mapa.move(p, 18);
            },
          ),
          children: [
            const TileMapa(), // Mapa ka Satelite (butaun iha sorin)
            const TileNaranSatelite(),
            PolylineLayer(polylines: [
              if (_rotaDestinu.rota != null && _destinu != null)
                Polyline(points: _rotaDestinu.rota!.pontu, strokeWidth: 5, color: const Color(0xFF111827)),
              if (_rotaOjek.rota != null && _hili != null)
                Polyline(points: _rotaOjek.rota!.pontu, strokeWidth: 5, color: Kor.matak),
            ]),
            MarkerLayer(markers: [
              ..._markaDriver(),
              if (_destinu != null)
                markaDestinu(_destinu!,
                    naran: _destinuNaran, onDada: _dadaDestinu, onDadaHotu: () => _tauDestinu(_destinu!)),
              if (_hau != null) markaKliente(_hau!, onDada: _dadaFoti, onDadaHotu: _fotiMuda),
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
            backgroundColor: Kor.kaixa,
            onPressed: () => _hau == null ? null : _mapa.move(_hau!, 16),
            child: Icon(Icons.my_location, color: Kor.navyTeks),
          ),
        ),
        // Troka Mapa / Satelite
        Positioned(
          right: 12,
          bottom: MediaQuery.of(context).size.height * 0.36 + 52,
          child: const ButaunSatelite(),
        ),
        DraggableScrollableSheet(
          initialChildSize: 0.34,
          minChildSize: 0.2,
          maxChildSize: 0.92,
          builder: (context, scroll) => Material(
            elevation: 12,
            color: Kor.kaixa,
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
              color: Kor.kaixa,
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: Kor.dk(const Color(0xFFD5D8EA), const Color(0xFF343852)))),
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
                        leading: Icon(f.limoride ? Icons.star : Icons.place, color: f.limoride ? Kor.kinur : Kor.navyTeks),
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
    final tabela = _jenis == 'hotu' ? null : Tarifa.ba(_jenis);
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
        style: const ButtonStyle(
          visualDensity: VisualDensity.compact,
          padding: WidgetStatePropertyAll(EdgeInsets.symmetric(horizontal: 4)),
        ),
        segments: [
          ButtonSegment(value: 'hotu', label: labelKategoria(null, t('kategoria_hotu', 'Hotu'))),
          ButtonSegment(value: 'ojek_boot', label: labelKategoria('ojek_boot', t('motor_boot'))),
          ButtonSegment(value: 'ojek', label: labelKategoria('ojek', t('motor_kiik'))),
          ButtonSegment(value: 'taksi', label: labelKategoria('taksi', t('jenis_taksi', 'Kareta'))),
        ],
        selected: {_jenis},
        onSelectionChanged: (s) {
          setState(() {
            _jenis = s.first;
            _karetaNaran = '';
            _hili = null;
          });
          _rotaOjek.hamoos();
        },
      ),
      // Kareta: tabela tipu kareta (marka + kadeira) husi kareta ne'ebé online agora
      if (_jenis == 'taksi') _butaunNaranKareta(),
      if (_jenis == 'hotu')
        Padding(
          padding: const EdgeInsets.only(top: 6),
          child: Text(t('tarifa_tuir_driver'),
              textAlign: TextAlign.center, style: TextStyle(fontSize: 12.5, color: Kor.teksMamar)),
        ),
      if (tabela != null && tabela.teks().isNotEmpty)
        Padding(
          padding: const EdgeInsets.only(top: 6),
          child: Text('${t('tarifa')}: ${tabela.teks()}',
              textAlign: TextAlign.center, style: TextStyle(fontSize: 12.5, color: Kor.teksMamar)),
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
          decoration: BoxDecoration(color: Kor.dk(const Color(0xFFF8D7DA), const Color(0xFF3A1517)), borderRadius: BorderRadius.circular(8)),
          child: Text('${t('multa_deve_bokin')} ${folin(multaDeve)}', style: TextStyle(color: Kor.dk(const Color(0xFF721C24), const Color(0xFFFECACA)))),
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
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(
                '$_destinuNaran${_rotaDestinu.rota != null ? ' · ${t('rota_destinu')}: ${_rotaDestinu.rota!.teks}' : ''}',
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
              Text(t('destinu_dada', 'Kaer (tahan) bandeira, depois dada (geser) ba fatin loos'),
                  style: TextStyle(fontSize: 11, color: Kor.teksMamar)),
            ]),
          ),
          TextButton.icon(
            style: TextButton.styleFrom(foregroundColor: Kor.mean),
            onPressed: _hamoosDestinu,
            icon: const Icon(Icons.delete_outline, size: 20),
            label: Text(t('hamoos_destinu')),
          ),
        ]),
      if (_destinu != null) _folinDestinu()
      else
        Text(t('bokin_tandai_dahuluk'), textAlign: TextAlign.center, style: TextStyle(color: Kor.teksMamar)),
      if (_hau != null) ...[const SizedBox(height: 6), _infoFoti()],
      if (_hili != null && _destinu != null) ...[
        const SizedBox(height: 8),
        ElevatedButton.icon(onPressed: _konfirma, icon: const Icon(Icons.check), label: Text(t('haruka_bokin'))),
      ],
      // ---------- Lista status driver ----------
      const SizedBox(height: 16),
      Row(children: [
        Icon(Icons.info_outline, color: Kor.navyTeks),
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

  Widget _labelMotor(DriverMapa d) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
        decoration: BoxDecoration(color: d.boot ? Kor.navy : Kor.kinur, borderRadius: BorderRadius.circular(6)),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Icon(ikonKategoria(d.boot ? 'ojek_boot' : 'ojek'), size: 14, color: Colors.white),
          const SizedBox(width: 3),
          Text(d.boot ? t('motor_boot') : t('motor_kiik'), style: const TextStyle(color: Colors.white, fontSize: 11)),
        ]),
      );

  /// Lista status driver (hanesan web): bele bokin uluk, offline ikus
  List<Widget> _listaStatus() {
    if (_hotu.isEmpty) return [Text(t('la_iha_ojek'), style: TextStyle(color: Kor.teksMamar))];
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
                TextSpan(text: '  ${h.d.plat}', style: TextStyle(color: Kor.teksKinur, fontSize: 12)),
              ])),
            ),
            _status(h),
          ]),
        ),
      );
    }).toList();
  }

  /// Item menu okos. Pájina ne'ebé loke husi menu hetan menu okos hanesan (la lakon).
  List<MenuOkosItem> _menu() => [
        MenuOkosItem(Icons.map, t('menu_mapa'), _baMapa),
        MenuOkosItem(Icons.signal_cellular_alt, t('menu_driver_online'), () => _baMenu(1, _online())),
        MenuOkosItem(Icons.receipt_long, t('menu_pedidu_hau'), () => _baMenu(2, _istoria())),
        MenuOkosItem(Icons.forum, t('chat'), () => _baMenu(3, const ChatListaEkran(lalais: lalaisKliente))),
        MenuOkosItem(Icons.music_note, t('menu_nada'), () => _baMenu(4, const NadaEkran())),
        MenuOkosItem(Icons.person, t('menu_akun'), () => _baMenu(5, const PerfilEkran())),
        // Dadus Test: konta Kliente Test de'it (folin tuir kadeira, driver test)
        if (_ime?.email == emailKlienteTest)
          MenuOkosItem(Icons.science, t('menu_dadus_test'), () => _baMenu(6, const DadusTestEkran())),
        // Premiu (bintang): mosu de'it se admin ativa (ime.koin_ativu); iha okos liu atu menu seluk nia numeru la muda
        if (_ime?.koinAtivu == true)
          MenuOkosItem(Icons.card_giftcard, t('menu_koin'),
              () => _baMenu(_ime?.email == emailKlienteTest ? 7 : 6, const KoinEkran())),
        // Komentáriu / keixa: numeru tuir menu opsionál iha leten (Dadus Test, Premiu)
        MenuOkosItem(
            Icons.rate_review,
            t('menu_komentariu'),
            () => _baMenu(6 + (_ime?.email == emailKlienteTest ? 1 : 0) + (_ime?.koinAtivu == true ? 1 : 0),
                const KomentariuEkran())),
        MenuOkosItem(Icons.power_settings_new, t('menu_sai'), _sai),
      ];

  /// Loke pájina husi menu okos (menu hatudu nafatin iha okos, item [ativu] hili)
  Future<void> _baMenu(int ativu, Widget ekran) =>
      lokeHusiMenu(context, ModalRoute.of(context), ekran, MenuOkos(items: _menu(), ativu: ativu));

  /// Item Mapa: taka pájina menu ne'ebé loke hela, fila ba mapa
  void _baMapa() {
    final rota = ModalRoute.of(context);
    if (rota != null) Navigator.of(context).popUntil((r) => r == rota);
  }

  /// Driver Online: hili driver / kareta -> fila ba mapa ho driver ne'e hili (tandai destinu ka konfirma bokin)
  Widget _online() => DriverOnlineEkran(
        hau: _hau,
        onHili: (d, kareta) {
          _baMapa();
          _hiliDriver(d, kareta: kareta);
        },
      );

  Widget _istoria() => IstoriaEkran(
        multaDeve: _ime?.multaDeve ?? 0,
        onLoke: (ctx, p) => Navigator.push(ctx, MaterialPageRoute(builder: (_) => PediduEkran(pediduId: p.id))),
      );

  /// Sai (logout) husi menu okos
  Future<void> _sai() async {
    await Notif.logout();
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const TamaEkran()), (_) => false);
  }
}
