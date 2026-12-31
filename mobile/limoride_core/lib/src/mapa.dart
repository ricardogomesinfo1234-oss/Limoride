import 'dart:ui' as ui;
import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:dio_cache_interceptor/dio_cache_interceptor.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_map_cache/flutter_map_cache.dart';
import 'package:http_cache_file_store/http_cache_file_store.dart';
import 'package:http/http.dart' as http;
import 'package:latlong2/latlong.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';
import 'tarifa.dart';

/// Cache mapa iha telemovel: mapa (no satelite) ne'ebé ita haree ona rai iha HP to'o loron 30.
/// Sinyal lakon: mapa sei mosu husi cache (la mosu mutin). Karrega dala ida iha main() molok runApp.
class CacheMapa {
  static CacheStore? _store;

  static Future<void> karrega() async {
    try {
      final dir = await getApplicationCacheDirectory();
      _store = FileCacheStore('${dir.path}/mapa_tile');
    } catch (_) {
      _store = null; // la bele kria cache: mapa uza internet hanesan uluk
    }
  }

  /// Provider tile: ho cache (se iha) ka internet de'it
  static TileProvider provider() {
    final store = _store;
    if (store == null) return NetworkTileProvider();
    return CachedTileProvider(store: store, maxStale: const Duration(days: 30));
  }

  /// Provider tile Google: header aplikasaun (key kunci ba LIMORIDE); cache tuir regra Google (Cache-Control)
  static TileProvider providerGoogle(Map<String, String> headers) {
    final store = _store;
    if (store == null) return NetworkTileProvider(headers: headers);
    return CachedTileProvider(store: store, headers: headers, cachePolicy: CachePolicy.request);
  }
}

/// Peta foun liu (Esri satelite Dili = 2020): Google (mapa + satelite) ka Mapbox (satelite de'it; mapa hela OSM).
/// Server fó URL tile (api/v1/peta/).
/// Server la iha key / Google falla: null -> OpenStreetMap / Esri hanesan uluk.
class PetaGoogle {
  static final konfig = ValueNotifier<Map<String, dynamic>?>(null);
  static String _pakote = '';

  static bool _validu(Map<String, dynamic>? j) =>
      j != null && j['google'] == true && (j['mapa'] == null || j['mapa'] is String) && j['satelite'] is String &&
      ((j['expiry'] as num?) ?? 0) * 1000 > DateTime.now().millisecondsSinceEpoch + 3600 * 1000;

  static Future<void> karrega() async {
    try {
      _pakote = (await PackageInfo.fromPlatform()).packageName;
    } catch (_) {}
    SharedPreferences? p;
    try {
      p = await SharedPreferences.getInstance();
      final rai = p.getString('peta_google');
      final j = rai == null ? null : (jsonDecode(rai) as Map).cast<String, dynamic>();
      if (_validu(j)) konfig.value = j;
    } catch (_) {}
    try {
      final j = await Api.i.get('peta/');
      if (_validu(j)) {
        konfig.value = j;
        await p?.setString('peta_google', jsonEncode(j));
      } else {
        konfig.value = null;
        await p?.remove('peta_google');
      }
    } catch (_) {} // la iha internet: uza konfigurasaun rai ona (se sei validu)
  }

  static Map<String, String> get headers => {
        if (_pakote.isNotEmpty) 'X-Android-Package': _pakote,
        if (konfig.value?['android_cert'] is String) 'X-Android-Cert': konfig.value!['android_cert'] as String,
      };
}

/// Layer mapa OpenStreetMap
TileLayer tileOsm() => TileLayer(
      urlTemplate: Konfig.tileUrl,
      userAgentPackageName: Konfig.userAgent,
      tileProvider: CacheMapa.provider(),
      maxNativeZoom: 19,
      maxZoom: 20,
    );

/// Tipu mapa kliente: Mapa (OpenStreetMap) ka Satelite (Esri). Hili ikus rai iha telemovel.
class TipuMapa {
  static final satelite = ValueNotifier<bool>(false);

  static Future<void> karrega() async {
    try {
      final p = await SharedPreferences.getInstance();
      satelite.value = p.getBool('mapa_satelite') ?? false;
    } catch (_) {}
  }

