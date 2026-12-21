import 'dart:io';

import 'package:flutter/material.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';

/// Avizu update: aplikasaun loke (ka fila husi background) -> husu server iha versaun foun ka lae
/// (Admin: menu "Update Aplikasaun"). Obrigatoriu = la bele taka avizu molok update.
class VerifikaUpdate with WidgetsBindingObserver {
  VerifikaUpdate._(this._nav, this._app);
  static VerifikaUpdate? _i;

  final GlobalKey<NavigatorState> _nav;
  final String _app; // 'kliente' / 'driver'
  bool _loke = false; // avizu loke hela
  DateTime _ikus = DateTime.fromMillisecondsSinceEpoch(0);

  static void hahu(GlobalKey<NavigatorState> nav, String app) {
    if (_i != null) return;
    final v = _i = VerifikaUpdate._(nav, app);
    WidgetsBinding.instance.addObserver(v);
    WidgetsBinding.instance.addPostFrameCallback((_) => v.koko());
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && DateTime.now().difference(_ikus).inMinutes >= 30) koko();
  }

  Future<void> koko() async {
    if (_loke || Platform.isIOS) return; // iOS: App Store mak update
    _ikus = DateTime.now();
    try {
      final info = await PackageInfo.fromPlatform();
      final j = await Api.i.get('aplikasaun/', query: {'app': _app, 'versaun': info.version});
      final context = _nav.currentContext;
      if (j['foun'] != true || _loke || context == null || !context.mounted) return;
      _loke = true;
      try {
        await showDialog<void>(
          context: context,
          barrierDismissible: false,
          builder: (_) => UpdateDialog(dadus: j, versaunAgora: info.version),
        );
      } finally {
        _loke = false;
      }
    } catch (_) {} // la iha internet: koko fali bainhira loke tuir mai
  }
}

class UpdateDialog extends StatelessWidget {
  final Map<String, dynamic> dadus;
  final String versaunAgora;
  const UpdateDialog({super.key, required this.dadus, required this.versaunAgora});

  @override
  Widget build(BuildContext context) {
    final tenke = dadus['obrigatoriu'] == true;
    final mensajem = '${dadus['mensajem'] ?? ''}';
    return PopScope(
      canPop: !tenke,
      child: AlertDialog(
        icon: const Icon(Icons.system_update, size: 44, color: Kor.navy),
        title: Text(t('apl_update_titulu', 'Versaun foun iha ona')),
        content: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('$versaunAgora  →  ${dadus['versaun']}', style: const TextStyle(fontWeight: FontWeight.w800)),
          if (mensajem.isNotEmpty) Padding(padding: const EdgeInsets.only(top: 8), child: Text(mensajem)),
          if (tenke)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(t('apl_tenke', 'Tenke update molok uza aplikasaun.'), style: const TextStyle(color: Kor.mean)),
            ),
        ]),
        actions: [
          if (!tenke) TextButton(onPressed: () => Navigator.pop(context), child: Text(t('apl_depois', 'Depois'))),
          FilledButton.icon(
            onPressed: () async {
              await launchUrl(Uri.parse('${dadus['link']}'), mode: LaunchMode.externalApplication);
              if (!tenke && context.mounted) Navigator.pop(context);
            },
            icon: const Icon(Icons.download),
            label: Text(t('apl_update_agora', 'Update agora')),
          ),
        ],
      ),
    );
  }
}
