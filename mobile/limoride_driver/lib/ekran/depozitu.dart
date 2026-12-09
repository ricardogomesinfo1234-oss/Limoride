import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

/// Depozitu driver (hanesan pájina "Ita-nia Depozitu" web): saldo + status Ativu / Bloku,
/// total viajen, total km, total tarifa, istóriku transasaun.
class DepozituEkran extends StatefulWidget {
  const DepozituEkran({super.key});

  @override
  State<DepozituEkran> createState() => _DepozituEkranState();
}

class _DepozituEkranState extends State<DepozituEkran> {
  late Future<Map<String, dynamic>> _dadus = Api.i.get('driver/depozitu/');

  Widget _linhaRekap(String data, String kliente, String kurangu, String setor, String restu,
      {bool ulun = false, Color? korRestu}) {
    final estilu = TextStyle(
        fontSize: ulun ? 11 : 13,
        fontWeight: ulun ? FontWeight.w700 : FontWeight.w500,
        color: ulun ? Colors.black54 : null);
    Widget sel(String teks, {int flex = 2, TextAlign align = TextAlign.right, TextStyle? st}) =>
        Expanded(flex: flex, child: Text(teks, textAlign: align, style: st ?? estilu));
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 6),
      decoration: BoxDecoration(border: Border(bottom: BorderSide(color: Colors.black12, width: ulun ? 1 : .5))),
      child: Row(children: [
        sel(data, align: TextAlign.left),
        sel(kliente, align: TextAlign.center, st: ulun ? null : estilu.copyWith(fontWeight: FontWeight.w800)),
        sel(kurangu, st: ulun ? null : estilu.copyWith(color: Kor.mean)),
        sel(setor, st: ulun ? null : estilu.copyWith(color: Kor.matak)),
        sel(restu, st: ulun ? null : estilu.copyWith(color: korRestu, fontWeight: FontWeight.w800)),
      ]),
    );
  }

  Widget _kartaun(String label, String valor, {Color kor = Colors.black87}) => Expanded(
        child: Card(
          margin: const EdgeInsets.all(4),
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 6),
            child: Column(children: [
              Text(label, textAlign: TextAlign.center, style: const TextStyle(color: Colors.black54, fontSize: 12.5)),
              const SizedBox(height: 4),
              Text(valor, style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: kor)),
            ]),
          ),
        ),
      );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(t('app_depozitu_ita', 'Ita-nia Depozitu'))),
      body: RefreshIndicator(
        onRefresh: () async => setState(() => _dadus = Api.i.get('driver/depozitu/')),
        child: FutureBuilder<Map<String, dynamic>>(
          future: _dadus,
          builder: (context, snap) {
            if (!snap.hasData) {
              return Center(child: snap.hasError ? Text('${snap.error}') : const CircularProgressIndicator());
            }
            final j = snap.data!;
            final saldo = (j['saldo'] as num?)?.toDouble();
            final bloku = j['bloku'] == true;
            final setor = j['modu_selu'] == 'setor';
            final tenkeSetor = ((j['tenke_setor'] as num?) ?? 0).toDouble();
            final lista = (j['transasaun'] as List).cast<Map>();
            final rekap = ((j['rekap'] as List?) ?? const []).cast<Map>();
            final folinViajen = (j['folin_viajen'] as num?)?.toDouble();
            return ListView(padding: const EdgeInsets.all(12), children: [
              Container(
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                      colors: bloku || (saldo ?? 0) < 0 ? [Kor.mean, const Color(0xFFE2536B)] : [Kor.navy, Kor.navyKlaru]),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Column(children: [
                  Text(t('app_saldo', 'Saldo depozitu'), style: const TextStyle(color: Colors.white70)),
                  const SizedBox(height: 6),
                  Text(saldo == null ? r'$0.00' : folin(saldo),
                      style: const TextStyle(color: Colors.white, fontSize: 38, fontWeight: FontWeight.w900)),
                  const SizedBox(height: 6),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                    decoration: BoxDecoration(color: bloku ? Colors.white : Kor.matak, borderRadius: BorderRadius.circular(10)),
                    child: Text(
                        bloku
                            ? (setor ? 'Bloku - ${t('setor_deve')}' : t('app_bloku_hatama', 'Bloku - hatama deposito'))
                            : t('ativu'),
                        style: TextStyle(color: bloku ? Kor.mean : Colors.white, fontWeight: FontWeight.w700)),
                  ),
                  const SizedBox(height: 8),
                  Text('${t('modu_selu')}: ${t(setor ? 'modu_setor' : 'modu_depozitu')}',
                      style: const TextStyle(color: Colors.white70, fontSize: 13)),
                ]),
              ),
              if (setor)
                Container(
                  margin: const EdgeInsets.only(top: 8),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: tenkeSetor > 0 ? Kor.laranjaKlaru : Colors.blue.withOpacity(0.08),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    if (tenkeSetor > 0)
                      Text('${t('setor_deve')}: ${folin(tenkeSetor)}',
                          style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 18, color: Kor.mean)),
                    Text(t('setor_info'), style: const TextStyle(fontSize: 13)),
                  ]),
                ),
              const SizedBox(height: 8),
              Row(children: [
                _kartaun(t('app_viajen_remata', 'Viajen remata'), '${j['viajen_n'] ?? 0}'),
                _kartaun(t('app_total_km', 'Total km'), ((j['viajen_km'] as num?) ?? 0).toStringAsFixed(1)),
                _kartaun(t('app_total_tarifa', 'Total tarifa'), folin(((j['viajen_tarifa'] as num?) ?? 0).toDouble()),
                    kor: Kor.matak),
              ]),
              const SizedBox(height: 12),
              // Rekap kada loron (24 oras): kliente hira, tenke selu, setor, restu
              Text(t('rekap_loron'), style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
              if (folinViajen != null)
                Padding(
                  padding: const EdgeInsets.only(top: 2),
                  child: Text.rich(TextSpan(style: const TextStyle(fontSize: 13), children: [
                    TextSpan(text: '${t('kurangu_kada_viajen')} (${j['jenis_kendaraan'] ?? ''}): '),
                    TextSpan(
                        text: folin(folinViajen),
                        style: const TextStyle(color: Kor.mean, fontWeight: FontWeight.w800)),
                    TextSpan(text: '\n${t('rekap_formula')}', style: const TextStyle(color: Colors.black54, fontSize: 12)),
                  ])),
                ),
              const SizedBox(height: 6),
              Card(
                margin: EdgeInsets.zero,
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  child: Column(children: [
                    _linhaRekap(t('data'), t('rekap_kliente'), t('rekap_kurangu'), t('rekap_setor'), t('rekap_restu'),
                        ulun: true),
                    if (rekap.isEmpty)
                      Padding(padding: const EdgeInsets.all(12), child: Text(t('la_iha_dadus'))),
                    ...rekap.map((r) {
                      final restu = (r['restu'] as num).toDouble();
                      final kurangu = (r['kurangu'] as num).toDouble();
                      final n = r['kliente'] as int;
                      final multa = ((r['multa'] as num?) ?? 0).toDouble();
                      // ex. -$1.00 (4 x $0.25)
                      var detalle = '';
                      if (n > 0 && folinViajen != null && r['formula'] != null) detalle += '\n$n × ${folin(folinViajen)}';
                      if (multa > 0) detalle += '\n+${folin(multa)}';
                      return _linhaRekap(
                        (r['data'] as String).substring(0, 5),
                        '${r['kliente']}',
                        (kurangu > 0 ? '-${folin(kurangu)}' : folin(0)) + detalle,
                        folin((r['setor'] as num).toDouble()),
                        // Selu ona (Lunas): $0 matak; seidauk selu: mean
                        folin(restu) +
                            (restu < 0
                                ? '\n${t('rekap_seidauk_selu', 'Seidauk selu')}'
                                : (r['lunas'] == true ? '\n✓ ${t('rekap_lunas', 'Selu ona')}' : '')),
                        korRestu: restu < 0 ? Kor.mean : Kor.matak,
                      );
                    }),
                  ]),
                ),
              ),
              const SizedBox(height: 12),
              Text(t('app_istoriku_transasaun', 'Istóriku Transasaun'),
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
              const SizedBox(height: 6),
              if (lista.isEmpty) Padding(padding: const EdgeInsets.all(20), child: Text(t('la_iha_dadus'))),
              ...lista.map((tr) {
                final montante = (tr['montante'] as num).toDouble();
                final tama = montante >= 0;
                // Loron (24 oras) selu ona hotu: kurangu no saldo sai matak (la mean ona)
                final lunas = tr['lunas'] == true;
                final matak = tama || lunas;
                return Card(
                  margin: const EdgeInsets.symmetric(vertical: 4),
                  child: ListTile(
                    leading: CircleAvatar(
                      backgroundColor: (matak ? Kor.matak : Kor.mean).withOpacity(0.12),
                      child: Icon(tama ? Icons.south_west : (lunas ? Icons.check : Icons.north_east),
                          color: matak ? Kor.matak : Kor.mean),
                    ),
                    title: Text('${tr['tipu_teks']}${tr['pedidu'] != null ? ' · #${tr['pedidu']}' : ''}'),
                    subtitle: Text('${tr['data']} · ${t('app_saldo_depois', 'Saldo depois')} '
                        '${folin((tr['saldo_depois'] as num).toDouble())}',
                        style: TextStyle(color: lunas ? Kor.matak : ((tr['saldo_depois'] as num) < 0 ? Kor.mean : null))),
                    trailing: Text('${tama ? '+' : '-'}${folin(montante.abs())}',
                        style: TextStyle(fontWeight: FontWeight.w800, color: matak ? Kor.matak : Kor.mean)),
                  ),
                );
              }),
            ]);
          },
        ),
      ),
    );
  }
}