  static Future<void> troka() async {
    satelite.value = !satelite.value;
    try {
      final p = await SharedPreferences.getInstance();
      await p.setBool('mapa_satelite', satelite.value);
    } catch (_) {}
  }
}

/// Layer mapa tuir TipuMapa: Mapa (OSM) ka Satelite + naran fatin. Uza iha FlutterMap children (troka tileOsm()).
/// Peta Google iha: Google iha leten (foun liu); tile Google falla -> mapa grátis iha okos mak mosu.
class TileMapa extends StatelessWidget {
  const TileMapa({super.key});

  @override
  Widget build(BuildContext context) => ValueListenableBuilder<Map<String, dynamic>?>(
        valueListenable: PetaGoogle.konfig,
        builder: (_, google, __) => ValueListenableBuilder<bool>(
          valueListenable: TipuMapa.satelite,
          builder: (_, sat, __) {
            final gratis = sat
                ? TileLayer(
                    key: const ValueKey('satelite'),
                    urlTemplate: Konfig.tileSatelite,
                    userAgentPackageName: Konfig.userAgent,
                    tileProvider: CacheMapa.provider(),
                    maxNativeZoom: 18,
                    maxZoom: 20, // zoom besik liu (±50 m) hodi tandai fatin loos
                  )
                : tileOsm();
            final url = google?[sat ? 'satelite' : 'mapa'];
            if (url is! String) return gratis;
            return Stack(children: [
              gratis,
              TileLayer(
                key: ValueKey('google_$sat'),
                urlTemplate: url,
                userAgentPackageName: Konfig.userAgent,
                tileProvider: CacheMapa.providerGoogle(PetaGoogle.headers),
                maxNativeZoom: 20,
                maxZoom: 20,
              ),
              IgnorePointer(
                child: Align(
                  alignment: Alignment.bottomLeft,
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(6, 0, 0, 4),
                    child: Text((google?['atribuisaun'] as String?) ?? 'Google',
                        style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: Colors.white,
                            shadows: [Shadow(blurRadius: 3, color: Colors.black87)])),
                  ),
                ),
              ),
            ]);
          },
        ),
      );
}

/// Naran fatin iha leten mapa satelite (mapa normal: la hatudu)
class TileNaranSatelite extends StatelessWidget {
  const TileNaranSatelite({super.key});

  @override
  Widget build(BuildContext context) => ValueListenableBuilder<Map<String, dynamic>?>(
        valueListenable: PetaGoogle.konfig, // satelite Google iha naran dalan ona
        builder: (_, google, __) => ValueListenableBuilder<bool>(
        valueListenable: TipuMapa.satelite,
        builder: (_, sat, __) => sat && google == null
            ? TileLayer(
                key: const ValueKey('naran'),
                urlTemplate: Konfig.tileNaranFatin,
                userAgentPackageName: Konfig.userAgent,
                tileProvider: CacheMapa.provider(),
                maxNativeZoom: 18,
                maxZoom: 20, // zoom besik liu (±50 m) hodi tandai fatin loos
              )
            : const SizedBox.shrink(),
        ),
      );
}

/// Butaun troka Mapa / Satelite (ikon globu = satelite, ikon mapa = fila ba mapa normal)
class ButaunSatelite extends StatelessWidget {
  final String heroTag;
  const ButaunSatelite({super.key, this.heroTag = 'satelite'});

  @override
  Widget build(BuildContext context) => ValueListenableBuilder<bool>(
        valueListenable: TipuMapa.satelite,
        builder: (_, sat, __) => FloatingActionButton.small(
          heroTag: heroTag,
          backgroundColor: sat ? Kor.navy : Kor.kaixa,
          tooltip: sat ? t('mapa_normal', 'Mapa') : t('mapa_satelite', 'Satelite'),
          onPressed: TipuMapa.troka,
          child: Icon(sat ? Icons.map : Icons.satellite_alt, color: sat ? Colors.white : Kor.navyTeks),
        ),
      );
}

/// Distansia liña-lurus (km)
double distansiaKm(LatLng a, LatLng b) => const Distance().as(LengthUnit.Meter, a, b) / 1000;

