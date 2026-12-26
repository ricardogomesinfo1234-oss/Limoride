import 'package:flutter/material.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';
import 'nada.dart';
import 'widgets.dart';

/// Pájina Nada (hanesan web): hili nada notifikasaun pedidu no chat. Hili = rai automátiku + rona.
class NadaEkran extends StatefulWidget {
  const NadaEkran({super.key});

  @override
  State<NadaEkran> createState() => _NadaEkranState();
}

class _NadaEkranState extends State<NadaEkran> {
  List<Map<String, dynamic>> _opsaun = [];
  String _pedidu = Nada.nadaPedidu, _chat = Nada.nadaChat;
  bool _raiOna = false;

  @override
  void initState() {
    super.initState();
    Api.i.get('nada/').then((j) {
      if (!mounted) return;
      setState(() {
        _opsaun = (j['opsaun'] as List).map((o) => (o as Map).cast<String, dynamic>()).toList();
        _pedidu = j['nada_pedidu'] as String;
        _chat = j['nada_chat'] as String;
      });
    }).catchError((e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    });
  }

  Future<void> _rai(String kampu, String valor) async {
    setState(() {
      if (kampu == 'nada_pedidu') {
        _pedidu = valor;
      } else {
        _chat = valor;
      }
      _raiOna = false;
    });
    Nada.rona(valor);
    try {
      await Api.i.post('nada/', {kampu: valor});
      Nada.nadaPedidu = _pedidu;
      Nada.nadaChat = _chat;
      if (mounted) setState(() => _raiOna = true);
    } catch (e) {
      if (mounted) hatuduMensajem(context, t('nada_erro'), erro: true);
    }
  }

  Widget _grupu(String titulu, IconData ikon, String kampu, String atual) {
    return Card(
      margin: const EdgeInsets.fromLTRB(12, 8, 12, 4),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Container(
          color: Kor.dk(const Color(0xFFE8E9F5), const Color(0xFF23263F)),
          padding: const EdgeInsets.all(12),
          child: Row(children: [
            Icon(ikon, color: Kor.navyTeks),
            const SizedBox(width: 8),
            Expanded(child: Text(titulu, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
          ]),
        ),
        ..._opsaun.map((o) => ListTile(
              leading: Icon(atual == o['valor'] ? Icons.radio_button_checked : Icons.radio_button_off,
                  color: atual == o['valor'] ? Kor.navyTeks : Kor.teksKinur),
              title: Text('${o['teks']}'),
              trailing: IconButton(
                tooltip: t('nada_rona'),
                icon: Icon(Icons.play_circle_outline, color: Kor.navyTeks),
                onPressed: () => Nada.rona(o['valor'] as String),
              ),
              onTap: () => _rai(kampu, o['valor'] as String),
            )),
      ]),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Row(children: [const Icon(Icons.music_note), const SizedBox(width: 8), Text(t('menu_nada'))])),
      body: _opsaun.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : ListView(padding: const EdgeInsets.only(bottom: 24), children: [
              Container(
                margin: const EdgeInsets.fromLTRB(12, 12, 12, 4),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(color: Kor.dk(const Color(0xFFD1ECF1), const Color(0xFF17243D)), borderRadius: BorderRadius.circular(10)),
                child: Row(children: [
                  Icon(Icons.info_outline, color: Kor.dk(const Color(0xFF0C5460), const Color(0xFFA5F3FC))),
                  const SizedBox(width: 8),
                  Expanded(child: Text(t('nada_info'), style: TextStyle(color: Kor.dk(const Color(0xFF0C5460), const Color(0xFFA5F3FC))))),
                ]),
              ),
              _grupu(t('nada_titulu_pedidu'), Icons.notifications, 'nada_pedidu', _pedidu),
              _grupu(t('nada_titulu_chat'), Icons.forum, 'nada_chat', _chat),
              if (_raiOna)
                Padding(
                  padding: const EdgeInsets.all(12),
                  child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
                    const Icon(Icons.check, color: Kor.matak),
                    const SizedBox(width: 4),
                    Text(t('nada_rai_ona'), style: const TextStyle(color: Kor.matak)),
                  ]),
                ),
            ]),
    );
  }
}
