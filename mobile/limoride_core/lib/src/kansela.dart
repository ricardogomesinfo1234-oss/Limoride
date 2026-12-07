import 'package:flutter/material.dart';

import 'api.dart';
import 'konfig.dart';
import 'widgets.dart';

/// Hili razaun kansela (lista husi server tuir kliente / driver) no kansela pedidu. True = kansela ona.
Future<bool> kanselaPedidu(BuildContext context, int pediduId) async {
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
      builder: (ctx, setS) => Padding(
        padding: EdgeInsets.fromLTRB(18, 18, 18, MediaQuery.of(ctx).viewInsets.bottom + 18),
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const Text('Kansela pedidu', style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          const Text('Hili razaun:', style: TextStyle(color: Colors.black54)),
          ...razaun.map((r) => RadioListTile<String>(
                value: r['xave'] as String,
                groupValue: hili,
                dense: true,
                contentPadding: EdgeInsets.zero,
                title: Text(r['teks'] as String),
                onChanged: (v) => setS(() => hili = v),
              )),
          TextField(
            controller: deskrisaun,
            maxLength: 200,
            decoration: const InputDecoration(hintText: 'Deskrisaun (opsional)'),
          ),
          const SizedBox(height: 6),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: Kor.mean),
            onPressed: hili == null ? null : () => Navigator.pop(ctx, true),
            child: const Text('Kansela pedidu'),
          ),
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Fila')),
        ]),
      ),
    ),
  );
  if (ok != true || hili == null) return false;
  try {
    await Api.i.post('pedidu/$pediduId/kansela/', {'razaun': hili, 'deskrisaun': deskrisaun.text.trim()});
    if (context.mounted) hatuduMensajem(context, 'Pedidu kansela ona.');
    return true;
  } catch (e) {
    if (context.mounted) hatuduMensajem(context, e, erro: true);
    return false;
  }
}