/// Instrusaun dalan ida (hanesan panel instrusaun iha mapa driver web): lisuk karuk / loos, la'o tuir...
class Passu {
  final String teks;
  final IconData ikon;
  final double metru;
  final String tipu; // los / karuk / loos / karuk_uitoan / loos_uitoan / fila / rotunda / to_o / hahu (voz)
  final LatLng? pontu; // fatin lisuk
  const Passu(this.teks, this.ikon, this.metru, [this.tipu = 'los', this.pontu]);
}

/// Rezultadu rota OSRM: pontu sira + km + minutu + instrusaun dalan
class Rota {
  final List<LatLng> pontu;
  final double km;
  final int minutu;
  final bool loos; // false = liña-lurus (OSRM la hatán)
  final List<Passu> passu;
  const Rota(this.pontu, this.km, this.minutu, this.loos, [this.passu = const []]);

  String get teks => '${teksDistansia(km)} · $minutu min';   // 350 m / 1.25 km
}

/// Rota tuir dalan (OSRM). Falla: liña-lurus (~25 km/oras).
Future<Rota> buskaRota(LatLng husi, LatLng ba) async {
  final url = '${Konfig.osrmUrl}${husi.longitude},${husi.latitude};${ba.longitude},${ba.latitude}'
      '?overview=full&geometries=geojson&steps=true';
  try {
    final r = await http.get(Uri.parse(url), headers: {'User-Agent': Konfig.userAgent}).timeout(const Duration(seconds: 12));
    final j = jsonDecode(r.body) as Map<String, dynamic>;
    if (j['code'] == 'Ok' && (j['routes'] as List).isNotEmpty) {
      final rota = (j['routes'] as List).first as Map<String, dynamic>;
      final koord = ((rota['geometry'] as Map)['coordinates'] as List)
          .map((c) => LatLng((c[1] as num).toDouble(), (c[0] as num).toDouble()))
          .toList();
      final passu = <Passu>[];
      for (final leg in (rota['legs'] as List? ?? [])) {
        for (final s in ((leg as Map)['steps'] as List? ?? [])) {
          passu.add(_passu((s as Map).cast<String, dynamic>()));
        }
      }
      return Rota(koord, (rota['distance'] as num) / 1000, math.max(1, ((rota['duration'] as num) / 60).round()), true,
          passu);
    }
  } catch (_) {}
  final k = distansiaKm(husi, ba);
  return Rota([husi, ba], k, math.max(1, (k / 25 * 60).round()), false);
}

/// Instrusaun OSRM -> testu (disionáriu) + ikon
Passu _passu(Map<String, dynamic> s) {
  final m = (s['maneuver'] as Map?)?.cast<String, dynamic>() ?? {};
  final tipu = '${m['type'] ?? ''}';
  final mod = '${m['modifier'] ?? ''}';
  final dalan = '${s['name'] ?? ''}';
  final metru = ((s['distance'] as num?) ?? 0).toDouble();
  final loc = m['location'] as List?;
  final pontu = loc == null ? null : LatLng((loc[1] as num).toDouble(), (loc[0] as num).toDouble());
  IconData ikon = Icons.straight;
  String teks;
  String tv = 'los';
  if (tipu == 'depart') {
    teks = t('app_dalan_hahu', 'Hahu');
    ikon = Icons.navigation;
    tv = 'hahu';
  } else if (tipu == 'arrive') {
    teks = t('app_dalan_to_o', "To'o ona");
    ikon = Icons.flag;
    tv = 'to_o';
  } else if (tipu == 'roundabout' || tipu == 'rotary') {
    teks = t('app_dalan_rotunda', 'Tama rotunda');
    ikon = Icons.roundabout_right;
    tv = 'rotunda';
  } else if (mod.contains('uturn')) {
    teks = t('app_dalan_fila', 'Fila (U-turn)');
    ikon = Icons.u_turn_left;
    tv = 'fila';
  } else if (mod.contains('left')) {
    final uitoan = mod.contains('slight');
    teks = uitoan ? t('app_dalan_karuk_uitoan', 'Lisuk karuk uitoan') : t('app_dalan_karuk', 'Lisuk karuk');
    ikon = uitoan ? Icons.turn_slight_left : Icons.turn_left;
    tv = uitoan ? 'karuk_uitoan' : 'karuk';
  } else if (mod.contains('right')) {
    final uitoan = mod.contains('slight');
    teks = uitoan ? t('app_dalan_loos_uitoan', 'Lisuk loos uitoan') : t('app_dalan_loos', 'Lisuk loos');
    ikon = uitoan ? Icons.turn_slight_right : Icons.turn_right;
    tv = uitoan ? 'loos_uitoan' : 'loos';
  } else {
    teks = t('app_dalan_tuir', "La'o tuir");
  }
  if (dalan.isNotEmpty && tipu != 'arrive') teks = '$teks · $dalan';
  return Passu(teks, ikon, metru, tv, pontu);
}

