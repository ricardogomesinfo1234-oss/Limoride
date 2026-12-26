import 'dart:async';

import 'package:flutter/material.dart';

import 'api.dart';
import 'chat.dart';
import 'chat_lista.dart';
import 'konfig.dart';
import 'lian.dart';
import 'nada.dart';
import 'notif.dart';

/// Butaun globo (hanesan header web): hili lian Tetun / Indonesia / English / Português
class TrokaLianButaun extends StatelessWidget {
  const TrokaLianButaun({super.key});

  @override
  Widget build(BuildContext context) {
    return PopupMenuButton<String>(
      tooltip: 'Lian',
      icon: const Icon(Icons.language),
      onSelected: (v) => v == '_tema' ? Tema.troka() : Lian.troka(v),
      itemBuilder: (ctx) => [
        ...Lian.lista.map((l) => CheckedPopupMenuItem<String>(
              value: l['kodigu']!,
              checked: Lian.kodigu == l['kodigu'],
              child: Text(l['naran']!),
            )),
        const PopupMenuDivider(),
        // Modu nakukun / naroman (hanesan butaun lua / loron iha web)
        PopupMenuItem<String>(
          value: '_tema',
          child: Row(children: [
            Icon(Tema.nakukun.value ? Icons.light_mode : Icons.dark_mode,
                size: 20, color: Theme.of(ctx).colorScheme.onSurface),
            const SizedBox(width: 12),
            Text(t('tema_troka', 'Modu nakukun / naroman')),
          ]),
        ),
      ],
    );
  }
}

/// Ikon chat iha header (hanesan web): badge mensajem seidauk lee, mosu de'it bainhira iha chat.
/// Mensajem foun: toka nada chat + avizu iha leten (Android la hatudu notifikasaun FCM bainhira aplikasaun
/// loke hela). Klik ikon = lista chat; klik avizu = loke chat ne'e.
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
  StreamSubscription? _notif;
  static int? _avizuIkus; // id mensajem ikus ne'ebé avizu ona (null = seidauk karga dahuluk)
  static OverlayEntry? _avizu;

  @override
  void initState() {
    super.initState();
    _koko();
    _timer = Timer.periodic(const Duration(seconds: 6), (_) => _koko());
    _notif = Notif.foreground.listen((_) => _koko()); // FCM to'o: la hein segundu 6
  }

  @override
  void dispose() {
    _timer?.cancel();
    _notif?.cancel();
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
      final ikus = (j['ikus'] as Map?)?.cast<String, dynamic>();
      final id = (ikus?['id'] as num?)?.toInt() ?? 0;
      final foun = _avizuIkus != null && id > _avizuIkus!;
      if (id > (_avizuIkus ?? -1)) _avizuIkus = id;
      if (foun && ikus!['pedidu'] != ChatEkran.lokeHela) _hatuduAvizu(ikus);
    } catch (_) {}
  }

  /// Avizu mensajem foun iha ekran nia leten (segundu 6): naran + testu
  void _hatuduAvizu(Map<String, dynamic> m) {
    final overlay = Overlay.maybeOf(context, rootOverlay: true);
    if (overlay == null) return;
    _avizu?.remove();
    late final OverlayEntry e;
    void taka() {
      if (_avizu != e) return;
      e.remove();
      _avizu = null;
    }

    e = OverlayEntry(
      builder: (ctx) => Positioned(
        top: MediaQuery.of(ctx).padding.top + 8,
        left: 10,
        right: 10,
        child: Material(
          elevation: 8,
          borderRadius: BorderRadius.circular(14),
          color: Colors.white,
          child: ListTile(
            leading: const CircleAvatar(backgroundColor: Kor.navy, child: Icon(Icons.forum, color: Colors.white)),
            title: Text('${m['naran']}',
                maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800)),
            subtitle: Text('${m['teks']}', maxLines: 2, overflow: TextOverflow.ellipsis),
            trailing: IconButton(icon: const Icon(Icons.close), onPressed: taka),
            onTap: () {
              taka();
              if (!mounted) return;
              Navigator.push(context, MaterialPageRoute(
                builder: (_) => ChatEkran(
                    pediduId: (m['pedidu'] as num).toInt(), titulu: '${m['naran']}', lalais: widget.lalais),
              )).then((_) => _koko());
            },
          ),
        ),
      ),
    );
    _avizu = e;
    overlay.insert(e);
    Timer(const Duration(seconds: 6), taka);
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

/// Indikador sinyal iha header: matak = internet di'ak, kinur = neineik, mean = la iha internet.
/// Klik = esplika ba uza-na'in. Kór muda automátiku tuir pedidu API ikus.
class IndikadorSinyal extends StatelessWidget {
  const IndikadorSinyal({super.key});

  static (Color, String) _info(Sinyal s) => switch (s) {
        Sinyal.diak => (const Color(0xFF22C55E), t('sinyal_diak', 'Internet di\'ak')),
        Sinyal.neineik => (const Color(0xFFFACC15), t('sinyal_neineik', 'Internet neineik. Hein uitoan.')),
        Sinyal.laIha => (const Color(0xFFEF4444), t('sinyal_la_iha', 'La iha internet. Aplikasaun sei koko fali automátiku.')),
      };

  @override
  Widget build(BuildContext context) => ValueListenableBuilder<Sinyal>(
        valueListenable: Api.i.sinyal,
        builder: (_, s, __) {
          final (kor, teks) = _info(s);
          return IconButton(
            tooltip: teks,
            onPressed: () => ScaffoldMessenger.of(context)
              ..hideCurrentSnackBar()
              ..showSnackBar(SnackBar(content: Text(teks), duration: const Duration(seconds: 3))),
            icon: Container(
              width: 14,
              height: 14,
              decoration: BoxDecoration(
                color: kor,
                shape: BoxShape.circle,
                border: Border.all(color: Colors.white, width: 2),
              ),
            ),
          );
        },
      );
}
