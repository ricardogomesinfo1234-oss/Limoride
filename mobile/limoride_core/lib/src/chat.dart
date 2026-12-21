import 'dart:async';
import 'dart:io';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';
import 'package:path_provider/path_provider.dart';
import 'package:record/record.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';
import 'modelu.dart';
import 'nada.dart';
import 'widgets.dart';

const _audioMaksSegundu = 60;

/// Chat kliente <-> driver ba pedidu ida (hanesan web): teks, foto (kamera / galeria), voz, mensajem lalais.
/// Mensajem foun mosu kada segundu 3; ✓✓ = parte seluk lee ona.
class ChatEkran extends StatefulWidget {
  final int pediduId;
  final String titulu;
  final List<String> lalais; // xave disionáriu (lalais_driver_* / lalais_kliente_*) ka testu
  const ChatEkran({super.key, required this.pediduId, required this.titulu, this.lalais = const []});

  /// Pedidu ne'ebé nia chat loke hela agora (avizu mensajem foun la mosu ba chat ne'e)
  static int? lokeHela;

  @override
  State<ChatEkran> createState() => _ChatEkranState();
}

class _ChatEkranState extends State<ChatEkran> {
  final _mensajem = <Mensajem>[];
  final _teks = TextEditingController();
  final _scroll = ScrollController();
  Timer? _timer;
  bool _beleHaruka = true, _haruka = false, _dahuluk = true;
  int _leeToO = 0;
  // Voz
  final _gravador = AudioRecorder();
  bool _grava = false;
  int _gravaSegundu = 0;
  Timer? _gravaTimer;
  String? _gravaDalan;
  final _toka = AudioPlayer();
  int? _tokaId;

  @override
  void initState() {
    super.initState();
    ChatEkran.lokeHela = widget.pediduId;
    _karrega();
    _timer = Timer.periodic(Konfig.polling, (_) => _karrega());
    _toka.onPlayerComplete.listen((_) {
      if (mounted) setState(() => _tokaId = null);
    });
  }

