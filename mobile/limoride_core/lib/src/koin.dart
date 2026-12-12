import 'package:flutter/material.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';
import 'widgets.dart';

/// Koin (kliente no driver, hanesan pájina Koin web): saldo, premiu ho bintang (nivel) no progresu,
/// husu troka (admin entrega -> koin fila ba 0), istóriku. API: koin/, koin/troka/
class KoinEkran extends StatefulWidget {
  const KoinEkran({super.key});

  @override
  State<KoinEkran> createState() => _KoinEkranState();
}

class _KoinEkranState extends State<KoinEkran> {
  Map<String, dynamic>? _dadus;
  bool _haruka = false;

  @override
  void initState() {
    super.initState();
    _karrega();
  }

  Future<void> _karrega() async {
    try {
      final j = await Api.i.get('koin/');
      if (mounted) setState(() => _dadus = j);
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    }
  }

  static String _koin(num v) => v == v.roundToDouble() ? v.toStringAsFixed(0) : v.toStringAsFixed(2);

  Future<void> _troka(Map<String, dynamic> p) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('${p['naran']}'),
        content: Text(t('koin_troka_konfirma')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t('fila'))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(t('koin_troka'))),
        ],
      ),
    );
    if (ok != true) return;
    setState(() => _haruka = true);
    try {
      final j = await Api.i.post('koin/troka/', {'premiu': p['id']});
      if (!mounted) return;
      setState(() => _dadus = j);
      hatuduMensajem(context, j['mensajem'] ?? t('koin_troka_husu_ok'));
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _haruka = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final d = _dadus;
    return Scaffold(
      appBar: AppBar(title: Text(t('menu_koin'))),
      body: d == null
          ? const Center(child: CircularProgressIndicator())
          : d['ativu'] != true
              ? Center(child: Text(t('koin_la_ativu'), style: const TextStyle(color: Colors.black54)))
              : RefreshIndicator(
                  onRefresh: _karrega,
                  child: ListView(
                    padding: EdgeInsets.fromLTRB(12, 12, 12, 16 + MediaQuery.of(context).padding.bottom),
                    children: [
                      _saldo(d),
                      if ('${d['pendente'] ?? ''}'.isNotEmpty)
                        Container(
                          margin: const EdgeInsets.only(top: 10),
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(color: const Color(0xFFFFF3CD), borderRadius: BorderRadius.circular(12)),
                          child: Row(children: [
                            const Icon(Icons.hourglass_top, color: Color(0xFF92400E)),
                            const SizedBox(width: 8),
                            Expanded(child: Text('${t('koin_troka_hein_admin')} ${d['pendente']}')),
                          ]),
                        ),
                      _titulu(Icons.emoji_events, t('koin_premiu_lista')),
                      if ((d['premiu'] as List).isEmpty)
                        Padding(
                          padding: const EdgeInsets.all(16),
                          child: Text(t('premiu_mamuk'), textAlign: TextAlign.center, style: const TextStyle(color: Colors.black54)),
                        )
                      else
                        for (final p in (d['premiu'] as List)) _premiu((p as Map).cast(), '${d['pendente'] ?? ''}'.isNotEmpty),
                      Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 6),
                        child: Text(t('koin_troka_esplika'), style: const TextStyle(color: Colors.black54, fontSize: 12.5)),
                      ),
                      if ((d['troka'] as List).isNotEmpty) ...[
                        _titulu(Icons.swap_horiz, t('koin_troka_hau')),
                        Card(
                          child: Column(children: [
                            for (final tr in (d['troka'] as List))
                              ListTile(
                                dense: true,
                                title: Text('${tr['premiu']}'),
                                subtitle: Text('${tr['data']}'.split('T').first),
                                trailing: _badge('${tr['status_teks']}', switch ('${tr['status']}') {
                                  'aprova' => Kor.matak,
                                  'rejeita' => Kor.mean,
                                  _ => const Color(0xFFCA8A04),
                                }),
                              ),
                          ]),
                        ),
                      ],
                      _titulu(Icons.history, t('koin_istoria')),
                      Card(
                        child: (d['istoria'] as List).isEmpty
                            ? Padding(
                                padding: const EdgeInsets.all(16),
                                child: Text(t('koin_istoria_mamuk'), textAlign: TextAlign.center,
                                    style: const TextStyle(color: Colors.black54)),
                              )
                            : Column(children: [
                                for (final i in (d['istoria'] as List))
                                  ListTile(
                                    dense: true,
                                    title: Text('${i['teks']}${i['pedidu'] == null ? '' : ' #${i['pedidu']}'}'),
                                    subtitle: Text('${i['data']}'.replaceFirst('T', ' ').substring(0, 16)),
                                    trailing: Text(
                                      '${(i['montante'] as num) >= 0 ? '+' : ''}${_koin(i['montante'] as num)}',
                                      style: TextStyle(
                                          fontWeight: FontWeight.w800,
                                          color: (i['montante'] as num) >= 0 ? Kor.matak : Kor.mean),
                                    ),
                                  ),
                              ]),
                      ),
                    ],
                  ),
                ),
    );
  }

  Widget _saldo(Map<String, dynamic> d) => Container(
        padding: const EdgeInsets.symmetric(vertical: 22, horizontal: 16),
        decoration: BoxDecoration(
          gradient: const LinearGradient(colors: [Kor.navy, Kor.navyKlaru]),
          borderRadius: BorderRadius.circular(16),
        ),
        child: Column(children: [
          Text(t('koin_saldo_hau'), style: const TextStyle(color: Colors.white70)),
          const SizedBox(height: 4),
          Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            const Icon(Icons.circle, color: Kor.laranja, size: 34),
            const SizedBox(width: 8),
            Text(_koin(d['saldo'] as num),
                style: const TextStyle(color: Colors.white, fontSize: 42, fontWeight: FontWeight.w800)),
          ]),
          const SizedBox(height: 4),
          Text('${t('koin_oinsa_hetan')} +${_koin(d['koin_kada_pedidu'] as num)} ${t('koin')}',
              style: const TextStyle(color: Colors.white70, fontSize: 12.5)),
        ]),
      );

  Widget _titulu(IconData ikon, String teks) => Padding(
        padding: const EdgeInsets.fromLTRB(4, 18, 4, 8),
        child: Row(children: [
          Icon(ikon, size: 20, color: Kor.navy),
          const SizedBox(width: 6),
          Text(teks, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15.5, color: Kor.navy)),
        ]),
      );

  Widget _badge(String teks, Color kor) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
        decoration: BoxDecoration(color: kor.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(10)),
        child: Text(teks, style: TextStyle(color: kor, fontSize: 12, fontWeight: FontWeight.w700)),
      );

  /// Premiu: foto, bintang (nivel), progresu tuir saldo, butaun Troka (koin to'o ona)
  Widget _premiu(Map<String, dynamic> p, bool ihaPendente) {
    final bele = p['bele'] == true;
    final persentu = ((p['persentu'] as num?) ?? 0).toDouble() / 100;
    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: bele ? Kor.matak : Colors.transparent, width: 1.5),
      ),
      child: Padding(
        padding: const EdgeInsets.all(10),
        child: Row(children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(10),
            child: SizedBox(
              width: 68,
              height: 68,
              child: '${p['foto']}'.isEmpty
                  ? const ColoredBox(color: Color(0xFFEEF0FB), child: Icon(Icons.card_giftcard, color: Colors.black38))
                  : Image.network('${p['foto']}',
                      fit: BoxFit.cover,
                      headers: Api.i.headers,
                      errorBuilder: (_, __, ___) => const Icon(Icons.card_giftcard, color: Colors.black38)),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                for (var i = 0; i < ((p['nivel'] as num?) ?? 1).toInt(); i++)
                  const Icon(Icons.star, size: 15, color: Kor.laranja),
              ]),
              Text('${p['naran']}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
              if ('${p['deskrisaun'] ?? ''}'.isNotEmpty)
                Text('${p['deskrisaun']}', style: const TextStyle(color: Colors.black54, fontSize: 12.5)),
              const SizedBox(height: 5),
              ClipRRect(
                borderRadius: BorderRadius.circular(6),
                child: LinearProgressIndicator(
                  value: persentu.clamp(0, 1),
                  minHeight: 7,
                  backgroundColor: const Color(0xFFE5E7EB),
                  color: bele ? Kor.matak : Kor.laranja,
                ),
              ),
              const SizedBox(height: 3),
              Text(
                '${_koin(p['koin'] as num)} ${t('koin')}'
                '${bele ? '' : ' · ${t('koin_falta')} ${_koin(p['falta'] as num)}'}',
                style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600),
              ),
            ]),
          ),
          const SizedBox(width: 8),
          if (bele && !ihaPendente)
            FilledButton(
              style: FilledButton.styleFrom(backgroundColor: Kor.matak, padding: const EdgeInsets.symmetric(horizontal: 12)),
              onPressed: _haruka ? null : () => _troka(p),
              child: Text(t('koin_troka')),
            )
          else if (bele)
            _badge(t('koin_hein'), const Color(0xFFCA8A04))
          else
            const Icon(Icons.lock, color: Colors.black38),
        ]),
      ),
    );
  }
}