/// Rota ne'ebé husu fali de'it se pontu muda liu 50 m (OSRM públiku la hakarak pedidu barak)
class RotaCache {
  LatLng? _husi, _ba;
  Rota? rota;

  Future<Rota?> atualiza(LatLng husi, LatLng ba) async {
    if (rota != null && _husi != null && _ba != null &&
        distansiaKm(_husi!, husi) < 0.05 && distansiaKm(_ba!, ba) < 0.05) {
      return null; // la muda
    }
    _husi = husi;
    _ba = ba;
    rota = await buskaRota(husi, ba);
    return rota;
  }

  void hamoos() {
    _husi = _ba = null;
    rota = null;
  }
}

/// Pontu bulat ho ikon (kliente, destinu, ojek).
/// kedip = true: anel kór hanesan pontu habelar no lakon (hanesan CSS ojek-kedip iha web) -> kliente hatene driver ativu.
class PontuMapa extends StatefulWidget {
  /// Altura ujun pin (iha okos bulat) maksimu: mapa zoom dook
  static const double ujunMaks = 42;

  /// Naruk ujun pin tuir zoom: besik = 18, klean = 28, dook = 42 (hanesan web ujunPin)
  static double ujunZoom(double zoom) => zoom >= 15 ? 18 : (zoom >= 13 ? 28 : ujunMaks);

  final Color kor;
  final IconData ikon;
  final double size;
  final String? label;
  final bool kedip;
  /// pin = true: forma pin (bulat ho ujun lancip iha okos, ujun = fatin loos). Kór la muda.
  final bool pin;
  const PontuMapa(
      {super.key,
      required this.kor,
      required this.ikon,
      this.size = 40,
      this.label,
      this.kedip = false,
      this.pin = false});

  @override
  State<PontuMapa> createState() => _PontuMapaState();
}

/// Ujun lancip pin: triángulu kór estadu (hanesan anel bulat)
class _UjunPin extends CustomPainter {
  final Color kor;
  _UjunPin(this.kor);

  @override
  void paint(Canvas canvas, Size s) {
    final ujun = ui.Path()
      ..moveTo(0, 0)
      ..lineTo(s.width, 0)
      ..lineTo(s.width / 2, s.height)
      ..close();
    canvas.drawShadow(ujun, Colors.black, 2, false);
    canvas.drawPath(ujun, Paint()..color = kor);
  }

  @override
  bool shouldRepaint(_UjunPin uluk) => uluk.kor != kor;
}

class _PontuMapaState extends State<PontuMapa> with SingleTickerProviderStateMixin {
  AnimationController? _anim;

  @override
  void initState() {
    super.initState();
    _sincroniza();
  }

  @override
  void didUpdateWidget(PontuMapa uluk) {
    super.didUpdateWidget(uluk);
    if (uluk.kedip != widget.kedip) _sincroniza();
  }

  void _sincroniza() {
    if (widget.kedip && _anim == null) {
      _anim = AnimationController(vsync: this, duration: const Duration(milliseconds: 1500))..repeat();
    } else if (!widget.kedip && _anim != null) {
      _anim!.dispose();
      _anim = null;
    }
  }

  @override
  void dispose() {
    _anim?.dispose();
    super.dispose();
  }

