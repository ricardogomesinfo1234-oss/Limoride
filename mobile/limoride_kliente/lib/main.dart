import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import 'ekran/mapa.dart';
import 'ekran/pedidu.dart';
import 'ekran/tama.dart';
import 'firebase_options.dart';
import 'konstante.dart';

final navKey = GlobalKey<NavigatorState>();

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Api.i.karrega();
  unawaited(Api.i.verifikaServer()); // server foun (domain rasik)? muda automátiku
  unawaited(PetaGoogle.karrega()); // peta Google (satelite foun liu) se server iha key
  await Lian.karrega();
  await Tema.karrega(); // modu nakukun / naroman ne'ebé hili uluk
  FirebaseOptions? opsaun;
  try {
    opsaun = DefaultFirebaseOptions.currentPlatform;
  } catch (_) {
    opsaun = null; // Android ho google-services.json bele la'o nafatin
  }
  await Notif.hahu(opsaun);
  if (Api.i.tamaOna) {
    Nada.karrega();
    Tarifa.karrega();
    TipuMapa.karrega(); // Mapa / Satelite ne'ebé kliente hili ikus
  }
  await CacheMapa.karrega(); // mapa rai iha HP (sinyal lakon: mapa sei mosu)
  runApp(const KlienteApp());
}

class KlienteApp extends StatefulWidget {
  const KlienteApp({super.key});

  @override
  State<KlienteApp> createState() => _KlienteAppState();
}

class _KlienteAppState extends State<KlienteApp> {
  StreamSubscription? _klik;

  @override
  void initState() {
    super.initState();
    // Token la validu ona: ba ekran tama
    Api.i.onLaAutoriza = () async {
      await Api.i.raiToken(null);
      navKey.currentState?.pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const TamaEkran()), (_) => false);
    };
    // Klik notifikasaun -> loke pedidu / chat
    _klik = Notif.klik.listen(_lokeNotif);
    if (Notif.inisial != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _lokeNotif(Notif.inisial!));
    }
    if (Api.i.tamaOna) Notif.rejistuToken();
    VerifikaUpdate.hahu(navKey, 'kliente'); // versaun foun: avizu update
    Tarifa.hahuAuto(); // Admin troka tarifa: folin iha aplikasaun troka automátiku
  }

  void _lokeNotif(Map<String, dynamic> dadus) {
    final id = int.tryParse('${dadus['pedidu_id'] ?? ''}');
    if (id == null || !Api.i.tamaOna) return;
    if (dadus['tipu'] == 'chat') {
      if (ChatEkran.lokeHela == id) return; // chat ne'e loke hela ona
      navKey.currentState?.push(MaterialPageRoute(
          builder: (_) => ChatEkran(pediduId: id, titulu: '${dadus['naran'] ?? t('chat')}', lalais: lalaisKliente)));
    } else {
      navKey.currentState?.push(MaterialPageRoute(builder: (_) => PediduEkran(pediduId: id)));
    }
  }

  @override
  void dispose() {
    _klik?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // Troka lian: aplikasaun tomak hakerek fali ho testu foun (hanesan web)
    return ValueListenableBuilder<String>(
      valueListenable: Lian.notifier,
      builder: (context, lian, _) => ValueListenableBuilder<bool>(
        valueListenable: Tema.nakukun,
        builder: (context, nakukun, _) => MaterialApp(
          navigatorKey: navKey,
          title: 'LR Ojek Online',
          debugShowCheckedModeBanner: false,
          theme: temaLimoride(nakukun: nakukun),
          // Menu bulat flutuante (modu naroman / nakukun): bele dada ba fatin hotu
          builder: (context, child) => MenuFlutua(child: child!),
          home: Api.i.tamaOna ? const MapaEkran() : const TamaEkran(),
        ),
      ),
    );
  }
}
