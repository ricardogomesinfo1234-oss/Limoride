import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';
import 'widgets.dart';

/// Komentáriu / keixa (kliente no driver, hanesan pájina Komentáriu web): haruka komentáriu kona-ba aplikasaun,
/// problema ho driver / kliente (hili viajen), sujestaun; haree resposta Admin. API: komentariu/
class KomentariuEkran extends StatefulWidget {
  const KomentariuEkran({super.key});

  @override
  State<KomentariuEkran> createState() => _KomentariuEkranState();
}

class _KomentariuEkranState extends State<KomentariuEkran> {
  Map<String, dynamic>? _dadus;
  final _teks = TextEditingController();
  String _tipu = 'aplikasaun';
  int? _pedidu;
  String? _foto;
  bool _haruka = false;

  @override
  void initState() {
    super.initState();
    _karrega();
  }

  @override
  void dispose() {
    _teks.dispose();
    super.dispose();
  }

  Future<void> _karrega() async {
    try {
      final j = await Api.i.get('komentariu/');
      if (mounted) setState(() => _dadus = j);
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    }
  }

  Future<void> _hiliFoto() async {
    final foto = await ImagePicker().pickImage(source: ImageSource.gallery, maxWidth: 1600, imageQuality: 80);
    if (foto != null && mounted) setState(() => _foto = foto.path);
  }