  Widget _bulat(double v) {
    // Hanesan web: 0-70% anel habelar to'o 18px no lakon; 70-100% hein
    final t = (v / 0.7).clamp(0.0, 1.0);
    return Container(
      width: widget.size,
      height: widget.size,
      decoration: BoxDecoration(
        // Pin: bulat mutin ho anel kór estadu no ikon metan (hanesan web). Seluk: bulat kór ho ikon mutin.
        color: widget.pin ? Colors.white : widget.kor,
        shape: BoxShape.circle,
        border: Border.all(color: widget.pin ? widget.kor : Colors.white, width: widget.size < 36 && !widget.pin ? 2 : 3),
        boxShadow: [
          if (_anim != null && v < 0.7)
            BoxShadow(color: widget.kor.withValues(alpha: 0.75 * (1 - t)), spreadRadius: widget.size * 0.4 * t),
          const BoxShadow(color: Colors.black38, blurRadius: 6, offset: Offset(0, 2)),
        ],
      ),
      child: !widget.pin
          ? Icon(widget.ikon, color: Colors.white, size: widget.size * 0.52)
          : widget.ikon == Icons.two_wheeler // ema sa'e motor
              ? Padding(
                  padding: EdgeInsets.all(widget.size * 0.08),
                  child: Image.asset('assets/ikon/motor_ema.png', package: 'limoride_core', filterQuality: FilterQuality.medium),
                )
              : Icon(widget.ikon, color: const Color(0xFF111111), size: widget.size * 0.55),
    );
  }

  @override
  Widget build(BuildContext context) {
    final label = widget.label;
    final anim = _anim;
    // Telemovel ho "hamenus animasaun" ativu: la kedip
    final bulat = anim == null || MediaQuery.of(context).disableAnimations
        ? _bulat(1)
        : AnimatedBuilder(animation: anim, builder: (_, _x) => _bulat(anim.value));
    // Ujun naruk liu bainhira mapa zoom dook (fatin loos driver klaru)
    final ujun = widget.pin ? PontuMapa.ujunZoom(MapCamera.maybeOf(context)?.zoom ?? 15) : 0.0;
    final pontu = !widget.pin
        ? bulat
        : SizedBox(
            width: widget.size,
            height: widget.size + ujun,
            child: Stack(clipBehavior: Clip.none, alignment: Alignment.topCenter, children: [
              Positioned(
                top: widget.size - 4,
                child: CustomPaint(size: Size(widget.size * 0.45, ujun + 4), painter: _UjunPin(widget.kor)),
              ),
              bulat,
            ]),
          );
    if (label == null || label.isEmpty) return pontu;
    return Column(mainAxisSize: MainAxisSize.min, children: [
      Container(
        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(8),
            boxShadow: const [BoxShadow(color: Colors.black26, blurRadius: 3)]),
        child: Text(label, maxLines: 1, overflow: TextOverflow.ellipsis,
            style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
      ),
      const SizedBox(height: 2),
      pontu,
    ]);
  }
}

/// Marker kliente (azul, 22: ki'ik liu pin driver atu driver klaru) / destinu (metan, bandeira) / ojek tuir jenis
/// onDada / onDadaHotu (opsional): kliente bele dada pontu ba fatin foti loos
Marker markaKliente(LatLng p, {bool tula = false, ValueChanged<Offset>? onDada, VoidCallback? onDadaHotu}) => Marker(
      point: p,
      width: tula ? 28 : 26,
      height: tula ? 28 : 26,
      // Kliente sa'e ona: pontu kiik iha kanto kendaraan
      alignment: tula ? const Alignment(-1.6, 1.6) : Alignment.center,
      child: onDada == null
          ? PontuMapa(kor: Kor.azul, ikon: Icons.person, size: tula ? 26 : 22)
          : _PontuDada(
              onDada: onDada,
              onDadaHotu: onDadaHotu,
              child: const PontuMapa(kor: Kor.azul, ikon: Icons.person, size: 22),
            ),
    );

