import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import 'tama.dart';

/// Konta kliente: naran, email, telefone, bintang (viajen tinan ne'e) no sai.
class PerfilEkran extends StatelessWidget {
  const PerfilEkran({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Ita-nia konta')),
      body: FutureBuilder<Map<String, dynamic>>(
        future: Api.i.get('ime/'),
        builder: (context, snap) {
          if (!snap.hasData) {
            return Center(child: snap.hasError ? Text('${snap.error}') : const CircularProgressIndicator());
          }
          final ime = Ime.fromJson(snap.data!);
          return ListView(padding: const EdgeInsets.all(20), children: [
            const Center(child: CircleAvatar(radius: 44, backgroundColor: Kor.navy, child: Icon(Icons.person, size: 50, color: Colors.white))),
            const SizedBox(height: 12),
            Center(child: Text(ime.naran, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800))),
            const SizedBox(height: 6),
            Center(child: Bintang(ime.bintang, size: 24)),
            Center(child: Text('${ime.viajenTinan} viajen iha tinan ne\'e', style: const TextStyle(color: Colors.black54))),
            const SizedBox(height: 20),
            Card(
              child: Column(children: [
                ListTile(leading: const Icon(Icons.email), title: Text(ime.email)),
                ListTile(leading: const Icon(Icons.phone), title: Text(ime.telefone.isEmpty ? '-' : ime.telefone)),
              ]),
            ),
            const SizedBox(height: 24),
            OutlinedButton.icon(
              style: OutlinedButton.styleFrom(foregroundColor: Kor.mean, side: const BorderSide(color: Kor.mean)),
              icon: const Icon(Icons.logout),
              label: const Text('Sai'),
              onPressed: () async {
                await Notif.logout();
                if (!context.mounted) return;
                Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const TamaEkran()), (_) => false);
              },
            ),
          ]);
        },
      ),
    );
  }
}
