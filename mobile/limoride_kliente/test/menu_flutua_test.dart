import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:limoride_core/limoride_core.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  testWidgets('Menu bulat: toka loke menu, hili Nakukun troka tema', (tester) async {
    SharedPreferences.setMockInitialValues({});
    Tema.nakukun.value = false;
    await tester.pumpWidget(ValueListenableBuilder<bool>(
      valueListenable: Tema.nakukun,
      builder: (context, nakukun, _) => MaterialApp(
        theme: temaLimoride(nakukun: nakukun),
        builder: (context, child) => MenuFlutua(child: child!),
        home: const Scaffold(body: Center(child: Text('ekran'))),
      ),
    ));
    await tester.pumpAndSettle();
    expect(find.text('Nakukun'), findsNothing);
    await tester.tap(find.byIcon(Icons.dark_mode));
    await tester.pumpAndSettle();
    expect(find.text('Nakukun'), findsOneWidget);
    await tester.tap(find.text('Nakukun'));
    await tester.pumpAndSettle();
    expect(Tema.nakukun.value, isTrue);
    expect(find.text('Nakukun'), findsNothing);
  });

  testWidgets('Menu bulat: bele dada ba fatin seluk', (tester) async {
    SharedPreferences.setMockInitialValues({});
    Tema.nakukun.value = false;
    await tester.pumpWidget(MaterialApp(
      builder: (context, child) => MenuFlutua(child: child!),
      home: const Scaffold(body: SizedBox()),
    ));
    await tester.pumpAndSettle();
    final antes = tester.getCenter(find.byIcon(Icons.dark_mode));
    await tester.drag(find.byIcon(Icons.dark_mode), const Offset(-200, -300));
    await tester.pumpAndSettle();
    final depois = tester.getCenter(find.byIcon(Icons.dark_mode));
    expect((antes - depois).dx, closeTo(200, 25));
    expect((antes - depois).dy, closeTo(300, 25));
    final p = await SharedPreferences.getInstance();
    expect(p.getDouble('menu_x'), isNotNull);
  });
}
