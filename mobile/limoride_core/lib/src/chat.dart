import 'dart:async';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import 'api.dart';
import 'konfig.dart';
import 'modelu.dart';
import 'widgets.dart';

/// Chat kliente <-> driver ba pedidu ida (teks no foto). Mensajem foun mosu kada segundu 3.
class ChatEkran extends StatefulWidget {
  final int pediduId;
  final String titulu;
  final List<String> lalais; // mensajem lalais (driver bele haruka la hakerek)
  const ChatEkran({super.key, required this.pediduId, required this.titulu, this.lalais = const []});

  @override
  State<ChatEkran> createState() => _ChatEkranState();
}

class _ChatEkranState extends State<ChatEkran> {
  final _mensajem = <Mensajem>[];
  final _teks = TextEditingController();
  final _scroll = ScrollController();
  Timer? _timer;
  bool _beleHaruka = true, _haruka = false;
  int _leeToO = 0;

  @override
  void initState() {
    super.initState();
    _karrega();
    _timer = Timer.periodic(Konfig.polling, (_) => _karrega());
  }

  @override
  void dispose() {
    _timer?.cancel();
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
      setState(() {
        _mensajem.addAll(foun.where((m) => !_mensajem.any((x) => x.id == m.id)));
        _beleHaruka = j['bele_haruka'] == true;
        _leeToO = (j['lee_to_o'] as num?)?.toInt() ?? 0;
      });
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

  Future<void> _harukaTeks([String? teks]) async {
    final t = (teks ?? _teks.text).trim();
    if (t.isEmpty || _haruka) return;
    setState(() => _haruka = true);
    try {
      final j = await Api.i.post('pedidu/${widget.pediduId}/chat/', {'tipu': 'teks', 'teks': t});
      _teks.clear();
      setState(() => _mensajem.add(Mensajem.fromJson(j)));
      _baOkos();
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _haruka = false);
    }
  }

  Future<void> _harukaFoto(ImageSource fonte) async {
    final foto = await ImagePicker().pickImage(source: fonte, maxWidth: 1600, imageQuality: 80);
    if (foto == null) return;
    setState(() => _haruka = true);
    try {
      final j = await Api.i.postArkivu('pedidu/${widget.pediduId}/chat/', {'tipu': 'foto'}, 'arkivu', foto.path);
      setState(() => _mensajem.add(Mensajem.fromJson(j)));
      _baOkos();
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _haruka = false);
    }
  }

  Widget _gelembung(Mensajem m) {
    final ita = m.ita;
    Widget isi;
    if (m.tipu == 'foto' && m.arkivu.isNotEmpty) {
      isi = GestureDetector(
        onTap: () => showDialog(
          context: context,
          builder: (_) => Dialog(
            child: InteractiveViewer(child: Image.network(m.arkivu, headers: Api.i.headers)),
          ),
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(10),
          child: Image.network(m.arkivu, headers: Api.i.headers, width: 200, fit: BoxFit.cover,
              errorBuilder: (_, __, ___) => const Text('📷 Foto')),
        ),
      );
    } else if (m.tipu == 'audio') {
      isi = Text('🎤 Mensajem voz (${m.duru ?? 0}s)',
          style: TextStyle(color: ita ? Colors.white : Colors.black87, fontStyle: FontStyle.italic));
    } else {
      isi = Text(m.teks, style: TextStyle(color: ita ? Colors.white : Colors.black87, fontSize: 15));
    }
    return Align(
      alignment: ita ? Alignment.centerRight : Alignment.centerLeft,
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
            if (ita) ...[
              const SizedBox(width: 4),
              Icon(m.id <= _leeToO ? Icons.done_all : Icons.done, size: 14,
                  color: m.id <= _leeToO ? Kor.laranjaKlaru : Colors.white70),
            ],
          ]),
        ]),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(widget.titulu)),
      body: Column(children: [
        Expanded(
          child: _mensajem.isEmpty
              ? const Center(child: Text('Seidauk iha mensajem.', style: TextStyle(color: Colors.black45)))
              : ListView.builder(
                  controller: _scroll,
                  padding: const EdgeInsets.symmetric(vertical: 10),
                  itemCount: _mensajem.length,
                  itemBuilder: (_, i) => _gelembung(_mensajem[i]),
                ),
        ),
        if (_beleHaruka && widget.lalais.isNotEmpty)
          SizedBox(
            height: 44,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 8),
              children: widget.lalais
                  .map((t) => Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 4),
                        child: ActionChip(label: Text(t), onPressed: () => _harukaTeks(t)),
                      ))
                  .toList(),
            ),
          ),
        SafeArea(
          top: false,
          child: _beleHaruka
              ? Padding(
                  padding: const EdgeInsets.fromLTRB(6, 4, 6, 6),
                  child: Row(children: [
                    IconButton(
                        icon: const Icon(Icons.photo_camera, color: Kor.navy),
                        onPressed: _haruka ? null : () => _harukaFoto(ImageSource.camera)),
                    IconButton(
                        icon: const Icon(Icons.photo, color: Kor.navy),
                        onPressed: _haruka ? null : () => _harukaFoto(ImageSource.gallery)),
                    Expanded(
                      child: TextField(
                        controller: _teks,
                        minLines: 1,
                        maxLines: 4,
                        textCapitalization: TextCapitalization.sentences,
                        decoration: const InputDecoration(hintText: 'Hakerek mensajem...'),
                        onSubmitted: (_) => _harukaTeks(),
                      ),
                    ),
                    const SizedBox(width: 4),
                    CircleAvatar(
                      backgroundColor: Kor.navy,
                      child: IconButton(
                        icon: _haruka
                            ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                            : const Icon(Icons.send, color: Colors.white, size: 20),
                        onPressed: _haruka ? null : _harukaTeks,
                      ),
                    ),
                  ]),
                )
              : const Padding(
                  padding: EdgeInsets.all(14),
                  child: Text('Chat taka ona (viajen remata).', style: TextStyle(color: Colors.black45)),
                ),
        ),
      ]),
    );
  }
}
