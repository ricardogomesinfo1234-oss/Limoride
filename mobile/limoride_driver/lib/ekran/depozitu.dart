import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

/// Depozitu driver: saldo + transasaun (deposito +, kurangu aplikasi kada viajen -, multa -).
class DepozituEkran extends StatefulWidget {
  const DepozituEkran({super.key});

  @override
  State<DepozituEkran> createState() => _DepozituEkranState();
}

class _DepozituEkranState extends State<DepozituEkran> {
  late Future<Map<String, dynamic>> _dadus = Api.i.get('driver/depozitu/');

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Depozitu')),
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
            final lista = (j['transasaun'] as List).cast<Map>();
            return ListView(padding: const EdgeInsets.all(14), children: [
              Container(
                padding: const EdgeInsets.all(22),
                decoration: BoxDecoration(
                  gradient: LinearGradient(colors: bloku ? [Kor.mean, const Color(0xFFE2536B)] : [Kor.navy, Kor.navyKlaru]),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Column(children: [
                  const Text('Saldo depozitu', style: TextStyle(color: Colors.white70)),
                  const SizedBox(height: 6),
                  Text(saldo == null ? '-' : folin(saldo),
                      style: const TextStyle(color: Colors.white, fontSize: 38, fontWeight: FontWeight.w900)),
                  if (bloku)
                    const Text('Bloku: hatama depozitu iha admin atu simu pedidu.',
                        textAlign: TextAlign.center, style: TextStyle(color: Colors.white)),
                ]),
              ),
              const SizedBox(height: 14),
              const Text('Transasaun ikus', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
              const SizedBox(height: 6),
              if (lista.isEmpty) const Padding(padding: EdgeInsets.all(20), child: Text('Seidauk iha transasaun.')),
              ...lista.map((t) {
                final montante = (t['montante'] as num).toDouble();
                final tama = montante >= 0;
                return Card(
                  margin: const EdgeInsets.symmetric(vertical: 4),
                  child: ListTile(
                    leading: CircleAvatar(
                      backgroundColor: (tama ? Kor.matak : Kor.mean).withOpacity(0.12),
                      child: Icon(tama ? Icons.south_west : Icons.north_east, color: tama ? Kor.matak : Kor.mean),
                    ),
                    title: Text('${t['tipu_teks']}${t['pedidu'] != null ? ' #${t['pedidu']}' : ''}'),
                    subtitle: Text('${t['data']} · Saldo ${folin((t['saldo_depois'] as num).toDouble())}'),
                    trailing: Text('${tama ? '+' : ''}${folin(montante).replaceFirst('\$-', '-\$')}',
                        style: TextStyle(fontWeight: FontWeight.w800, color: tama ? Kor.matak : Kor.mean)),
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
