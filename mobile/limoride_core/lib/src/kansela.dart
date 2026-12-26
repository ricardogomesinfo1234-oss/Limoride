import 'package:flutter/material.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';
import 'widgets.dart';

/// Hili razaun kansela (lista husi server tuir kliente / driver) no kansela pedidu (hanesan formuláriu
/// kansela web). multa > 0: avizu multa (kansela depois driver simu). True = kansela ona.
Future<bool> kanselaPedidu(BuildContext context, int pediduId, {String titulu = '', double multa = 0}) async {
  List<Map<String, dynamic>> razaun;
  try {
    razaun = ((await Api.i.get('razaun-kansela/'))['razaun'] as List).map((r) => (r as Map).cast<String, dynamic>()).toList();
  } catch (e) {
    if (context.mounted) hatuduMensajem(context, e, erro: true);
    return false;
  }
  if (!context.mounted) return false;
  String? hili;
  final deskrisaun = TextEditingController();
  final ok = await showModalBottomSheet<bool>(
    context: context,
    isScrollControlled: true,
    shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, setS) => SafeArea(
        child: Padding(
          padding: EdgeInsets.fromLTRB(18, 18, 18, MediaQuery.of(ctx).viewInsets.bottom + 18),
          child: SingleChildScrollView(
            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Text(titulu.isEmpty ? t('kansela') : titulu, style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w800)),
              if (multa > 0)
                Container(
                  margin: const EdgeInsets.only(top: 8),
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(color: Kor.dk(const Color(0xFFFFF3CD), const Color(0xFF3A2E10)), borderRadius: BorderRadius.circular(8)),
                  child: Text('${t('multa_kansela_avizu')} ${folin(multa)}'),
                ),
              const SizedBox(height: 6),
              Text(t('kansela_hili_razaun'), style: TextStyle(color: Kor.teksMamar)),
              ...razaun.map((r) => ListTile(
                    dense: true,
                    contentPadding: EdgeInsets.zero,
                    leading: Icon(hili == r['xave'] ? Icons.radio_button_checked : Icons.radio_button_off,
                        color: hili == r['xave'] ? Kor.mean : Kor.teksKinur),
                    title: Text(r['teks'] as String),
                    onTap: () => setS(() => hili = r['xave'] as String),
                  )),
              TextField(
                controller: deskrisaun,
                maxLength: 200,
                decoration: InputDecoration(hintText: t('kansela_deskrisaun_hint')),
              ),
              const SizedBox(height: 6),
              ElevatedButton(
                style: ElevatedButton.styleFrom(backgroundColor: Kor.mean),
                onPressed: hili == null ? null : () => Navigator.pop(ctx, true),
                child: Text(titulu.isEmpty ? t('kansela') : titulu),
              ),
              TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t('fila'))),
            ]),
          ),
        ),
      ),
    ),
  );
  if (ok != true || hili == null) return false;
  try {
    await Api.i.post('pedidu/$pediduId/kansela/', {'razaun': hili, 'deskrisaun': deskrisaun.text.trim()});
    if (context.mounted) hatuduMensajem(context, t('kansela_ok'));
    return true;
  } catch (e) {
    if (context.mounted) hatuduMensajem(context, e, erro: true);
    return false;
  }
}
