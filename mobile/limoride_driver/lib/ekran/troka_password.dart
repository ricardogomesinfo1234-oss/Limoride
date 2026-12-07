import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import 'dashboard.dart';

/// Troka password (hanesan web). obrigatoriu = password foin husi admin: tenke troka molok uza aplikasaun.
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
      hatuduMensajem(context, t('erro_password_la_hanesan', 'Password foun la hanesan.'), erro: true);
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
      hatuduMensajem(context, j['mensajem'] ?? t('password_troka_ok'));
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
      appBar: AppBar(title: Text(t('troka_password')), automaticallyImplyLeading: !widget.obrigatoriu),
      body: ListView(padding: const EdgeInsets.all(20), children: [
        if (widget.obrigatoriu)
          Container(
            padding: const EdgeInsets.all(12),
            margin: const EdgeInsets.only(bottom: 16),
            decoration: BoxDecoration(color: const Color(0xFFFFF3CD), borderRadius: BorderRadius.circular(12)),
            child: Text(t('tenke_troka_password')),
          ),
        TextField(controller: _tuan, obscureText: true, decoration: InputDecoration(labelText: t('lbl_old_password'))),
        const SizedBox(height: 12),
        TextField(controller: _foun, obscureText: true, decoration: InputDecoration(labelText: t('lbl_new_password1'))),
        const SizedBox(height: 12),
        TextField(controller: _foun2, obscureText: true, decoration: InputDecoration(labelText: t('lbl_new_password2'))),
        const SizedBox(height: 22),
        ElevatedButton(
          onPressed: _hein ? null : _rai,
          child: _hein ? const CircularProgressIndicator(color: Colors.white) : Text(t('rai')),
        ),
        if (!widget.obrigatoriu) TextButton(onPressed: () => Navigator.pop(context), child: Text(t('fila'))),
      ]),
    );
  }
}
