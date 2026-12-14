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

  /// Bandeira emoji husi kodigu ISO (ex: TL -> 🇹🇱)
  static String _bandeira(String iso) => iso.length == 2
      ? String.fromCharCodes(iso.toUpperCase().codeUnits.map((c) => 0x1F1E6 + c - 65))
      : '';

  Map<String, dynamic>? get _nasaunAgora =>
      _nasaun.where((n) => n['naran'] == _nasaunHili).firstOrNull;

  Widget _butaunNasaun() {
    final n = _nasaunAgora;
    return InkWell(
      onTap: _nasaun.isEmpty ? null : _hiliNasaun,
      child: InputDecorator(
        decoration: InputDecoration(
            labelText: t('app_kodigu_telefone', 'Kodigu'), suffixIcon: const Icon(Icons.arrow_drop_down)),
        child: Row(children: [
          Text(n == null ? '🇹🇱' : _bandeira('${n['iso']}'), style: const TextStyle(fontSize: 22)),
          const SizedBox(width: 6),
          Flexible(
              child: Text(n == null ? '+670' : '${n['kodigu']}',
                  overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w600))),
        ]),
      ),
    );
  }

  /// Lista nasaun ho bandeira, naran no kodigu; bele buka tuir naran ka kodigu
  Future<void> _hiliNasaun() async {
    var buka = '';
    final hili = await showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (ctx) => StatefulBuilder(builder: (ctx, setS) {
        final q = buka.toLowerCase();
        final lista = _nasaun
            .where((n) => q.isEmpty || '${n['naran']} ${n['kodigu']}'.toLowerCase().contains(q))
            .toList();
        return SizedBox(
          height: MediaQuery.of(ctx).size.height * .75,
          child: Column(children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
              child: TextField(
                autofocus: true,
                decoration: InputDecoration(
                    prefixIcon: const Icon(Icons.search), hintText: t('buka_nasaun', 'Buka nasaun ka kodigu')),
                onChanged: (v) => setS(() => buka = v.trim()),
              ),
            ),
            Expanded(
              child: ListView.builder(
                itemCount: lista.length,
                itemBuilder: (_, i) {
                  final n = lista[i];
                  return ListTile(
                    selected: n['naran'] == _nasaunHili,
                    leading: Text(_bandeira('${n['iso']}'), style: const TextStyle(fontSize: 26)),
                    title: Text('${n['naran']}'),
                    trailing: Text('${n['kodigu']}', style: const TextStyle(fontWeight: FontWeight.w700)),
                    onTap: () => Navigator.pop(ctx, n['naran'] as String),
                  );
                },
              ),
            ),
          ]),
        );
      }),
    );
    if (hili != null && mounted) setState(() => _nasaunHili = hili);
  }

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        body: SafeArea(
          child: Column(children: [
            const Align(alignment: Alignment.topRight, child: TrokaLianButaun()),
            const Logo(size: 180),
            const SizedBox(height: 10),
            const Text('OJEK ONLINE',
                style: TextStyle(fontSize: 28, fontWeight: FontWeight.w900, color: Kor.navy, letterSpacing: 1)),
            const SizedBox(height: 10),
            TabBar(
              labelColor: Kor.navy,
              indicatorColor: Kor.laranja,
              labelStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
              tabs: [Tab(text: t('tab_tama')), Tab(text: t('menu_daftar_kliente'))],  // Login uluk, depois Rejistu
            ),
            Expanded(
              child: TabBarView(children: [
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
                    const SizedBox(height: 18),
                    // Seidauk iha konta: ba tab Rejistu
                    Builder(
                      builder: (ctx) => TextButton.icon(
                        onPressed: () => DefaultTabController.of(ctx).animateTo(1),
                        icon: const Icon(Icons.person_add_alt_1),
                        label: Text('${t('seidauk_iha_konta')} ${t('menu_daftar_kliente')}'),
                      ),
                    ),
                  ]),
                ),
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
                        // Kodigu telefone ho bandeira nasaun (klik -> lista ho buka)
                        SizedBox(width: 130, child: _butaunNasaun()),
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
              ]),
            ),
          ]),
        ),
      ),
    );
  }
}
