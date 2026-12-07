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
  FirebaseOptions? opsaun;
  try {
    opsaun = DefaultFirebaseOptions.currentPlatform;
  } catch (_) {
    opsaun = null;
  }
  await Notif.hahu(opsaun);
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
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      navigatorKey: navKey,
      title: 'LIMORIDE Driver',
      debugShowCheckedModeBanner: false,
      theme: temaLimoride(),
      // Klik notifikasaun: dashboard mak loke pedidu foun / viajen (polling kada segundu 3)
      home: Api.i.tamaOna ? const DashboardEkran() : const LoginEkran(),
    );
  }
}
