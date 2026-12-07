import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import 'kodigu.dart';

/// Ekran dahuluk: Rejistu (naran, email, telefone) ka Tama (email de'it). Kodigu 6 dígitu haruka ba email.
class TamaEkran extends StatefulWidget {
  const TamaEkran({super.key});

  @override
  State<TamaEkran> createState() => _TamaEkranState();
}

class _TamaEkranState extends State<TamaEkran> {
  final _formRejistu = GlobalKey<FormState>();
  final _naran = TextEditingController();
  final _email = TextEditingController();
  final _telefone = TextEditingController();
  final _emailTama = TextEditingController();
  List<Map<String, dynamic>> _nasaun = [];
  String _nasaunHili = 'Timor-Leste';
  bool _hein = false;

  @override
  void initState() {
    super.initState();
    Api.i.get('auth/nasaun/').then((j) {
      if (mounted) setState(() => _nasaun = (j['nasaun'] as List).map((n) => (n as Map).cast<String, dynamic>()).toList());
    }).catchError((_) {});
  }

  Future<void> _rejistu() async {
    if (!_formRejistu.currentState!.validate()) return;
    setState(() => _hein = true);
    try {
      final email = _email.text.trim().toLowerCase();
      final j = await Api.i.post('auth/kliente/rejistu/', {
        'naran_kompletu': _naran.text.trim(),
        'email': email,
        'nasaun': _nasaunHili,
        'numeru_telefone': _telefone.text.trim(),
      });
      _baKodigu(email, j);
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _hein = false);
    }
  }

  Future<void> _tama() async {
    final email = _emailTama.text.trim().toLowerCase();
    if (!email.contains('@')) {
      hatuduMensajem(context, 'Hakerek email loos.', erro: true);
      return;
    }
    setState(() => _hein = true);
    try {
      final j = await Api.i.post('auth/kliente/tama/', {'email': email});
      _baKodigu(email, j);
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _hein = false);
    }
  }

  void _baKodigu(String email, Map<String, dynamic> j) {
    if (!mounted) return;
    Navigator.push(context, MaterialPageRoute(
      builder: (_) => KodiguEkran(
        email: email,
        espera: (j['espera'] as num?)?.toInt() ?? 60,
        validu: (j['validu'] as num?)?.toInt() ?? 180,
      ),
    ));
  }

  Widget _kabesa() => Column(children: const [
        SizedBox(height: 28),
        Logo(size: 92),
        SizedBox(height: 12),
        Text('LIMORIDE', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w900, color: Kor.navy, letterSpacing: 1)),
        Text('Ojek no kareta online', style: TextStyle(color: Colors.black54)),
        SizedBox(height: 14),
      ]);

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        body: SafeArea(
          child: Column(children: [
            _kabesa(),
            const TabBar(
              labelColor: Kor.navy,
              indicatorColor: Kor.laranja,
              labelStyle: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
              tabs: [Tab(text: 'Rejistu'), Tab(text: 'Iha konta ona')],
            ),
            Expanded(
              child: TabBarView(children: [
                // ---------- Rejistu ----------
                SingleChildScrollView(
                  padding: const EdgeInsets.all(20),
                  child: Form(
                    key: _formRejistu,
                    child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                      TextFormField(
                        controller: _naran,
                        textCapitalization: TextCapitalization.words,
                        decoration: const InputDecoration(labelText: 'Naran kompletu', prefixIcon: Icon(Icons.person)),
                        validator: (v) => (v ?? '').trim().length < 3 ? 'Hakerek naran kompletu' : null,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _email,
                        keyboardType: TextInputType.emailAddress,
                        autocorrect: false,
                        decoration: const InputDecoration(labelText: 'Email', prefixIcon: Icon(Icons.email)),
                        validator: (v) => (v ?? '').contains('@') ? null : 'Hakerek email loos',
                      ),
                      const SizedBox(height: 12),
                      Row(children: [
                        SizedBox(
                          width: 130,
                          child: DropdownButtonFormField<String>(
                            value: _nasaun.any((n) => n['naran'] == _nasaunHili) ? _nasaunHili : null,
                            isExpanded: true,
                            decoration: const InputDecoration(labelText: 'Kodigu'),
                            items: _nasaun
                                .map((n) => DropdownMenuItem(
                                      value: n['naran'] as String,
                                      child: Text('${n['kodigu']} ${n['naran']}', overflow: TextOverflow.ellipsis),
                                    ))
                                .toList(),
                            onChanged: (v) => setState(() => _nasaunHili = v ?? 'Timor-Leste'),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: TextFormField(
                            controller: _telefone,
                            keyboardType: TextInputType.phone,
                            decoration: const InputDecoration(labelText: 'Numeru telefone', hintText: '77000000'),
                            validator: (v) {
                              final n = (v ?? '').replaceAll(' ', '');
                              return RegExp(r'^\d{6,15}$').hasMatch(n) ? null : '6-15 numeru';
                            },
                          ),
                        ),
                      ]),
                      const SizedBox(height: 22),
                      ElevatedButton(
                        onPressed: _hein ? null : _rejistu,
                        child: _hein ? const CircularProgressIndicator(color: Colors.white) : const Text('Kontinua'),
                      ),
                      const SizedBox(height: 10),
                      const Text('Kodigu konfirmasaun 6 dígitu sei haruka ba ita-nia email.',
                          textAlign: TextAlign.center, style: TextStyle(color: Colors.black54)),
                    ]),
                  ),
                ),
                // ---------- Tama (iha konta ona) ----------
                SingleChildScrollView(
                  padding: const EdgeInsets.all(20),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                    TextField(
                      controller: _emailTama,
                      keyboardType: TextInputType.emailAddress,
                      autocorrect: false,
                      decoration: const InputDecoration(labelText: 'Email rejistu', prefixIcon: Icon(Icons.email)),
                    ),
                    const SizedBox(height: 22),
                    ElevatedButton(
                      onPressed: _hein ? null : _tama,
                      child: _hein ? const CircularProgressIndicator(color: Colors.white) : const Text('Haruka kodigu'),
                    ),
                  ]),
                ),
              ]),
            ),
          ]),
        ),
      ),
    );
  }
}
