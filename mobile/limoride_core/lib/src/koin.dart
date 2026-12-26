import 'package:flutter/material.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';
import 'widgets.dart';

/// Premiu tuir fitun (kliente no driver, hanesan pájina Premiu web): premiu iha orden, kada premiu fitun 5
/// tuir viajen. Fitun nakonu -> butaun Foti (fitun fila ba mamuk); la foti -> kontinua ba premiu tuir mai;
/// nakonu hotu -> tenke hili ida. API: koin/, koin/foti/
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

  Future<void> _foti(Map<String, dynamic> p) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('${p['naran']}'),
        content: Text(t('premiu_foti_konfirma')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t('komentariu_kansela'))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(t('premiu_foti'))),
        ],
      ),
    );
    if (ok != true) return;
    setState(() => _haruka = true);
    try {
      final j = await Api.i.post('koin/foti/', {'premiu': p['id']});
      if (!mounted) return;
      setState(() => _dadus = j);
      hatuduMensajem(context, j['mensajem'] ?? t('premiu_foti_ok'));
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _haruka = false);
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
              ? Center(child: Text(t('koin_status_la_ativu'), style: TextStyle(color: Kor.teksMamar)))
              : RefreshIndicator(
                  onRefresh: _karrega,
                  child: ListView(
                    padding: EdgeInsets.fromLTRB(12, 12, 12, 16 + MediaQuery.of(context).padding.bottom),
                    children: [
                      _viajen(d),
                      if (d['nakonu_hotu'] == true)
                        _banner(Icons.emoji_events, t('premiu_nakonu_hotu'), Kor.dk(const Color(0xFFDCFCE7), const Color(0xFF12301F)), Kor.dk(const Color(0xFF166534), const Color(0xFF86EFAC))),
                      for (final n in (d['pendente'] as List))
                        _banner(Icons.hourglass_top, '${t('premiu_hein_entrega')}: $n', Kor.dk(const Color(0xFFFFF3CD), const Color(0xFF3A2E10)),
                            Kor.dk(const Color(0xFF92400E), const Color(0xFFFDBA74))),
                      _titulu(Icons.emoji_events, t('menu_koin')),
                      if ((d['premiu'] as List).isEmpty)
                        Padding(
                          padding: const EdgeInsets.all(16),
                          child: Text(t('premiu_mamuk'), textAlign: TextAlign.center, style: TextStyle(color: Kor.teksMamar)),
                        )
                      else
                        for (final (i, p) in (d['premiu'] as List).indexed) _premiu((p as Map).cast(), i + 1, d),
                      _titulu(Icons.history, t('premiu_hetan_hau')),
                      Card(
                        child: (d['hetan'] as List).isEmpty
                            ? Padding(
                                padding: const EdgeInsets.all(16),
                                child: Text(t('premiu_hetan_mamuk'), textAlign: TextAlign.center,
                                    style: TextStyle(color: Kor.teksMamar)),
                              )
                            : Column(children: [
                                for (final h in (d['hetan'] as List))
                                  ListTile(
                                    dense: true,
                                    title: Text('${h['premiu']}'),
                                    subtitle: Text('${'${h['data']}'.split('T').first} · ${h['viajen']} ${t('premiu_viajen')}'),
                                    trailing: _badge('${h['status_teks']}', _korStatus('${h['status']}')),
                                  ),
                              ]),
                      ),
                    ],
                  ),
                ),
    );
  }

  /// Viajen depois premiu ikus (fitun prense tuir ne'e)
  Widget _viajen(Map<String, dynamic> d) => Container(
        padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 16),
        decoration: BoxDecoration(
          gradient: const LinearGradient(colors: [Kor.navy, Kor.navyKlaru]),
          borderRadius: BorderRadius.circular(16),
        ),
        child: Column(children: [
          Text(t('premiu_viajen_hau'), style: const TextStyle(color: Colors.white70)),
          const SizedBox(height: 4),
          Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            const Icon(Icons.star, color: Kor.laranja, size: 34),
            const SizedBox(width: 6),
            Text('${d['viajen']}', style: const TextStyle(color: Colors.white, fontSize: 38, fontWeight: FontWeight.w800)),
          ]),
          const SizedBox(height: 4),
          Text(t('premiu_esplika'), textAlign: TextAlign.center, style: const TextStyle(color: Colors.white70, fontSize: 12)),
        ]),
      );

  Widget _banner(IconData ikon, String teks, Color fundu, Color kor) => Container(
        margin: const EdgeInsets.only(top: 10),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(color: fundu, borderRadius: BorderRadius.circular(12)),
        child: Row(children: [
          Icon(ikon, color: kor),
          const SizedBox(width: 8),
          Expanded(child: Text(teks, style: TextStyle(color: kor, fontWeight: FontWeight.w700))),
        ]),
      );

  Widget _titulu(IconData ikon, String teks) => Padding(
        padding: const EdgeInsets.fromLTRB(4, 18, 4, 8),
        child: Row(children: [
          Icon(ikon, size: 20, color: Kor.navyTeks),
          const SizedBox(width: 6),
          Text(teks, style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15.5, color: Kor.navyTeks)),
        ]),
      );

  Widget _badge(String teks, Color kor) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
        decoration: BoxDecoration(color: kor.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(10)),
        child: Text(teks, style: TextStyle(color: kor, fontSize: 12, fontWeight: FontWeight.w700)),
      );

  /// Premiu: foto, fitun 5 (tuir viajen), viajen / presiza, butaun Foti (fitun nakonu)
  Widget _premiu(Map<String, dynamic> p, int orden, Map<String, dynamic> d) {
    final bele = p['bele'] == true;
    final f = ((p['fitun'] as num?) ?? 0).toInt();
    final viajen = bele ? p['viajen'] : d['viajen'];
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
                  ? ColoredBox(color: Kor.dk(const Color(0xFFEEF0FB), const Color(0xFF23263F)), child: Icon(Icons.card_giftcard, color: Kor.teksKinur))
                  : Image.network('${p['foto']}',
                      fit: BoxFit.cover,
                      headers: Api.i.headers,
                      errorBuilder: (_, __, ___) => Icon(Icons.card_giftcard, color: Kor.teksKinur)),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                for (var i = 0; i < 5; i++) Icon(i < f ? Icons.star : Icons.star_border, size: 20, color: Kor.laranja),
              ]),
              Text('$orden. ${p['naran']}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
              if ('${p['deskrisaun'] ?? ''}'.isNotEmpty)
                Text('${p['deskrisaun']}', style: TextStyle(color: Kor.teksMamar, fontSize: 12.5)),
              const SizedBox(height: 3),
              Text(
                '$viajen / ${p['viajen']} ${t('premiu_viajen')}'
                '${bele ? '' : ' · ${t('koin_falta')} ${p['falta']}'}',
                style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600),
              ),
            ]),
          ),
          const SizedBox(width: 8),
          if (bele)
            FilledButton(
              style: FilledButton.styleFrom(backgroundColor: Kor.matak, padding: const EdgeInsets.symmetric(horizontal: 14)),
              onPressed: _haruka ? null : () => _foti(p),
              child: Text(t('premiu_foti')),
            )
          else
            Icon(Icons.lock, color: Kor.teksKinur),
        ]),
      ),
    );
  }
}
