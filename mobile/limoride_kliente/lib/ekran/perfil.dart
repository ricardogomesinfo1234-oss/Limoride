import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import 'tama.dart';

/// Konta kliente (hanesan menu uza-na'in web): naran, email, telefone, bintang, lian, nada, sai.
class PerfilEkran extends StatelessWidget {
  const PerfilEkran({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(t('menu_akun')), actions: const [TrokaLianButaun()]),
      body: FutureBuilder<Map<String, dynamic>>(
        future: Api.i.get('ime/'),
        builder: (context, snap) {
          if (!snap.hasData) {
            return Center(child: snap.hasError ? Text('${snap.error}') : const CircularProgressIndicator());
          }
          final ime = Ime.fromJson(snap.data!);
          return ListView(padding: const EdgeInsets.all(20), children: [
            const Center(
                child: CircleAvatar(radius: 44, backgroundColor: Kor.navy, child: Icon(Icons.person, size: 50, color: Colors.white))),
            const SizedBox(height: 12),
            Center(child: Text(ime.naran, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800))),
            const SizedBox(height: 6),
            Center(child: Bintang(ime.bintang, size: 24)),
            Center(
              child: Text('${ime.viajenTinan} ${t('rankin_viajen')} ${DateTime.now().year}',
                  style: const TextStyle(color: Colors.black54)),
            ),
            const SizedBox(height: 20),
            Card(
              child: Column(children: [
                ListTile(leading: const Icon(Icons.badge), title: Text(t('kliente')), subtitle: Text(ime.email)),
                ListTile(leading: const Icon(Icons.phone), title: Text(ime.telefone.isEmpty ? '-' : ime.telefone)),
                if (ime.multaDeve > 0)
                  ListTile(
                    leading: const Icon(Icons.warning_amber, color: Kor.mean),
                    title: Text('${t('multa_deve_lista')} -${folin(ime.multaDeve)}', style: const TextStyle(color: Kor.mean)),
                  ),
              ]),
            ),
            Card(
              child: Column(children: [
                ListTile(
                  leading: const Icon(Icons.music_note),
                  title: Text(t('menu_nada')),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const NadaEkran())),
                ),
                ListTile(
                  leading: const Icon(Icons.language),
                  title: Text(Lian.lista.firstWhere((l) => l['kodigu'] == Lian.kodigu,
                      orElse: () => Lian.lista.first)['naran']!),
                  trailing: const TrokaLianButaun(),
                ),
              ]),
            ),
            const SizedBox(height: 24),
            OutlinedButton.icon(
              style: OutlinedButton.styleFrom(foregroundColor: Kor.mean, side: const BorderSide(color: Kor.mean)),
              icon: const Icon(Icons.power_settings_new),
              label: Text(t('menu_sai')),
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
