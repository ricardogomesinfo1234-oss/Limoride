import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import 'dashboard.dart';

/// Troka password. obrigatoriu = password foin husi admin: tenke troka molok uza aplikasaun.
class TrokaPasswordEkran extends StatefulWidget {
  final bool obrigatoriu;
  const TrokaPasswordEkran({super.key, this.obrigatoriu = false});

  @override
  State<TrokaPasswordEkran> createState() => _TrokaPasswordEkranState();
}

class _TrokaPasswordEkranState extends State<TrokaPasswordEkran> {
  final _tuan = TextEditingController();
  final _foun = TextEditingController();
  final _foun2 = TextEditingController();
  bool _hein = false;

  Future<void> _rai() async {
    if (_foun.text != _foun2.text) {
      hatuduMensajem(context, 'Password foun la hanesan.', erro: true);
      return;
    }
    setState(() => _hein = true);
    try {
      final j = await Api.i.post('auth/troka-password/', {
        'password_tuan': _tuan.text,
        'password_foun': _foun.text,
        'password_foun2': _foun2.text,
      });
      if (!mounted) return;
      hatuduMensajem(context, j['mensajem'] ?? 'Password troka ona.');
      if (widget.obrigatoriu) {
        Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const DashboardEkran()), (_) => false);
      } else {
        Navigator.pop(context);
      }
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _hein = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Troka password'), automaticallyImplyLeading: !widget.obrigatoriu),
      body: ListView(padding: const EdgeInsets.all(20), children: [
        if (widget.obrigatoriu)
          Container(
            padding: const EdgeInsets.all(12),
            margin: const EdgeInsets.only(bottom: 16),
            decoration: BoxDecoration(color: Kor.laranja.withOpacity(0.15), borderRadius: BorderRadius.circular(12)),
            child: const Text('Password ne\'e husi admin. Troka ba password rasik molok uza aplikasaun.'),
          ),
        TextField(controller: _tuan, obscureText: true, decoration: const InputDecoration(labelText: 'Password agora')),
        const SizedBox(height: 12),
        TextField(controller: _foun, obscureText: true, decoration: const InputDecoration(labelText: 'Password foun (min 8)')),
        const SizedBox(height: 12),
        TextField(controller: _foun2, obscureText: true, decoration: const InputDecoration(labelText: 'Hakerek fali password foun')),
        const SizedBox(height: 22),
        ElevatedButton(
          onPressed: _hein ? null : _rai,
          child: _hein ? const CircularProgressIndicator(color: Colors.white) : const Text('Rai'),
        ),
      ]),
    );
  }
}
