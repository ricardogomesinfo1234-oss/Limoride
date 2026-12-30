import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:limoride_core/limoride_core.dart';

import 'mapa.dart';

/// Hakerek kodigu 6 dígitu husi email -> tama aplikasaun (hanesan pájina konfirma web).
class KodiguEkran extends StatefulWidget {
  final String email;
  final int espera, validu;
  const KodiguEkran({super.key, required this.email, required this.espera, required this.validu});

  @override
  State<KodiguEkran> createState() => _KodiguEkranState();
}

class _KodiguEkranState extends State<KodiguEkran> with WidgetsBindingObserver {
  final _kodigu = TextEditingController();
  String? _kolaIkus; // kodigu husi clipboard ne'ebé koko ona (la koko dala rua)
  late int _espera = widget.espera;
  late int _validu = widget.validu;
  Timer? _timer;
  bool _hein = false;
  int _auto = 0; // dala hira kodigu foun haruka automátiku (maks 3: la haruka email la para)

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _kolaAuto();
    _timer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!mounted) return;
      setState(() {
        if (_espera > 0) _espera--;
        if (_validu > 0) _validu--;
      });
      // Kodigu hotu ona: haruka kodigu foun ba email automátiku (hanesan pájina web)
      if (_validu == 0 && _espera == 0 && !_hein && _auto < 3) {
        _auto++;
        _harukaFali(auto: true);
      }
    });
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    _kodigu.dispose();
    super.dispose();
  }

  /// Kliente kopia kodigu iha Gmail (butaun 'Copy code' / kopia), fila ba aplikasaun: kodigu tama automátiku.
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) _kolaAuto();
  }

  /// Kodigu 6 dígitu iha clipboard -> hakerek iha kampu no konfirma. butaun = kliente klik 'Kola kodigu'.
  Future<void> _kolaAuto({bool butaun = false}) async {
    if (_hein) return;
    final teks = (await Clipboard.getData(Clipboard.kTextPlain))?.text ?? '';
    final k = RegExp(r'(?<!\d)\d{6}(?!\d)').firstMatch(teks)?.group(0);
    if (!mounted) return;
    if (k == null) {
      if (butaun) hatuduMensajem(context, t('kodigu_la_iha_kopia'), erro: true);
      return;
    }
    if (!butaun && k == _kolaIkus) return;
    _kolaIkus = k;
    _kodigu.text = k;
    _konfirma();
  }

  Future<void> _konfirma() async {
    final k = _kodigu.text.trim();
    if (k.length != 6) {
      hatuduMensajem(context, t('erro_kodigu'), erro: true);
      return;
    }
    setState(() => _hein = true);
    try {
      final j = await Api.i.post('auth/kliente/konfirma/', {'email': widget.email, 'kodigu': k});
      await Api.i.raiToken(j['token'] as String);
      await Notif.rejistuToken();
      Nada.karrega();
      Tarifa.karrega();
      if (!mounted) return;
      Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const MapaEkran()), (_) => false);
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _hein = false);
    }
  }

  Future<void> _harukaFali({bool auto = false}) async {
    _hein = true;
    try {
      final j = await Api.i.post('auth/kliente/haruka-fali/', {'email': widget.email, if (auto) 'auto': true});
      setState(() {
        _espera = (j['espera'] as num?)?.toInt() ?? 60;
        _validu = (j['validu'] as num?)?.toInt() ?? 180;
      });
      if (!mounted) return;
      j['email_falha'] == true
          ? hatuduMensajem(context, (j['mensajem'] as String?) ?? t('kodigu_husu_admin'), erro: true)
          : hatuduMensajem(context, t(auto ? 'kodigu_hotu_foun' : 'kodigu_haruka_ona'));
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      _hein = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(t('haree_email')), actions: const [TrokaLianButaun()]),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Icon(Icons.mark_email_read, size: 72, color: Kor.navyTeks),
          const SizedBox(height: 12),
          Text(t('kodigu_haruka_ba'), textAlign: TextAlign.center, style: const TextStyle(fontSize: 15)),
          Text(widget.email, textAlign: TextAlign.center, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
          const SizedBox(height: 6),
          Text('${t('kodigu_validu_ba')} ${minutuSegundu(_validu)}',
              textAlign: TextAlign.center, style: TextStyle(color: Kor.teksMamar)),
          const SizedBox(height: 10),
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: Kor.dk(const Color(0xFFFFF3CD), const Color(0xFF3A2E10)), borderRadius: BorderRadius.circular(10)),
            child: Row(children: [
              Icon(Icons.warning_amber_rounded, color: Kor.dk(const Color(0xFF856404), const Color(0xFFFDE68A))),
              const SizedBox(width: 8),
              Expanded(
                  child: Text(t('kodigu_haree_spam'),
                      style: TextStyle(color: Kor.dk(const Color(0xFF856404), const Color(0xFFFDE68A)), fontSize: 13))),
            ]),
          ),
          const SizedBox(height: 22),
          TextField(
            controller: _kodigu,
            keyboardType: TextInputType.number,
            maxLength: 6,
            textAlign: TextAlign.center,
            autofocus: true,
            autofillHints: const [AutofillHints.oneTimeCode],
            style: const TextStyle(fontSize: 30, letterSpacing: 12, fontWeight: FontWeight.w800),
            decoration: InputDecoration(labelText: t('lbl_kodigu'), hintText: '000000', counterText: ''),
            onChanged: (v) {
              if (v.length == 6) _konfirma();
            },
          ),
          Text(t('kodigu_kopia_auto'), textAlign: TextAlign.center, style: TextStyle(color: Kor.teksMamar, fontSize: 12.5)),
          const SizedBox(height: 6),
          OutlinedButton.icon(
            onPressed: _hein ? null : () => _kolaAuto(butaun: true),
            icon: const Icon(Icons.content_paste),
            label: Text(t('kola_kodigu')),
          ),
          const SizedBox(height: 20),
          ElevatedButton(
            onPressed: _hein ? null : _konfirma,
            child: _hein ? const CircularProgressIndicator(color: Colors.white) : Text(t('konfirma')),
          ),
          const SizedBox(height: 12),
          TextButton(
            onPressed: _espera > 0 ? null : _harukaFali,
            child: Text(_espera > 0 ? '${t('haruka_fali_iha')} ${minutuSegundu(_espera)}' : t('haruka_fali')),
          ),
          TextButton(onPressed: () => Navigator.pop(context), child: Text(t('troka_email'))),
        ]),
      ),
    );
  }
}
