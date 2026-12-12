import 'package:flutter/material.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';
import 'widgets.dart';

/// Premiu tuir bintang Rankin (kliente no driver, hanesan pájina Premiu web): bintang tinan ne'e (viajen
/// remata), premiu kada nivel bintang ho progresu, premiu hetan automátiku (admin entrega). API: koin/
class KoinEkran extends StatefulWidget {
  const KoinEkran({super.key});

  @override
  State<KoinEkran> createState() => _KoinEkranState();
}

class _KoinEkranState extends State<KoinEkran> {
  Map<String, dynamic>? _dadus;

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

  static Color _korStatus(String status) => switch (status) {
        'aprova' => Kor.matak,
        'rejeita' => Kor.mean,
        _ => const Color(0xFFCA8A04),
      };

  @override
  Widget build(BuildContext context) {
    final d = _dadus;
    return Scaffold(
      appBar: AppBar(title: Text(t('menu_koin'))),
      body: d == null
          ? const Center(child: CircularProgressIndicator())
          : d['ativu'] != true
              ? Center(child: Text(t('koin_status_la_ativu'), style: const TextStyle(color: Colors.black54)))
              : RefreshIndicator(
                  onRefresh: _karrega,
                  child: ListView(
                    padding: EdgeInsets.fromLTRB(12, 12, 12, 16 + MediaQuery.of(context).padding.bottom),
                    children: [
                      _bintang(d),
                      _titulu(Icons.emoji_events, t('menu_koin')),
                      if ((d['premiu'] as List).isEmpty)
                        Padding(
                          padding: const EdgeInsets.all(16),
                          child: Text(t('premiu_mamuk'), textAlign: TextAlign.center, style: const TextStyle(color: Colors.black54)),
                        )
                      else
                        for (final p in (d['premiu'] as List)) _premiu((p as Map).cast()),
                      Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 6),
                        child: Text(t('premiu_esplika'), style: const TextStyle(color: Colors.black54, fontSize: 12.5)),
                      ),
                      _titulu(Icons.history, t('premiu_hetan_hau')),
                      Card(
                        child: (d['hetan'] as List).isEmpty
                            ? Padding(
                                padding: const EdgeInsets.all(16),
                                child: Text(t('premiu_hetan_mamuk'), textAlign: TextAlign.center,
                                    style: const TextStyle(color: Colors.black54)),
                              )
                            : Column(children: [
                                for (final h in (d['hetan'] as List))
                                  ListTile(
                                    dense: true,
                                    title: Text('${h['premiu']}'),
                                    subtitle: Row(children: [
                                      for (var i = 0; i < ((h['bintang'] as num?) ?? 1).toInt(); i++)
                                        const Icon(Icons.star, size: 13, color: Kor.laranja),
                                      Text('  ${h['tinan']} · ${'${h['data']}'.split('T').first}'),
                                    ]),
                                    trailing: _badge('${h['status_teks']}', _korStatus('${h['status']}')),
                                  ),
                              ]),
                      ),
                    ],
                  ),
                ),
    );
  }

  /// Bintang tinan ne'e: ★★☆☆☆, viajen hira, falta hira ba bintang tuir mai
  Widget _bintang(Map<String, dynamic> d) {
    final b = ((d['bintang'] as num?) ?? 0).toInt();
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 16),
      decoration: BoxDecoration(
        gradient: const LinearGradient(colors: [Kor.navy, Kor.navyKlaru]),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(children: [
        Text('${t('premiu_bintang_hau')} ${d['tinan']}', style: const TextStyle(color: Colors.white70)),
        const SizedBox(height: 6),
        Row(mainAxisAlignment: MainAxisAlignment.center, children: [
          for (var i = 0; i < 5; i++)
            Icon(i < b ? Icons.star : Icons.star_border, color: Kor.laranja, size: 36),
        ]),
        const SizedBox(height: 4),
        Text('${d['viajen']} ${t('premiu_viajen')}',
            style: const TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.w800)),
        const SizedBox(height: 2),
        Text(
          d['tuir_mai'] == null
              ? t('premiu_bintang_nakonu')
              : '${t('premiu_tuir_mai')} ${d['tuir_mai']} ${t('premiu_viajen')}',
          style: const TextStyle(color: Colors.white70, fontSize: 12.5),
        ),
      ]),
    );
  }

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

  /// Premiu: foto, bintang presiza, progresu tuir viajen tinan ne'e, status (hetan automátiku / entrega)
  Widget _premiu(Map<String, dynamic> p) {
    final bele = p['bele'] == true;
    final status = '${p['status'] ?? ''}';
    final persentu = ((p['persentu'] as num?) ?? 0).toDouble() / 100;
    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: status.isNotEmpty ? Kor.matak : Colors.transparent, width: 1.5),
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
                '≥ ${p['limite']} ${t('premiu_viajen')}'
                '${bele ? '' : ' · ${t('koin_falta')} ${p['falta']}'}',
                style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600),
              ),
            ]),
          ),
          const SizedBox(width: 8),
          if (status.isNotEmpty)
            _badge('${p['status_teks']}', _korStatus(status))
          else
            const Icon(Icons.lock, color: Colors.black38),
        ]),
      ),
    );
  }
}
