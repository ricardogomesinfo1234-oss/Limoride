import 'package:flutter/material.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';
import 'mapa.dart';
import 'modelu.dart';
import 'tarifa.dart';
import 'widgets.dart';

/// Multa kansela (hanesan kolom multa iha lista pedidu web): lunas $0.00 / depozitu driver / seidauk selu
class MultaInfo extends StatelessWidget {
  final Pedidu p;
  const MultaInfo(this.p, {super.key});

  @override
  Widget build(BuildContext context) {
    if (p.multa <= 0) return const SizedBox.shrink();
    final (valor, badge, kor) = switch (p.multaEstadu) {
      'lunas' => (r'$0.00', t('multa_lunas'), Kor.matak),
      'depozitu' => ('-${folin(p.multa)}', t('multa_depozitu'), Kor.kinur),
      _ => ('-${folin(p.multa)}', t('multa_seidauk_selu'), Kor.mean),
    };
    return Row(mainAxisSize: MainAxisSize.min, children: [
      Text(valor, style: TextStyle(color: p.multaEstadu == 'lunas' ? Kor.matak : Kor.mean, fontWeight: FontWeight.w800)),
      const SizedBox(width: 6),
      Container(
        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
        decoration: BoxDecoration(color: kor, borderRadius: BorderRadius.circular(8)),
        child: Text(badge, style: const TextStyle(color: Colors.white, fontSize: 11)),
      ),
    ]);
  }
}

/// Lista pedidu (hanesan menu Pedidu web): #, kliente/driver, distansia + tipu viajen, tarifa, multa, status, data.
/// Kliente: banner multa kansela seidauk selu.
class IstoriaEkran extends StatefulWidget {
  final bool driver;
  final double multaDeve;
  final void Function(BuildContext context, Pedidu p)? onLoke;
  const IstoriaEkran({super.key, this.driver = false, this.multaDeve = 0, this.onLoke});

  @override
  State<IstoriaEkran> createState() => _IstoriaEkranState();
}

class _IstoriaEkranState extends State<IstoriaEkran> {
  late Future<List<Pedidu>> _lista = _karrega();
  String _buka = '';

  Future<List<Pedidu>> _karrega() async {
    final j = await Api.i.get('pedidu/');
    return (j['pedidu'] as List).map((p) => Pedidu.fromJson((p as Map).cast())).toList();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(widget.driver ? t('menu_pedidu') : t('menu_pedidu_hau'))),
      body: RefreshIndicator(
        onRefresh: () async => setState(() => _lista = _karrega()),
        child: FutureBuilder<List<Pedidu>>(
          future: _lista,
          builder: (context, snap) {
            if (snap.connectionState != ConnectionState.done) return const Center(child: CircularProgressIndicator());
            if (snap.hasError) {
              return ListView(children: [Padding(padding: const EdgeInsets.all(24), child: Text('${snap.error}'))]);
            }
            final buka = _buka.toLowerCase();
            final lista = snap.data!
                .where((p) => buka.isEmpty ||
                    '${p.id} ${p.klienteNaran} ${p.driverNaran} ${p.destinuNaran} ${p.statusTeks}'.toLowerCase().contains(buka))
                .toList();
            return ListView(padding: const EdgeInsets.only(bottom: 20), children: [
              if (!widget.driver && widget.multaDeve > 0)
                Container(
                  margin: const EdgeInsets.fromLTRB(12, 12, 12, 0),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(color: Kor.dk(const Color(0xFFF8D7DA), const Color(0xFF3A1517)), borderRadius: BorderRadius.circular(10)),
                  child: Row(children: [
                    const Icon(Icons.warning_amber, color: Kor.mean),
                    const SizedBox(width: 8),
                    Expanded(child: Text('${t('multa_deve_lista')} -${folin(widget.multaDeve)}',
                        style: TextStyle(color: Kor.dk(const Color(0xFF721C24), const Color(0xFFFECACA)), fontWeight: FontWeight.w600))),
                  ]),
                ),
              // Buka (hanesan tabela web)
              Padding(
                padding: const EdgeInsets.fromLTRB(12, 12, 12, 4),
                child: TextField(
                  decoration: InputDecoration(prefixIcon: const Icon(Icons.search), hintText: t('dt_buka', 'Buka')),
                  onChanged: (v) => setState(() => _buka = v),
                ),
              ),
              if (lista.isEmpty)
                Padding(padding: const EdgeInsets.all(40), child: Center(child: Text(t('la_iha_dadus')))),
              ...lista.map((p) => Card(
                    margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
                    child: InkWell(
                      onTap: widget.onLoke == null ? null : () => widget.onLoke!(context, p),
                      child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          Row(children: [
                            Text('#${p.id}', style: TextStyle(color: Kor.teksKinur, fontWeight: FontWeight.w700)),
                            const SizedBox(width: 8),
                            Container(width: 10, height: 10,
                                decoration: BoxDecoration(color: korHex(p.driverKor, Kor.navy), shape: BoxShape.circle)),
                            const SizedBox(width: 6),
                            Expanded(
                              child: Text(widget.driver ? p.klienteNaran : p.driverNaran,
                                  overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800)),
                            ),
                            StatusChip(p.status, p.statusTeks),
                          ]),
                          const SizedBox(height: 6),
                          if (p.destinuNaran.isNotEmpty)
                            Text('${t('destinu')}: ${p.destinuNaran}', maxLines: 1, overflow: TextOverflow.ellipsis),
                          Text('${t('distansia')}: ${teksDistansia(p.distansiaTotalKm)} (${p.tipuViajenTeks}) · '
                              '${t('tarifa')}: ${folin(p.tarifa)}'),
                          Row(children: [
                            Expanded(child: Text(p.data, style: TextStyle(color: Kor.teksKinur, fontSize: 12.5))),
                            MultaInfo(p),
                          ]),
                        ]),
                      ),
                    ),
                  )),
            ]);
          },
        ),
      ),
    );
  }
}

