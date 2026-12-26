import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

/// Email konta Kliente Test (hanesan KLIENTE_TEST iha Ojek/dadus_test.py): menu Dadus Test hatudu ba konta ne'e de'it
const emailKlienteTest = 'kliente.test@limoride.tl';

/// Dadus Test (HP, Kliente Test de'it): folin tuir kategoria kadeira (1, 2, 3, 5, 10 KM), sura folin ba KM ruma,
/// tarifa merek / jerál no driver test (online ka lae) ho tarifa ne'ebé sistema uza. API: kliente/dadus-test/
class DadusTestEkran extends StatefulWidget {
  const DadusTestEkran({super.key});

  @override
  State<DadusTestEkran> createState() => _DadusTestEkranState();
}

class _Tarifa {
  final String naran, kadeira;
  final TabelaTarifa tabela;
  _Tarifa(Map j)
      : naran = '${j['naran'] ?? ''}',
        kadeira = '${j['kadeira'] ?? ''}',
        tabela = TabelaTarifa.fromJson((j['tarifa'] as Map).cast());
}

class _DadusTestEkranState extends State<DadusTestEkran> {
  Map<String, dynamic>? _dadus;
  List<double> _km = const [1, 2, 3, 5, 10];
  List<_Tarifa> _kategoria = [], _merek = [], _jeral = [];
  final _kmKalkula = TextEditingController(text: '2');
  bool _haruka = false;

  @override
  void initState() {
    super.initState();
    _karrega();
  }

  @override
  void dispose() {
    _kmKalkula.dispose();
    super.dispose();
  }

  void _foti(Map<String, dynamic> j) {
    setState(() {
      _dadus = j;
      _km = (j['km'] as List).map((k) => (k as num).toDouble()).toList();
      _kategoria = (j['kategoria'] as List).map((k) => _Tarifa(k as Map)).toList();
      _merek = (j['merek'] as List).map((k) => _Tarifa(k as Map)).toList();
      _jeral = (j['jeral'] as List).map((k) => _Tarifa(k as Map)).toList();
    });
  }

  Future<void> _karrega() async {
    try {
      final j = await Api.i.get('kliente/dadus-test/');
      if (mounted) _foti(j);
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    }
  }

