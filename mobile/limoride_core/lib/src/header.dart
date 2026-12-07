import 'dart:async';

import 'package:flutter/material.dart';

import 'api.dart';
import 'chat_lista.dart';
import 'konfig.dart';
import 'lian.dart';
import 'nada.dart';

/// Butaun globo (hanesan header web): hili lian Tetun / Indonesia / English / Português
class TrokaLianButaun extends StatelessWidget {
  const TrokaLianButaun({super.key});

  @override
  Widget build(BuildContext context) {
    return PopupMenuButton<String>(
      tooltip: 'Lian',
      icon: const Icon(Icons.language),
      onSelected: Lian.troka,
      itemBuilder: (_) => Lian.lista
          .map((l) => CheckedPopupMenuItem<String>(
                value: l['kodigu']!,
                checked: Lian.kodigu == l['kodigu'],
                child: Text(l['naran']!),
              ))
          .toList(),
    );
  }
}

/// Ikon chat iha header (hanesan web): badge mensajem seidauk lee, mosu de'it bainhira iha chat.
/// Mensajem foun: toka nada chat. Klik = lista chat.
class ChatIkonButaun extends StatefulWidget {
  final List<String> lalais;
  const ChatIkonButaun({super.key, this.lalais = const []});

  @override
  State<ChatIkonButaun> createState() => _ChatIkonButaunState();
}

class _ChatIkonButaunState extends State<ChatIkonButaun> {
  int _n = 0;
  bool _hatudu = false;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _koko();
    _timer = Timer.periodic(const Duration(seconds: 6), (_) => _koko());
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _koko() async {
    try {
      final j = await Api.i.get('chat/foun/');
      final n = (j['n'] as num?)?.toInt() ?? 0;
      if (!mounted) return;
      if (n > _n) Nada.tokaDalaIda('chat');
      setState(() {
        _n = n;
        _hatudu = j['hatudu'] == true;
      });
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    if (!_hatudu) return const SizedBox.shrink();
    return IconButton(
      tooltip: t('chat'),
      onPressed: () async {
        await Navigator.push(context, MaterialPageRoute(builder: (_) => ChatListaEkran(lalais: widget.lalais)));
        _koko();
      },
      icon: Badge(
        isLabelVisible: _n > 0,
        backgroundColor: Kor.mean,
        label: Text('$_n'),
        child: const Icon(Icons.forum),
      ),
    );
  }
}
