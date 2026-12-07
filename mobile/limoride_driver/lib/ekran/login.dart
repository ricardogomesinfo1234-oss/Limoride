import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import 'dashboard.dart';
import 'troka_password.dart';

/// Login driver: email + password (husi admin LIMORIDE).
class LoginEkran extends StatefulWidget {
  const LoginEkran({super.key});

  @override
  State<LoginEkran> createState() => _LoginEkranState();
}

class _LoginEkranState extends State<LoginEkran> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _subar = true, _hein = false;

  Future<void> _tama() async {
    if (!_email.text.contains('@') || _password.text.isEmpty) {
      hatuduMensajem(context, 'Hakerek email no password.', erro: true);
      return;
    }
    setState(() => _hein = true);
    try {
      final j = await Api.i.post('auth/driver/login/', {'email': _email.text.trim(), 'password': _password.text});
      await Api.i.raiToken(j['token'] as String);
      await Notif.rejistuToken();
      final ime = Ime.fromJson((j['user'] as Map).cast());
      if (!mounted) return;
      Navigator.of(context).pushAndRemoveUntil(
        MaterialPageRoute(builder: (_) => ime.trokaPassword ? const TrokaPasswordEkran(obrigatoriu: true) : const DashboardEkran()),
        (_) => false,
      );
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _hein = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Kor.navy,
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              const Center(child: Logo(size: 100)),
              const SizedBox(height: 14),
              const Text('LIMORIDE Driver',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: Colors.white, fontSize: 26, fontWeight: FontWeight.w900)),
              const Text('Tama ho konta husi admin',
                  textAlign: TextAlign.center, style: TextStyle(color: Kor.laranjaKlaru)),
              const SizedBox(height: 28),
              TextField(
                controller: _email,
                keyboardType: TextInputType.emailAddress,
                autocorrect: false,
                decoration: const InputDecoration(labelText: 'Email', prefixIcon: Icon(Icons.email)),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _password,
                obscureText: _subar,
                decoration: InputDecoration(
                  labelText: 'Password',
                  prefixIcon: const Icon(Icons.lock),
                  suffixIcon: IconButton(
                    icon: Icon(_subar ? Icons.visibility : Icons.visibility_off),
                    onPressed: () => setState(() => _subar = !_subar),
                  ),
                ),
                onSubmitted: (_) => _tama(),
              ),
              const SizedBox(height: 22),
              ElevatedButton(
                style: ElevatedButton.styleFrom(backgroundColor: Kor.laranja, foregroundColor: Kor.navyNakukun),
                onPressed: _hein ? null : _tama,
                child: _hein ? const CircularProgressIndicator() : const Text('Tama'),
              ),
            ]),
          ),
        ),
      ),
    );
  }
}
