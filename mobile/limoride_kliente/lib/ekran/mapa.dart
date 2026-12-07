import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:limoride_core/limoride_core.dart';

import '../fatin.dart';
import 'pedidu.dart';
import 'perfil.dart';

/// Ekran prinsipál kliente: mapa ho driver online, Buka Otomátiku (modal driver besik liu),
/// Driver Besik (lista), tandai / buka / hamoos fatin destinu, konfirma tarifa no Bokin.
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
  List<DriverMapa> _driver = [];
  String _jenis = 'ojek';
  DriverMapa? _hili;
  LatLng? _destinu;
  String _destinuNaran = '';
  final _rotaDestinu = RotaCache(), _rotaOjek = RotaCache();
  bool _otoAutoOna = false;
  Ime? _ime;
  // Buka fatin
  final _buka = TextEditingController();
  List<Fatin> _rezultadu = [];
  Timer? _bukaTimer;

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
    // Pedidu la'o hela: loke kedas
    try {
      final j = await Api.i.get('pedidu/');
      final ativu = (j['pedidu'] as List).map((p) => Pedidu.fromJson((p as Map).cast())).where((p) => p.ativu);
      if (ativu.isNotEmpty && mounted) {
        _otoAutoOna = true;
        await Navigator.push(context, MaterialPageRoute(builder: (_) => PediduEkran(pediduId: ativu.first.id)));
      }
    } catch (_) {}
    Api.i.get('ime/').then((j) {
      if (mounted) setState(() => _ime = Ime.fromJson(j));
    }).catchError((_) {});
    final p = await pozisaunAgora();
    if (!mounted) return;
    if (p == null) {
      hatuduMensajem(context, 'Loke GPS no fó izin lokasaun atu bokin.', erro: true);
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

  Future<void> _atualizaDriver() async {
    final hau = _hau ?? const LatLng(Konfig.dililat, Konfig.dililng);
    try {
      final j = await Api.i.get('kliente/driver/',
          query: {'lat': '${hau.latitude}', 'lng': '${hau.longitude}', 'jenis': _jenis});
      final lista = (j['driver'] as List).map((d) => DriverMapa.fromJson((d as Map).cast())).toList();
      if (!mounted) return;
      setState(() => _driver = lista);
      // Driver ne'ebé hili la disponivel ona (ema seluk bokin / offline)
      if (_hili != null && !lista.any((d) => d.id == _hili!.id)) {
        setState(() => _hili = null);
        _rotaOjek.hamoos();
        hatuduMensajem(context, 'Driver ne\'ebé ita hili la disponivel ona. Hili seluk.', erro: true);
      } else if (_hili != null) {
        final d = lista.firstWhere((d) => d.id == _hili!.id);
        _hili = d;
        if (d.pozisaun != null && _hau != null) {
          final r = await _rotaOjek.atualiza(d.pozisaun!, _hau!);
          if (r != null && mounted) setState(() {});
        }
      }
      // Driver besik liu deteta ona: modal mosu kedas (dala ida)
      if (!_otoAutoOna && _hau != null && lista.isNotEmpty && _hili == null) {
        _otoAutoOna = true;
        _bukaOtomatiku();
      }
    } catch (_) {}
  }

  // ---------- Hili driver ----------

  /// Modal: driver besik liu (foto, naran, distansia, minutu to'o) + bunyi. "Buka seluk" = besik tuir mai.
  Future<void> _bukaOtomatiku() async {
    if (_hau == null) {
      hatuduMensajem(context, 'Hein GPS... loke GPS no fó izin lokasaun.', erro: true);
      return;
    }
    if (_driver.isEmpty) {
      hatuduMensajem(context, 'Agora la iha driver online ne\'ebé bele bokin.', erro: true);
      return;
    }
    Nada.tokaDalaIda();
    final lista = List<DriverMapa>.from(_driver);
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
            decoration: const BoxDecoration(
              color: Kor.matak,
              borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
            ),
            child: const Row(children: [
              Icon(Icons.bolt, color: Colors.white),
              SizedBox(width: 8),
              Expanded(child: Text('Driver besik liu hetan ona!',
                  style: TextStyle(color: Colors.white, fontSize: 17, fontWeight: FontWeight.w800))),
            ]),
          ),
          content: Column(mainAxisSize: MainAxisSize.min, children: [
            FotoRede(d.foto, size: 96, ikon: d.taksi ? Icons.local_taxi : Icons.two_wheeler, kor: Kor.matak),
            const SizedBox(height: 10),
            Text(d.naran, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
            Text('${d.veikulu} · ${d.plat}', style: const TextStyle(color: Colors.black54)),
            const SizedBox(height: 6),
            Bintang(d.bintang, size: 18),
            const SizedBox(height: 12),
            Wrap(spacing: 8, children: [
              Chip(avatar: const Icon(Icons.route, size: 18), label: Text(km(d.km))),
              Chip(avatar: const Icon(Icons.schedule, size: 18), label: Text("To'o $minutu min")),
            ]),
            const SizedBox(height: 6),
            const Text("Klik 'Tandai fatin & Bokin', depois toka fatin ne'ebé ita atu ba iha mapa.",
                textAlign: TextAlign.center, style: TextStyle(color: Colors.black54, fontSize: 13)),
          ]),
          actions: [
            if (lista.length > 1)
              TextButton.icon(
                icon: const Icon(Icons.refresh),
                label: const Text('Buka seluk'),
                onPressed: () {
                  Nada.tokaDalaIda();
                  setS(() => idx = (idx + 1) % lista.length);
                },
              ),
            FilledButton.icon(
              style: FilledButton.styleFrom(backgroundColor: Kor.matak),
              icon: const Icon(Icons.place),
              label: const Text('Tandai fatin & Bokin'),
              onPressed: () => Navigator.pop(ctx, d),
            ),
          ],
        );
      }),
    );
    if (hili != null) _hiliDriver(hili);
  }

  void _listaBesik() {
    if (_driver.isEmpty) {
      hatuduMensajem(context, 'Agora la iha driver online ne\'ebé bele bokin.', erro: true);
      return;
    }
    showModalBottomSheet(
      context: context,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (ctx) => SafeArea(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          const Padding(
            padding: EdgeInsets.all(14),
            child: Text('Driver besik liu', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
          ),
          ..._driver.take(5).toList().asMap().entries.map((e) {
            final d = e.value;
            return ListTile(
              leading: FotoRede(d.foto, size: 46, ikon: d.taksi ? Icons.local_taxi : Icons.two_wheeler),
              title: Row(children: [
                Flexible(child: Text(d.naran, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700))),
                const SizedBox(width: 6),
                Bintang(d.bintang, size: 13),
              ]),
              subtitle: Text('${d.plat} · ${km(d.km)}'),
              trailing: FilledButton(
                onPressed: () {
                  Navigator.pop(ctx);
                  _hiliDriver(d);
                },
                child: const Text('Hili'),
              ),
            );
          }),
          const SizedBox(height: 8),
        ]),
      ),
    );
  }

  Future<void> _hiliDriver(DriverMapa d) async {
    setState(() => _hili = d);
    if (d.pozisaun != null && _hau != null) {
      await _rotaOjek.atualiza(d.pozisaun!, _hau!);
      if (!mounted) return;
      setState(() {});
      fitPontu(_mapa, [d.pozisaun!, _hau!, if (_destinu != null) _destinu!]);
    }
    if (_destinu == null) {
      hatuduMensajem(context, 'Toka mapa (ka buka naran fatin) ba fatin ne\'ebé ita atu ba.');
    } else {
      _konfirma();
    }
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
      if (mounted && _destinu == p) setState(() => _destinuNaran = n.isEmpty ? 'Fatin ne\'ebé tandai' : n);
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
    var tipu = 'ba_deit';
    var kareta = d.kareta.isNotEmpty ? d.kareta.first.numero : null;
    Map<String, dynamic>? est;
    var hahuOna = false;

    Future<void> kalkula(void Function(void Function()) setS) async {
      // Bottom sheet bele taka ona molok server hatán: setState la bele falla
      void aman(void Function() fn) {
        try {
          setS(fn);
        } catch (_) {}
      }

      aman(() => est = null);
      try {
        final j = await Api.i.post('kliente/estimasaun/', {
          'foti_lat': hau.latitude, 'foti_lng': hau.longitude,
          'destinu_lat': dest.latitude, 'destinu_lng': dest.longitude,
          'tipu_viajen': tipu, 'jenis': d.jenis,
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
        // Tarifa kalkula dala dahuluk depois ekran mosu (la bele setState durante build)
        if (!hahuOna) {
          hahuOna = true;
          WidgetsBinding.instance.addPostFrameCallback((_) => kalkula(setS));
        }
        return SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(18, 18, 18, 12),
            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              const Text('Konfirma bokin', style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800)),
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
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'ba_deit', label: Text("Ba de'it"), icon: Icon(Icons.arrow_forward)),
                  ButtonSegment(value: 'ba_fila', label: Text('Ba no fila'), icon: Icon(Icons.sync_alt)),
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
                  value: kareta,
                  decoration: const InputDecoration(labelText: 'Hili kareta'),
                  items: d.kareta
                      .map((k) => DropdownMenuItem(value: k.numero, child: Text('${k.merek} · ${k.plat} (${k.kadeira} kadeira)')))
                      .toList(),
                  onChanged: (v) => setS(() => kareta = v),
                ),
              ],
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(color: Kor.fundu, borderRadius: BorderRadius.circular(14)),
                child: est == null
                    ? const Center(child: SizedBox(height: 26, width: 26, child: CircularProgressIndicator(strokeWidth: 3)))
                    : Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
                        Text('${(est!['distansia_total_km'] as num).toStringAsFixed(2)} km',
                            style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
                        Text(folin((est!['tarifa'] as num).toDouble()),
                            style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w900, color: Kor.navy)),
                      ]),
              ),
              const SizedBox(height: 14),
              ElevatedButton.icon(
                icon: const Icon(Icons.send),
                label: const Text('Haruka Bokin'),
                onPressed: est == null
                    ? null
                    : () async {
                        try {
                          final j = await Api.i.post('kliente/bokin/', {
                            'driver': d.id,
                            'jenis': d.jenis,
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
              TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Troka destinu')),
            ]),
          ),
        );
      }),
    );
    if (pedidu == null || !mounted) return;
    await Navigator.push(context, MaterialPageRoute(builder: (_) => PediduEkran(pediduId: pedidu.id)));
    // Fila husi pedidu: hahú fali
    if (!mounted) return;
    setState(() => _hili = null);
    _rotaOjek.hamoos();
    _hamoosDestinu();
    _atualizaDriver();
  }

  // ---------- UI ----------

  /// Driver iha fatin hanesan: fahe pontu (la kumpul) atu kliente bele hili
  List<Marker> _markaDriver() {
    final grupu = <String, int>{};
    return _driver.where((d) => d.pozisaun != null).map((d) {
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
          kor: hili ? Kor.laranja : Kor.matak,
          naran: d.naran.split(' ').first,
          onTap: () => _hiliDriver(d));
    }).toList();
  }

  @override
  Widget build(BuildContext context) {
    final hau = _hau ?? const LatLng(Konfig.dililat, Konfig.dililng);
    return Scaffold(
      appBar: AppBar(
        title: Row(children: [
          const Logo(size: 30),
          const SizedBox(width: 10),
          const Text('LIMORIDE'),
          const Spacer(),
          if (_ime != null)
            Column(crossAxisAlignment: CrossAxisAlignment.end, children: [
              Text(_ime!.naran.split(' ').first, style: const TextStyle(fontSize: 13)),
              Bintang(_ime!.bintang, size: 13),
            ]),
        ]),
      ),
      drawer: _menu(),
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
        // Buka fatin destinu
        Positioned(
          top: 10,
          left: 10,
          right: 10,
          child: Column(children: [
            Material(
              elevation: 4,
              borderRadius: BorderRadius.circular(14),
              child: TextField(
                controller: _buka,
                onChanged: _bukaMuda,
                decoration: InputDecoration(
                  hintText: 'Buka fatin ba (ex: Aimutin)',
                  prefixIcon: const Icon(Icons.search),
                  suffixIcon: _buka.text.isEmpty
                      ? null
                      : IconButton(icon: const Icon(Icons.close), onPressed: () => setState(() {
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
          ]),
        ),
        // Butaun ba ita-nia lokasaun
        Positioned(
          right: 12,
          bottom: 250,
          child: FloatingActionButton.small(
            heroTag: 'hau',
            backgroundColor: Colors.white,
            onPressed: () => _hau == null ? null : _mapa.move(_hau!, 16),
            child: const Icon(Icons.my_location, color: Kor.navy),
          ),
        ),
        Positioned(left: 0, right: 0, bottom: 0, child: _panel()),
      ]),
    );
  }

  Widget _panel() {
    return Material(
      elevation: 10,
      color: Colors.white,
      borderRadius: const BorderRadius.vertical(top: Radius.circular(22)),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
          child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'ojek', label: Text('Motor'), icon: Icon(Icons.two_wheeler)),
                ButtonSegment(value: 'taksi', label: Text('Kareta'), icon: Icon(Icons.local_taxi)),
              ],
              selected: {_jenis},
              onSelectionChanged: (s) {
                setState(() {
                  _jenis = s.first;
                  _hili = null;
                  _driver = [];
                });
                _rotaOjek.hamoos();
                _atualizaDriver();
              },
            ),
            const SizedBox(height: 10),
            Row(children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: _listaBesik,
                  icon: const Icon(Icons.near_me),
                  label: Text('Driver Besik (${_driver.length})'),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(backgroundColor: Kor.matak),
                  onPressed: _bukaOtomatiku,
                  icon: const Icon(Icons.bolt),
                  label: const Text('Buka Otomátiku'),
                ),
              ),
            ]),
            if (_hili != null) ...[
              const SizedBox(height: 10),
              Row(children: [
                FotoRede(_hili!.foto, size: 40, ikon: _hili!.taksi ? Icons.local_taxi : Icons.two_wheeler),
                const SizedBox(width: 10),
                Expanded(
                  child: Text('${_hili!.naran} · ${km(_hili!.km)}'
                      '${_rotaOjek.rota != null ? ' · ${_rotaOjek.rota!.minutu} min' : ''}',
                      style: const TextStyle(fontWeight: FontWeight.w700)),
                ),
                IconButton(
                  tooltip: 'Kansela hili',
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
                    '$_destinuNaran${_rotaDestinu.rota != null ? ' · ${_rotaDestinu.rota!.teks}' : ''}',
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                TextButton.icon(
                  style: TextButton.styleFrom(foregroundColor: Kor.mean),
                  onPressed: _hamoosDestinu,
                  icon: const Icon(Icons.delete_outline, size: 20),
                  label: const Text('Hamoos'),
                ),
              ])
            else
              const Text("Toka mapa ka buka naran fatin ne'ebé ita atu ba.",
                  textAlign: TextAlign.center, style: TextStyle(color: Colors.black54)),
            if (_hili != null && _destinu != null) ...[
              const SizedBox(height: 8),
              ElevatedButton.icon(onPressed: _konfirma, icon: const Icon(Icons.check), label: const Text('Haree tarifa & Bokin')),
            ],
          ]),
        ),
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
            Text(_ime?.naran ?? 'LIMORIDE',
                style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.w700)),
            if (_ime != null)
              Row(children: [
                Bintang(_ime!.bintang, size: 15),
                const SizedBox(width: 6),
                Text('${_ime!.viajenTinan} viajen', style: const TextStyle(color: Colors.white70)),
              ]),
          ]),
        ),
        ListTile(
          leading: const Icon(Icons.history),
          title: const Text('Istória viajen'),
          onTap: () {
            Navigator.pop(context);
            Navigator.push(context, MaterialPageRoute(
              builder: (_) => IstoriaEkran(
                onLoke: (ctx, p) => Navigator.push(ctx, MaterialPageRoute(builder: (_) => PediduEkran(pediduId: p.id))),
              ),
            ));
          },
        ),
        ListTile(
          leading: const Icon(Icons.person),
          title: const Text('Ita-nia konta'),
          onTap: () {
            Navigator.pop(context);
            Navigator.push(context, MaterialPageRoute(builder: (_) => const PerfilEkran()));
          },
        ),
      ]),
    );
  }
}