/// onDada / onDadaHotu (opsional): kliente bele dada (geser) bandeira ba fatin loos
Marker markaDestinu(LatLng p, {String naran = '', ValueChanged<Offset>? onDada, VoidCallback? onDadaHotu}) => Marker(
      point: p,
      width: 150,
      height: naran.isEmpty ? 44 : 70,
      alignment: Alignment.topCenter,
      child: onDada == null
          ? PontuMapa(kor: const Color(0xFF111827), ikon: Icons.flag, label: naran)
          : _PontuDada(
              onDada: onDada,
              onDadaHotu: onDadaHotu,
              child: PontuMapa(kor: const Color(0xFF111827), ikon: Icons.flag, label: naran),
            ),
    );

/// Pontu (bandeira destinu / kliente) ne'ebé bele dada: kaer (tahan) uitoan, depois dada (mapa la muda)
class _PontuDada extends StatefulWidget {
  final Widget child;
  final ValueChanged<Offset> onDada;
  final VoidCallback? onDadaHotu;
  const _PontuDada({required this.child, required this.onDada, this.onDadaHotu});

  @override
  State<_PontuDada> createState() => _PontuDadaState();
}

class _PontuDadaState extends State<_PontuDada> {
  Offset _ikus = Offset.zero;
  bool _dada = false;

  @override
  Widget build(BuildContext context) => GestureDetector(
        behavior: HitTestBehavior.opaque,
        onLongPressStart: (_) => setState(() {
          _ikus = Offset.zero;
          _dada = true;
        }),
        onLongPressMoveUpdate: (d) {
          widget.onDada(d.offsetFromOrigin - _ikus);
          _ikus = d.offsetFromOrigin;
        },
        onLongPressEnd: (_) {
          setState(() => _dada = false);
          widget.onDadaHotu?.call();
        },
        child: AnimatedScale(
          scale: _dada ? 1.25 : 1, // bandeira boot uitoan bainhira kaer -> kliente hatene bele dada
          duration: const Duration(milliseconds: 150),
          child: widget.child,
        ),
      );
}

/// kedip = true (padraun): pontu driver ativu kedip hanesan web
Marker markaOjek(LatLng p,
        {required String jenis, Color kor = Kor.matak, String naran = '', VoidCallback? onTap, bool kedip = true}) =>
    Marker(
      point: p,
      width: 110,
      height: (naran.isEmpty ? 32 : 56) + PontuMapa.ujunMaks,
      alignment: Alignment.topCenter, // ujun pin iha fatin loos driver
      child: Align(
        alignment: Alignment.bottomCenter, // ujun naruk / badak tuir zoom, ujun nafatin iha fatin loos
        child: GestureDetector(
          onTap: onTap,
          child: PontuMapa(
              kor: kor,
              ikon: jenis == 'taksi' ? Icons.local_taxi : Icons.two_wheeler,
              size: 30, // ukuran sedang: driver barak la okupa fatin iha mapa
              label: naran,
              kedip: kedip,
              pin: true),
        ),
      ),
    );

Color korHex(String hex, [Color padraun = Kor.matak]) {
  final h = hex.replaceAll('#', '');
  if (h.length != 6) return padraun;
  return Color(int.parse('FF$h', radix: 16));
}

/// Kamera mapa hatudu pontu hotu (min 1)
void fitPontu(MapController c, List<LatLng> pontu, {double padding = 70, double maxZoom = 16}) {
  if (pontu.isEmpty) return;
  if (pontu.length == 1) {
    c.move(pontu.first, 15);
    return;
  }
  c.fitCamera(CameraFit.bounds(
    bounds: LatLngBounds.fromPoints(pontu),
    padding: EdgeInsets.all(padding),
    maxZoom: maxZoom,
  ));
}

/// Mapa tuir kendaraan: se pontu besik sai husi ekran, mapa muda (la troka zoom)
void tuirKendaraan(MapController c, LatLng p) {
  final b = c.camera.visibleBounds;
  final latPad = (b.north - b.south) * 0.15, lngPad = (b.east - b.west) * 0.15;
  final laran = p.latitude < b.north - latPad && p.latitude > b.south + latPad &&
      p.longitude < b.east - lngPad && p.longitude > b.west + lngPad;
  if (!laran) c.move(p, c.camera.zoom);
}