  Future<void> _harukaKomentariu() async {
    final teks = _teks.text.trim();
    if (teks.isEmpty) {
      hatuduMensajem(context, t('komentariu_erro_mamuk'), erro: true);
      return;
    }
    setState(() => _haruka = true);
    try {
      final kampu = <String, String>{
        'tipu': _tipu,
        'mensajem': teks,
        if (_tipu == 'viajen' && _pedidu != null) 'pedidu': '$_pedidu',
      };
      final j = _foto == null
          ? await Api.i.post('komentariu/', kampu)
          : await Api.i.postArkivu('komentariu/', kampu, 'foto', _foto!);
      if (!mounted) return;
      setState(() {
        _dadus = j;
        _teks.clear();
        _foto = null;
        _pedidu = null;
        _tipu = 'aplikasaun';
      });
      hatuduMensajem(context, j['mensajem'] ?? t('komentariu_haruka_ok'));
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _haruka = false);
    }
  }

  void _kansela() {
    FocusScope.of(context).unfocus();
    setState(() {
      _teks.clear();
      _foto = null;
      _pedidu = null;
      _tipu = 'aplikasaun';
    });
  }

  static Color _korStatus(String status) => switch (status) {
        'foun' => Kor.mean,
        'prosesu' => const Color(0xFFCA8A04),
        _ => Kor.matak,
      };

  @override
  Widget build(BuildContext context) {
    final d = _dadus;
    return Scaffold(
      appBar: AppBar(title: Text(t('menu_komentariu'))),
      body: d == null
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _karrega,
              child: ListView(
                padding: EdgeInsets.fromLTRB(12, 12, 12, 16 + MediaQuery.of(context).padding.bottom),
                children: [
                  Text(t('komentariu_esplika'), style: TextStyle(color: Kor.teksMamar, fontSize: 13)),
                  const SizedBox(height: 10),
                  _formulariu(d),
                  _titulu(Icons.history, t('komentariu_hau_lista')),
                  if ((d['lista'] as List).isEmpty)
                    Padding(
                      padding: const EdgeInsets.all(16),
                      child: Text(t('komentariu_mamuk'), textAlign: TextAlign.center, style: TextStyle(color: Kor.teksMamar)),
                    )
                  else
                    for (final k in (d['lista'] as List)) _kartaun((k as Map).cast()),
                ],
              ),
            ),
    );
  }

  Widget _formulariu(Map<String, dynamic> d) {
    final pedidu = (d['pedidu'] as List).cast<Map>();
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          DropdownButtonFormField<String>(
            key: ValueKey('tipu-$_tipu'),       // Kansela: fila ba 'aplikasaun'
            initialValue: _tipu,
            decoration: InputDecoration(labelText: t('lbl_komentariu_tipu'), border: const OutlineInputBorder()),
            items: [
              for (final x in (d['tipu'] as List).cast<Map>())
                DropdownMenuItem(value: '${x['id']}', child: Text('${x['naran']}')),
            ],
            onChanged: (v) => setState(() {
              _tipu = v ?? 'aplikasaun';
              if (_tipu != 'viajen') _pedidu = null;
            }),
          ),
          // Viajen (opsionál): mosu de'it ba 'Problema ho driver' (kliente)
          if (_tipu == 'viajen' && pedidu.isNotEmpty) ...[
            const SizedBox(height: 10),
            DropdownButtonFormField<int?>(
              key: ValueKey('pedidu-$_pedidu'),
              initialValue: _pedidu,
              isExpanded: true,
              decoration: InputDecoration(
                labelText: t('lbl_komentariu_pedidu'),
                helperText: t('komentariu_pedidu_esplika'),
                helperMaxLines: 2,
                border: const OutlineInputBorder(),
              ),
              items: [
                const DropdownMenuItem<int?>(value: null, child: Text('---')),
                for (final p in pedidu)
                  DropdownMenuItem<int?>(
                      value: (p['id'] as num).toInt(), child: Text('${p['teks']}', overflow: TextOverflow.ellipsis)),
              ],
              onChanged: (v) => setState(() => _pedidu = v),
            ),
          ],
          const SizedBox(height: 10),
          TextField(
            controller: _teks,
            minLines: 3,
            maxLines: 6,
            maxLength: 2000,
            decoration: InputDecoration(labelText: t('lbl_komentariu_mensajem'), border: const OutlineInputBorder()),
          ),
          Row(children: [
            OutlinedButton.icon(
              onPressed: _haruka ? null : _hiliFoto,
              icon: const Icon(Icons.photo),
              label: Text(t('komentariu_foto_hili')),
            ),
            if (_foto != null) ...[
              const SizedBox(width: 8),
              const Icon(Icons.check_circle, color: Kor.matak),
              IconButton(icon: const Icon(Icons.close), onPressed: () => setState(() => _foto = null)),
            ],
          ]),
          const SizedBox(height: 10),
          // Butaun Kansela (hamoos formulariu) no Haruka
          Row(children: [
            Expanded(
              child: OutlinedButton.icon(
                onPressed: _haruka ? null : _kansela,
                icon: const Icon(Icons.close),
                label: Text(t('komentariu_kansela')),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: FilledButton.icon(
                onPressed: _haruka ? null : _harukaKomentariu,
                icon: _haruka
                    ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.send),
                label: Text(t('komentariu_haruka')),
              ),
            ),
          ]),
        ]),
      ),
    );
  }

  Widget _titulu(IconData ikon, String teks) => Padding(
        padding: const EdgeInsets.fromLTRB(4, 18, 4, 8),
        child: Row(children: [
          Icon(ikon, size: 20, color: Kor.navyTeks),
          const SizedBox(width: 6),
          Text(teks, style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15.5, color: Kor.navyTeks)),
        ]),
      );

  Widget _badge(String teks, Color kor) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
        decoration: BoxDecoration(color: kor.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(10)),
        child: Text(teks, style: TextStyle(color: kor, fontSize: 12, fontWeight: FontWeight.w700)),
      );

  /// Komentáriu ida: tipu, viajen, mensajem, foto, status no resposta Admin
  Widget _kartaun(Map<String, dynamic> k) {
    final resposta = '${k['resposta'] ?? ''}';
    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      child: Padding(
        padding: const EdgeInsets.all(10),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(
              child: Text(
                '${k['tipu_teks']}${k['pedidu'] == null ? '' : ' · #${k['pedidu']}'}',
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
            ),
            _badge('${k['status_teks']}', _korStatus('${k['status']}')),
          ]),
          Text('${k['data']}'.replaceFirst('T', ' ').substring(0, 16),
              style: TextStyle(color: Kor.teksKinur, fontSize: 12)),
          const SizedBox(height: 6),
          Text('${k['mensajem']}'),
          if ('${k['foto']}'.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(8),
                child: Image.network('${k['foto']}',
                    height: 110,
                    fit: BoxFit.cover,
                    headers: Api.i.headers,
                    errorBuilder: (_, __, ___) => Icon(Icons.broken_image, color: Kor.teksKinur)),
              ),
            ),
          if (resposta.isNotEmpty)
            Container(
              width: double.infinity,
              margin: const EdgeInsets.only(top: 8),
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(color: Kor.dk(const Color(0xFFEEF6FF), const Color(0xFF17243D)), borderRadius: BorderRadius.circular(8)),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Row(children: [
                  Icon(Icons.reply, size: 16, color: Kor.navyTeks),
                  const SizedBox(width: 4),
                  Text(t('komentariu_resposta_admin'),
                      style: TextStyle(fontWeight: FontWeight.w700, color: Kor.navyTeks, fontSize: 12.5)),
                ]),
                const SizedBox(height: 2),
                Text(resposta),
              ]),
            ),
        ]),
      ),
    );
  }
}
