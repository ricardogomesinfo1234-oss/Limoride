import 'dart:async';

import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import 'mapa.dart';

/// Hakerek kodigu 6 dígitu husi email -> tama aplikasaun (la husu fali iha telemovel ne'e).
class KodiguEkran extends StatefulWidget {
  final String email;
  final int espera, validu;
  const KodiguEkran({super.key, required this.email, required this.espera, required this.validu});

  @override
  State<KodiguEkran> createState() => _KodiguEkranState();
}

class _KodiguEkranState extends State<KodiguEkran> {
  final _kodigu = TextEditingController();
  late int _espera = widget.espera;
  Timer? _timer;
  bool _hein = false;

  @override
  void initState() {
    super.initState();
    _timer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (_espera > 0 && mounted) setState(() => _espera--);
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    _kodigu.dispose();
    super.dispose();
  }

  Future<void> _konfirma() async {
    final k = _kodigu.text.trim();
    if (k.length != 6) {
      hatuduMensajem(context, 'Kodigu iha numeru 6.', erro: true);
      return;
    }
    setState(() => _hein = true);
    try {
      final j = await Api.i.post('auth/kliente/konfirma/', {'email': widget.email, 'kodigu': k});
      await Api.i.raiToken(j['token'] as String);
      await Notif.rejistuToken();
      if (!mounted) return;
      Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const MapaEkran()), (_) => false);
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _hein = false);
    }
  }

  Future<void> _harukaFali() async {
    try {
      final j = await Api.i.post('auth/kliente/haruka-fali/', {'email': widget.email});
      setState(() => _espera = (j['espera'] as num?)?.toInt() ?? 60);
      if (mounted) hatuduMensajem(context, 'Kodigu foun haruka ona ba email.');
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Konfirma email')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const Icon(Icons.mark_email_read, size: 72, color: Kor.navy),
          const SizedBox(height: 12),
          Text('Kodigu haruka ona ba\n${widget.email}',
              textAlign: TextAlign.center, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
          const SizedBox(height: 6),
          const Text('Haree mós iha pasta Spam.', textAlign: TextAlign.center, style: TextStyle(color: Colors.black54)),
          const SizedBox(height: 24),
          TextField(
            controller: _kodigu,
            keyboardType: TextInputType.number,
            maxLength: 6,
            textAlign: TextAlign.center,
            autofocus: true,
            autofillHints: const [AutofillHints.oneTimeCode],
            style: const TextStyle(fontSize: 30, letterSpacing: 12, fontWeight: FontWeight.w800),
            decoration: const InputDecoration(hintText: '000000', counterText: ''),
            onChanged: (v) {
              if (v.length == 6) _konfirma();
            },
          ),
          const SizedBox(height: 20),
          ElevatedButton(
            onPressed: _hein ? null : _konfirma,
            child: _hein ? const CircularProgressIndicator(color: Colors.white) : const Text('Konfirma'),
          ),
          const SizedBox(height: 12),
          TextButton(
            onPressed: _espera > 0 ? null : _harukaFali,
            child: Text(_espera > 0 ? 'Haruka fali iha ${minutuSegundu(_espera)}' : 'Haruka kodigu fali'),
          ),
        ]),
      ),
    );
  }
}