  /// Driver test hotu online agora (minutu 3) atu haree iha mapa / Driver Online
  Future<void> _online() async {
    setState(() => _haruka = true);
    try {
      final j = await Api.i.post('kliente/dadus-test/');
      if (!mounted) return;
      _foti(j);
      hatuduMensajem(context, t('dadus_test_online_ok'));
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _haruka = false);
    }
  }

  static String _dolar(double v) => '\$${v.toStringAsFixed(2)}';

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(t('menu_dadus_test'))),
      body: _dadus == null
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _karrega,
              child: ListView(
                padding: EdgeInsets.fromLTRB(12, 10, 12, 16 + MediaQuery.of(context).padding.bottom),
                children: [
                  Text(t('dadus_test_hp_esplika'), style: TextStyle(color: Kor.teksMamar, fontSize: 13)),
                  const SizedBox(height: 10),
                  _kalkula(),
                  _titulu(Icons.event_seat, t('dadus_test_tarifa_kadeira')),
                  if (_kategoria.isEmpty)
                    Text(t('dadus_test_tarifa_mamuk'), style: const TextStyle(color: Kor.mean))
                  else
                    for (final k in _kategoria) _kartaunTarifa(k),
                  if (_merek.isNotEmpty) ...[
                    _titulu(Icons.directions_car, t('dadus_test_tarifa_merek')),
                    for (final k in _merek) _kartaunTarifa(k),
                  ],
                  _titulu(Icons.sell, t('dadus_test_tarifa_jeral')),
                  for (final k in _jeral) _kartaunTarifa(k),
                  _titulu(Icons.science, t('dadus_test_driver')),
                  FilledButton.icon(
                    icon: _haruka
                        ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.wifi_tethering),
                    label: Text(t('dadus_test_online_hotu')),
                    style: FilledButton.styleFrom(backgroundColor: Kor.matak),
                    onPressed: _haruka ? null : _online,
                  ),
                  const SizedBox(height: 4),
                  Text(t('dadus_test_online_esplika'), style: TextStyle(color: Kor.teksMamar, fontSize: 12)),
                  const SizedBox(height: 8),
                  for (final d in (_dadus!['driver'] as List)) _kartaunDriver((d as Map).cast()),
                ],
              ),
            ),
    );
  }

  Widget _titulu(IconData ikon, String teks) => Padding(
        padding: const EdgeInsets.fromLTRB(2, 16, 2, 8),
        child: Row(children: [
          Icon(ikon, size: 18, color: Kor.navyTeks),
          const SizedBox(width: 6),
          Expanded(child: Text(teks, style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: Kor.navyTeks))),
        ]),
      );

  /// Sura folin: hatama KM -> folin kada kategoria kadeira (no merek / jerál)
  Widget _kalkula() {
    final km = double.tryParse(_kmKalkula.text.replaceAll(',', '.'));
    final lista = [..._kategoria, ..._merek, ..._jeral];
    return Card(
      color: Kor.dk(const Color(0xFFEFF6FF), const Color(0xFF17243D)),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            const Icon(Icons.calculate, color: Kor.azul),
            const SizedBox(width: 6),
            Text(t('dadus_test_kalkula'), style: const TextStyle(fontWeight: FontWeight.w800)),
            const Spacer(),
            SizedBox(
              width: 120,
              child: TextField(
                controller: _kmKalkula,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: InputDecoration(
                  isDense: true,
                  labelText: t('dadus_test_distansia_km'),
                  suffixText: 'KM',
                  border: const OutlineInputBorder(),
                ),
                onChanged: (_) => setState(() {}),
              ),
            ),
          ]),
          const SizedBox(height: 8),
          if (km != null && km > 0)
            for (final k in lista)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 2),
                child: Row(children: [
                  Expanded(
                    child: Text(k.kadeira.isEmpty ? k.naran : '${k.naran} (${k.kadeira} ${t('lbl_kadeira')})',
                        style: const TextStyle(fontSize: 13)),
                  ),
                  Text(_dolar(k.tabela.folin(km)),
                      style: const TextStyle(fontWeight: FontWeight.w800, color: Kor.matak, fontSize: 15)),
                ]),
              ),
        ]),
      ),
    );
  }

  Widget _kartaunTarifa(_Tarifa k) => Card(
        margin: const EdgeInsets.only(bottom: 8),
        child: Padding(
          padding: const EdgeInsets.all(10),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Expanded(child: Text(k.naran, style: const TextStyle(fontWeight: FontWeight.w800))),
              if (k.kadeira.isNotEmpty)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                  decoration: BoxDecoration(color: Kor.laranjaKlaru, borderRadius: BorderRadius.circular(10)),
                  child: Text('${k.kadeira} ${t('lbl_kadeira')}',
                      style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
                ),
            ]),
            Text(k.tabela.teks(), style: TextStyle(color: Kor.teksMamar, fontSize: 12.5)),
            const SizedBox(height: 6),
            _kmFolin(k.tabela),
          ]),
        ),
      );

  /// Folin ba KM test: 1 km $3 · 2 km $6 ...
  Widget _kmFolin(TabelaTarifa tabela) => Wrap(spacing: 6, runSpacing: 6, children: [
        for (final km in _km)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(color: Kor.fundu, borderRadius: BorderRadius.circular(8)),
            child: Text.rich(TextSpan(children: [
              TextSpan(text: '${TabelaTarifa.km(km)} km  ', style: TextStyle(fontSize: 12, color: Kor.teksMamar)),
              TextSpan(text: _dolar(tabela.folin(km)), style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800)),
            ])),
          ),
      ]);

  Widget _kartaunDriver(Map<String, dynamic> d) {
    final iha = d['iha'] == true, online = d['online'] == true;
    final (teks, kor) = !iha
        ? (t('dadus_test_seidauk'), Kor.kinur)
        : (online ? ('Online', Kor.matak) : (t('status_offline'), Kor.mean));
    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      child: Padding(
        padding: const EdgeInsets.all(10),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            Icon(d['tipu'] == 'kareta' ? Icons.local_taxi : Icons.two_wheeler, color: Kor.navyTeks),
            const SizedBox(width: 8),
            Expanded(child: Text('${d['naran']}', style: const TextStyle(fontWeight: FontWeight.w800))),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
              decoration: BoxDecoration(color: kor.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(10)),
              child: Text(teks, style: TextStyle(color: kor, fontSize: 11.5, fontWeight: FontWeight.w700)),
            ),
          ]),
          for (final v in (d['veikulu'] as List)) ...[
            const Divider(height: 14),
            Builder(builder: (_) {
              final k = (v as Map).cast<String, dynamic>();
              final tabela = TabelaTarifa.fromJson((k['tarifa'] as Map).cast());
              return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(
                  '#${k['numero']} ${k['merek']} · ${k['plat']}'
                  '${k['kadeira'] == null ? '' : ' · ${k['kadeira']} ${t('lbl_kadeira')}'}',
                  style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
                ),
                Text('${t('dadus_test_tarifa')}: ${k['tarifa_naran']} (${tabela.teks()})',
                    style: TextStyle(color: Kor.teksMamar, fontSize: 12)),
                const SizedBox(height: 4),
                _kmFolin(tabela),
              ]);
            }),
          ],
        ]),
      ),
    );
  }
}
