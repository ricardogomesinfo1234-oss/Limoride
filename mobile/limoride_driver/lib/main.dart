import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

import 'ekran/dashboard.dart';
import 'ekran/login.dart';
import 'firebase_options.dart';
import 'gps.dart';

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
    opsaun = null;
  }
  await Notif.hahu(opsaun);
  if (Api.i.tamaOna) Nada.karrega();
  TipuMapa.karrega(); // Mapa / Satelite ne'ebé driver hili ikus
  await CacheMapa.karrega(); // mapa rai iha HP (sinyal lakon: mapa sei mosu)
  runApp(const DriverApp());
}

class DriverApp extends StatefulWidget {
  const DriverApp({super.key});

  @override
  State<DriverApp> createState() => _DriverAppState();
}

class _DriverAppState extends State<DriverApp> {
  @override
  void initState() {
    super.initState();
    Api.i.onLaAutoriza = () async {
      await Gps.para();
      await Api.i.raiToken(null);
      navKey.currentState?.pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const LoginEkran()), (_) => false);
    };
    if (Api.i.tamaOna) Notif.rejistuToken();
    VerifikaUpdate.hahu(navKey, 'driver'); // versaun foun: avizu update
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
          title: 'LR Ojek Driver',
          debugShowCheckedModeBanner: false,
          theme: temaLimoride(nakukun: nakukun),
          // Menu bulat flutuante (modu naroman / nakukun): bele dada ba fatin hotu
          builder: (context, child) => MenuFlutua(child: child!),
          // Klik notifikasaun: dashboard mak loke pedidu foun / viajen (polling kada segundu 3)
          home: Api.i.tamaOna ? const DashboardEkran() : const LoginEkran(),
        ),
      ),
    );
  }
}
