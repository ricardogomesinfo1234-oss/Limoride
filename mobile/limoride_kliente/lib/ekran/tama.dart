import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import 'kodigu.dart';

/// Ekran dahuluk (hanesan web): Rejistu Kliente (naran, email, telefone) ka Tama (email de'it).
/// Kodigu 6 dígitu haruka ba email.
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
      hatuduMensajem(context, t('erro_invalidu', 'Email la loos.'), erro: true);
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
    // Email la sai: kodigu iha painel Admin/Staff -> ba ekran kodigu nafatin ho mensajem
    if (j['email_falha'] == true) {
      hatuduMensajem(context, (j['mensajem'] as String?) ?? t('kodigu_husu_admin'), erro: true);
    }
    Navigator.push(context, MaterialPageRoute(
      builder: (_) => KodiguEkran(
        email: email,
        espera: (j['espera'] as num?)?.toInt() ?? 60,
        validu: (j['validu'] as num?)?.toInt() ?? 180,
      ),
    ));
  }

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        body: SafeArea(
          child: Column(children: [
            const Align(alignment: Alignment.topRight, child: TrokaLianButaun()),
            const Logo(size: 88),
            const SizedBox(height: 10),
            const Text('LIMORIDE',
                style: TextStyle(fontSize: 28, fontWeight: FontWeight.w900, color: Kor.navy, letterSpacing: 1)),
            const SizedBox(height: 10),
            TabBar(
              labelColor: Kor.navy,
              indicatorColor: Kor.laranja,
              labelStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
              tabs: [Tab(text: t('menu_daftar_kliente')), Tab(text: t('iha_konta_ona'))],
            ),
            Expanded(
              child: TabBarView(children: [
                // ---------- Rejistu Kliente ----------
                SingleChildScrollView(
                  padding: const EdgeInsets.all(20),
                  child: Form(
                    key: _formRejistu,
                    child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                      Text(t('rejistu_instrusaun'), style: const TextStyle(color: Colors.black54)),
                      const SizedBox(height: 14),
                      TextFormField(
                        controller: _naran,
                        textCapitalization: TextCapitalization.words,
                        decoration: InputDecoration(labelText: t('lbl_naran_kompletu'), prefixIcon: const Icon(Icons.person)),
                        validator: (v) => (v ?? '').trim().length < 3 ? t('erro_obrigatoriu') : null,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _email,
                        keyboardType: TextInputType.emailAddress,
                        autocorrect: false,
                        decoration: InputDecoration(labelText: t('lbl_email'), prefixIcon: const Icon(Icons.email)),
                        validator: (v) => (v ?? '').contains('@') ? null : t('erro_invalidu'),
                      ),
                      const SizedBox(height: 12),
                      Row(children: [
                        SizedBox(
                          width: 130,
                          child: DropdownButtonFormField<String>(
                            initialValue: _nasaun.any((n) => n['naran'] == _nasaunHili) ? _nasaunHili : null,
                            isExpanded: true,
                            decoration: InputDecoration(labelText: t('app_kodigu_telefone', 'Kodigu')),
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
                            decoration: InputDecoration(labelText: t('lbl_numeru_telefone'), hintText: '77000000'),
                            validator: (v) {
                              final n = (v ?? '').replaceAll(' ', '');
                              return RegExp(r'^\d{6,15}$').hasMatch(n) ? null : t('erro_invalidu');
                            },
                          ),
                        ),
                      ]),
                      const SizedBox(height: 22),
                      ElevatedButton(
                        onPressed: _hein ? null : _rejistu,
                        child: _hein ? const CircularProgressIndicator(color: Colors.white) : Text(t('haruka_kodigu')),
                      ),
                    ]),
                  ),
                ),
                // ---------- Tama (iha konta ona) ----------
                SingleChildScrollView(
                  padding: const EdgeInsets.all(20),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                    Text(t('tama_instrusaun'), style: const TextStyle(color: Colors.black54)),
                    const SizedBox(height: 14),
                    TextField(
                      controller: _emailTama,
                      keyboardType: TextInputType.emailAddress,
                      autocorrect: false,
                      decoration: InputDecoration(labelText: t('lbl_email'), prefixIcon: const Icon(Icons.email)),
                    ),
                    const SizedBox(height: 22),
                    ElevatedButton(
                      onPressed: _hein ? null : _tama,
                      child: _hein ? const CircularProgressIndicator(color: Colors.white) : Text(t('haruka_kodigu')),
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