  @override
  void dispose() {
    if (ChatEkran.lokeHela == widget.pediduId) ChatEkran.lokeHela = null;
    _timer?.cancel();
    _gravaTimer?.cancel();
    _gravador.dispose();
    _toka.dispose();
    _teks.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _karrega() async {
    try {
      final depois = _mensajem.isEmpty ? 0 : _mensajem.last.id;
      final j = await Api.i.get('pedidu/${widget.pediduId}/chat/', query: {'depois': '$depois'});
      final foun = (j['mensajem'] as List).map((m) => Mensajem.fromJson((m as Map).cast())).toList();
      if (!mounted) return;
      final husiSeluk = foun.where((m) => !m.ita).isNotEmpty;
      final hamoos = ((j['hamoos'] as List?) ?? const []).toSet(), subar = ((j['subar'] as List?) ?? const []).toSet();
      setState(() {
        _mensajem.addAll(foun.where((m) => !_mensajem.any((x) => x.id == m.id)));
        // Hamoos: ba hotu = "mensajem hamoos ona"; ba ha'u de'it = lakon husi lista
        _mensajem.removeWhere((m) => subar.contains(m.id));
        for (var i = 0; i < _mensajem.length; i++) {
          if (!_mensajem[i].hamoos && hamoos.contains(_mensajem[i].id)) _mensajem[i] = Mensajem.hamoosOna(_mensajem[i]);
        }
        _beleHaruka = j['bele_haruka'] == true;
        _leeToO = (j['lee_to_o'] as num?)?.toInt() ?? 0;
      });
      if (husiSeluk && !_dahuluk) Nada.tokaDalaIda('chat');
      _dahuluk = false;
      if (foun.isNotEmpty) _baOkos();
    } catch (_) {}
  }

  void _baOkos() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.animateTo(_scroll.position.maxScrollExtent,
            duration: const Duration(milliseconds: 250), curve: Curves.easeOut);
      }
    });
  }

  Future<void> _haruka_(Future<Map<String, dynamic>> Function() pedidu) async {
    setState(() => _haruka = true);
    try {
      final j = await pedidu();
      setState(() => _mensajem.add(Mensajem.fromJson(j)));
      _baOkos();
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _haruka = false);
    }
  }

  Future<void> _harukaTeks([String? teks]) async {
    final tx = (teks ?? _teks.text).trim();
    if (tx.isEmpty || _haruka) return;
    await _haruka_(() => Api.i.post('pedidu/${widget.pediduId}/chat/', {'tipu': 'teks', 'teks': tx}));
    if (teks == null) _teks.clear();
  }

  Future<void> _harukaFoto(ImageSource fonte) async {
    final foto = await ImagePicker().pickImage(source: fonte, maxWidth: 1600, imageQuality: 80);
    if (foto == null) return;
    await _haruka_(() => Api.i.postArkivu('pedidu/${widget.pediduId}/chat/', {'tipu': 'foto'}, 'arkivu', foto.path));
  }

  // ---------- Hamoos mensajem: ba ha'u de'it / ba hotu ----------

  Future<void> _hamoos(Mensajem m) async {
    // Ba hotu: mensajem rasik de'it, bainhira pedidu sei la'o
    final beleHotu = m.ita && !m.hamoos && _beleHaruka;
    final modu = await showModalBottomSheet<String>(
      context: context,
      builder: (ctx) => SafeArea(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
            child: Text(t('chat_hamoos', 'Hamoos mensajem'),
                style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
          ),
          if (beleHotu)
            ListTile(
              leading: const Icon(Icons.delete_forever, color: Kor.mean),
              title: Text(t('chat_hamoos_hotu', 'Hamoos ba hotu')),
              onTap: () => Navigator.pop(ctx, 'hotu'),
            ),
          ListTile(
            leading: const Icon(Icons.delete_outline, color: Kor.mean),
            title: Text(t('chat_hamoos_hau', "Hamoos ba ha'u de'it")),
            onTap: () => Navigator.pop(ctx, 'hau'),
          ),
          ListTile(
            leading: const Icon(Icons.close),
            title: Text(t('fila')),
            onTap: () => Navigator.pop(ctx),
          ),
        ]),
      ),
    );
    if (modu == null) return;
    try {
      await Api.i.post('chat/mensajem/${m.id}/hamoos/', {'modu': modu});
      if (_tokaId == m.id) await _toka.stop();
      if (!mounted) return;
      setState(() {
        final i = _mensajem.indexWhere((x) => x.id == m.id);
        if (i < 0) return;
        if (modu == 'hau') {
          _mensajem.removeAt(i);
        } else {
          _mensajem[i] = Mensajem.hamoosOna(m);
        }
      });
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    }
  }

  // ---------- Voz (grava max 1:00, hanesan web) ----------

  Future<void> _hahuGrava() async {
    if (!await _gravador.hasPermission()) {
      if (mounted) hatuduMensajem(context, t('chat_mik_erro'), erro: true);
      return;
    }
    final dir = await getTemporaryDirectory();
    _gravaDalan = '${dir.path}/voz_${DateTime.now().millisecondsSinceEpoch}.m4a';
    await _gravador.start(
      const RecordConfig(encoder: AudioEncoder.aacLc, bitRate: 64000, sampleRate: 22050, numChannels: 1),
      path: _gravaDalan!,
    );
    setState(() {
      _grava = true;
      _gravaSegundu = 0;
    });
    _gravaTimer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!mounted) return;
      setState(() => _gravaSegundu++);
      if (_gravaSegundu >= _audioMaksSegundu) _remataGrava(haruka: true);
    });
  }

  Future<void> _remataGrava({required bool haruka}) async {
    _gravaTimer?.cancel();
    final dalan = await _gravador.stop();
    final duru = _gravaSegundu < 1 ? 1 : _gravaSegundu;
    setState(() => _grava = false);
    if (!haruka || dalan == null) return;
    await _haruka_(() => Api.i.postArkivu(
          'pedidu/${widget.pediduId}/chat/', {'tipu': 'audio', 'duru': '$duru'}, 'arkivu', dalan));
  }

  Future<void> _tokaVoz(Mensajem m) async {
    if (_tokaId == m.id) {
      await _toka.stop();
      setState(() => _tokaId = null);
      return;
    }
    try {
      // Voz privadu: download ho token, depois toka husi file temporáriu
      final r = await http.get(Uri.parse(m.arkivu), headers: Api.i.headers);
      final dir = await getTemporaryDirectory();
      final f = File('${dir.path}/chat_${m.id}.m4a');
      await f.writeAsBytes(r.bodyBytes);
      await _toka.stop();
      await _toka.play(DeviceFileSource(f.path));
      setState(() => _tokaId = m.id);
    } catch (_) {
      if (mounted) hatuduMensajem(context, t('chat_erro_audio'), erro: true);
    }
  }

  Widget _gelembung(Mensajem m) {
    final ita = m.ita;
    final korTeks = ita ? Colors.white : Colors.black87;
    Widget isi;
    if (m.hamoos) {
      isi = Row(mainAxisSize: MainAxisSize.min, children: [
        Icon(Icons.block, size: 16, color: ita ? Colors.white70 : Colors.black45),
        const SizedBox(width: 6),
        Flexible(
          child: Text(t('chat_hamoos_ona', 'Mensajem hamoos ona'),
              style: TextStyle(color: ita ? Colors.white70 : Colors.black45, fontStyle: FontStyle.italic)),
        ),
      ]);
    } else if (m.tipu == 'foto' && m.arkivu.isNotEmpty) {
      isi = GestureDetector(
        onTap: () => showDialog(
          context: context,
          builder: (_) => Dialog(child: InteractiveViewer(child: Image.network(m.arkivu, headers: Api.i.headers))),
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(10),
          child: Image.network(m.arkivu, headers: Api.i.headers, width: 200, fit: BoxFit.cover,
              errorBuilder: (_, __, ___) => Text('📷 ${t('chat_foto')}', style: TextStyle(color: korTeks))),
        ),
      );
    } else if (m.tipu == 'audio') {
      isi = InkWell(
        onTap: m.arkivu.isEmpty ? null : () => _tokaVoz(m),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Icon(_tokaId == m.id ? Icons.stop_circle : Icons.play_circle_fill, color: korTeks, size: 34),
          const SizedBox(width: 6),
          Icon(Icons.graphic_eq, color: korTeks),
          const SizedBox(width: 6),
          Text(minutuSegundu(m.duru ?? 0), style: TextStyle(color: korTeks, fontWeight: FontWeight.w600)),
        ]),
      );
    } else {
      isi = Text(m.teks, style: TextStyle(color: korTeks, fontSize: 15));
    }
    return Align(
      alignment: ita ? Alignment.centerRight : Alignment.centerLeft,
      child: GestureDetector(
        onLongPress: () => _hamoos(m), // kaer (tahan) mensajem ka klik ikon lixu = hamoos
        child: Container(
        margin: const EdgeInsets.symmetric(vertical: 3, horizontal: 10),
        padding: const EdgeInsets.fromLTRB(12, 8, 12, 6),
        constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.75),
        decoration: BoxDecoration(
          color: ita ? Kor.navy : Colors.white,
          borderRadius: BorderRadius.only(
            topLeft: const Radius.circular(16),
            topRight: const Radius.circular(16),
            bottomLeft: Radius.circular(ita ? 16 : 4),
            bottomRight: Radius.circular(ita ? 4 : 16),
          ),
          boxShadow: const [BoxShadow(color: Colors.black12, blurRadius: 2)],
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.end, mainAxisSize: MainAxisSize.min, children: [
          isi,
          const SizedBox(height: 3),
          Row(mainAxisSize: MainAxisSize.min, children: [
            Text(m.ora, style: TextStyle(fontSize: 10.5, color: ita ? Colors.white70 : Colors.black45)),
            if (ita && !m.hamoos) ...[
              const SizedBox(width: 4),
              Icon(m.id <= _leeToO ? Icons.done_all : Icons.done,
                  size: 14, color: m.id <= _leeToO ? Kor.laranjaKlaru : Colors.white70),
            ],
            InkWell(
              onTap: () => _hamoos(m),
              child: Padding(
                padding: const EdgeInsets.fromLTRB(10, 4, 2, 4),
                child: Icon(Icons.delete_outline,
                    size: 18, color: ita ? Colors.white70 : Colors.black45, semanticLabel: t('chat_hamoos', 'Hamoos mensajem')),
              ),
            ),
          ]),
        ]),
        ),
      ),
    );
  }

  Widget _barGrava() => Container(
        color: const Color(0xFFFFF1F2),
        padding: const EdgeInsets.fromLTRB(14, 10, 10, 10),
        child: Row(children: [
          const Icon(Icons.fiber_manual_record, color: Kor.mean),
          const SizedBox(width: 6),
          Expanded(
            child: Text('${t('chat_grava')} ${minutuSegundu(_gravaSegundu)} / 1:00',
                style: const TextStyle(fontWeight: FontWeight.w600)),
          ),
          FilledButton.icon(
            onPressed: () => _remataGrava(haruka: true),
            icon: const Icon(Icons.send, size: 18),
            label: Text(t('chat_haruka')),
          ),
          IconButton(onPressed: () => _remataGrava(haruka: false), icon: const Icon(Icons.close)),
        ]),
      );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Row(children: [
        const Icon(Icons.forum),
        const SizedBox(width: 8),
        Expanded(child: Text(widget.titulu, overflow: TextOverflow.ellipsis)),
      ])),
      body: Column(children: [
        Expanded(
          child: _mensajem.isEmpty
              ? Center(child: Text(t('chat_mamuk'), style: const TextStyle(color: Colors.black45)))
              : ListView.builder(
                  controller: _scroll,
                  padding: const EdgeInsets.symmetric(vertical: 10),
                  itemCount: _mensajem.length,
                  itemBuilder: (_, i) => _gelembung(_mensajem[i]),
                ),
        ),
        if (_beleHaruka && widget.lalais.isNotEmpty && !_grava)
          SizedBox(
            height: 44,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 8),
              children: widget.lalais.map((xave) {
                final teks = t(xave);
                return Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 4),
                  child: ActionChip(label: Text(teks), onPressed: () => _harukaTeks(teks)),
                );
              }).toList(),
            ),
          ),
        SafeArea(
          top: false,
          child: !_beleHaruka
              ? Padding(
                  padding: const EdgeInsets.all(14),
                  child: Text(t('chat_taka'), style: const TextStyle(color: Colors.black45)),
                )
              : _grava
                  ? _barGrava()
                  : Padding(
                      padding: const EdgeInsets.fromLTRB(4, 4, 6, 6),
                      child: Row(children: [
                        IconButton(
                            tooltip: t('chat_foto'),
                            icon: const Icon(Icons.photo_camera, color: Kor.navy),
                            onPressed: _haruka ? null : () => _harukaFoto(ImageSource.camera)),
                        IconButton(
                            tooltip: t('chat_galeria'),
                            icon: const Icon(Icons.photo, color: Kor.navy),
                            onPressed: _haruka ? null : () => _harukaFoto(ImageSource.gallery)),
                        Expanded(
                          child: TextField(
                            controller: _teks,
                            minLines: 1,
                            maxLines: 4,
                            maxLength: 500,
                            textCapitalization: TextCapitalization.sentences,
                            decoration: InputDecoration(hintText: t('chat_hakerek'), counterText: ''),
                            onSubmitted: (_) => _harukaTeks(),
                          ),
                        ),
                        IconButton(
                            tooltip: t('chat_voz'),
                            icon: const Icon(Icons.mic, color: Kor.navy),
                            onPressed: _haruka ? null : _hahuGrava),
                        CircleAvatar(
                          backgroundColor: Kor.navy,
                          child: IconButton(
                            tooltip: t('chat_haruka'),
                            icon: _haruka
                                ? const SizedBox(
                                    width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                                : const Icon(Icons.send, color: Colors.white, size: 20),
                            onPressed: _haruka ? null : _harukaTeks,
                          ),
                        ),
                      ]),
                    ),
        ),
      ]),
    );
  }
}
