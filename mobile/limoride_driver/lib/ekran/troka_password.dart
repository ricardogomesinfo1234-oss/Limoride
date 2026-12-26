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
  // Ikon matan: hatudu / subar password (kada kampu)
  final _subar = [true, true, true];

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
            decoration: BoxDecoration(color: Kor.dk(const Color(0xFFFFF3CD), const Color(0xFF3A2E10)), borderRadius: BorderRadius.circular(12)),
            child: Text(t('tenke_troka_password')),
          ),
        _kampu(0, _tuan, t('lbl_old_password')),
        const SizedBox(height: 12),
        _kampu(1, _foun, t('lbl_new_password1')),
        const SizedBox(height: 12),
        _kampu(2, _foun2, t('lbl_new_password2')),
        const SizedBox(height: 22),
        ElevatedButton(
          onPressed: _hein ? null : _rai,
          child: _hein ? const CircularProgressIndicator(color: Colors.white) : Text(t('rai')),
        ),
        if (!widget.obrigatoriu) TextButton(onPressed: () => Navigator.pop(context), child: Text(t('fila'))),
      ]),
    );
  }

  /// Kampu password ho ikon matan (klik = hatudu / subar password), hanesan web
  Widget _kampu(int i, TextEditingController c, String label) => TextField(
        controller: c,
        obscureText: _subar[i],
        decoration: InputDecoration(
          labelText: label,
          suffixIcon: IconButton(
            tooltip: t('hatudu_password'),
            icon: Icon(_subar[i] ? Icons.visibility : Icons.visibility_off),
            onPressed: () => setState(() => _subar[i] = !_subar[i]),
          ),
        ),
      );
}
