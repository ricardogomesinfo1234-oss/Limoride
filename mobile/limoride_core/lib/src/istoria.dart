import 'package:flutter/material.dart';

import 'api.dart';
import 'modelu.dart';
import 'widgets.dart';

/// Istória pedidu (50 ikus). Kliente: driver; driver: kliente.
class IstoriaEkran extends StatefulWidget {
  final bool driver;
  final void Function(BuildContext context, Pedidu p)? onLoke;
  const IstoriaEkran({super.key, this.driver = false, this.onLoke});

  @override
  State<IstoriaEkran> createState() => _IstoriaEkranState();
}

class _IstoriaEkranState extends State<IstoriaEkran> {
  late Future<List<Pedidu>> _lista = _karrega();

  Future<List<Pedidu>> _karrega() async {
    final j = await Api.i.get('pedidu/');
    return (j['pedidu'] as List).map((p) => Pedidu.fromJson((p as Map).cast())).toList();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Istória viajen')),
      body: RefreshIndicator(
        onRefresh: () async => setState(() => _lista = _karrega()),
        child: FutureBuilder<List<Pedidu>>(
          future: _lista,
          builder: (context, snap) {
            if (snap.connectionState != ConnectionState.done) {
              return const Center(child: CircularProgressIndicator());
            }
            if (snap.hasError) {
              return ListView(children: [Padding(padding: const EdgeInsets.all(24), child: Text('${snap.error}'))]);
            }
            final lista = snap.data!;
            if (lista.isEmpty) {
              return ListView(children: const [
                Padding(padding: EdgeInsets.all(40), child: Center(child: Text('Seidauk iha viajen.'))),
              ]);
            }
            return ListView.builder(
              padding: const EdgeInsets.symmetric(vertical: 8),
              itemCount: lista.length,
              itemBuilder: (context, i) {
                final p = lista[i];
                return Card(
                  margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
                  child: ListTile(
                    onTap: widget.onLoke == null ? null : () => widget.onLoke!(context, p),
                    leading: CircleAvatar(
                      backgroundColor: StatusChip.kor(p.status).withOpacity(0.15),
                      child: Icon(p.taksi ? Icons.local_taxi : Icons.two_wheeler, color: StatusChip.kor(p.status)),
                    ),
                    title: Text(p.destinuNaran.isEmpty ? 'Pedidu #${p.id}' : p.destinuNaran,
                        maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700)),
                    subtitle: Text('${widget.driver ? p.klienteNaran : p.driverNaran} · ${p.data}\n'
                        '${km(p.distansiaTotalKm)} · ${folin(p.tarifa)}'),
                    isThreeLine: true,
                    trailing: StatusChip(p.status, p.statusTeks),
                  ),
                );
              },
            );
          },
        ),
      ),
    );
  }
}
