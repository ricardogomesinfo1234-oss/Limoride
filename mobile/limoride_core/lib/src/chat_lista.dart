import 'package:flutter/material.dart';

import 'api.dart';
import 'chat.dart';
import 'konfig.dart';
import 'lian.dart';
import 'widgets.dart';

/// Menu Chat (hanesan web): lista konversa hotu, foun liu iha leten, badge mensajem seidauk lee.
class ChatListaEkran extends StatefulWidget {
  final List<String> lalais;
  const ChatListaEkran({super.key, this.lalais = const []});

  @override
  State<ChatListaEkran> createState() => _ChatListaEkranState();
}

class _ChatListaEkranState extends State<ChatListaEkran> {
  late Future<List<Map<String, dynamic>>> _lista = _karrega();

  Future<List<Map<String, dynamic>>> _karrega() async {
    final j = await Api.i.get('chat/');
    return (j['chat'] as List).map((c) => (c as Map).cast<String, dynamic>()).toList();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Row(children: [const Icon(Icons.forum), const SizedBox(width: 8), Text(t('chat'))])),
      body: RefreshIndicator(
        onRefresh: () async => setState(() => _lista = _karrega()),
        child: FutureBuilder<List<Map<String, dynamic>>>(
          future: _lista,
          builder: (context, snap) {
            if (snap.connectionState != ConnectionState.done) return const Center(child: CircularProgressIndicator());
            if (snap.hasError) return ListView(children: [Padding(padding: const EdgeInsets.all(24), child: Text('${snap.error}'))]);
            final lista = snap.data!;
            if (lista.isEmpty) {
              return ListView(children: [
                Padding(
                  padding: const EdgeInsets.all(40),
                  child: Column(children: [
                    const Icon(Icons.forum_outlined, size: 48, color: Colors.black38),
                    const SizedBox(height: 8),
                    Text(t('chat_lista_mamuk'), textAlign: TextAlign.center, style: const TextStyle(color: Colors.black54)),
                  ]),
                ),
              ]);
            }
            return ListView.separated(
              itemCount: lista.length,
              separatorBuilder: (_, __) => const Divider(height: 1),
              itemBuilder: (context, i) {
                final c = lista[i];
                final foun = (c['foun'] as num?)?.toInt() ?? 0;
                return ListTile(
                  tileColor: Colors.white,
                  leading: FotoRede('${c['foto']}', size: 46),
                  title: Row(children: [
                    Expanded(child: Text('${c['naran']}', overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700))),
                    Text('${c['ora']}', style: const TextStyle(fontSize: 12, color: Colors.black45)),
                  ]),
                  subtitle: Row(children: [
                    if (c['ita'] == true) const Icon(Icons.done, size: 15, color: Colors.black45),
                    Expanded(child: Text('${c['teks']}', maxLines: 1, overflow: TextOverflow.ellipsis)),
                    if (foun > 0)
                      Container(
                        margin: const EdgeInsets.only(left: 6),
                        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 1),
                        decoration: BoxDecoration(color: Kor.matak, borderRadius: BorderRadius.circular(10)),
                        child: Text('$foun', style: const TextStyle(color: Colors.white, fontSize: 12)),
                      ),
                  ]),
                  onTap: () async {
                    await Navigator.push(context, MaterialPageRoute(
                      builder: (_) => ChatEkran(pediduId: c['pedidu'] as int, titulu: '${c['naran']}', lalais: widget.lalais),
                    ));
                    setState(() => _lista = _karrega());
                  },
                );
              },
            );
          },
        ),
      ),
    );
  }
}
