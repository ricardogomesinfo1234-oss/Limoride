import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:limoride_kliente/ekran/kodigu.dart';

/// Kliente kopia kodigu iha Gmail -> fila ba aplikasaun: kodigu 6 dígitu tama automátiku iha kampu.
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  void clipboard(String teks) {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, (call) async {
      if (call.method == 'Clipboard.getData') return {'text': teks};
      return null;
    });
  }

  testWidgets('Kodigu husi clipboard tama automátiku', (tester) async {
    clipboard('123456 - Kodigu konfirmasaun LIMORIDE');
    await tester.pumpWidget(const MaterialApp(home: KodiguEkran(email: 'a@b.tl', espera: 60, validu: 600)));
    await tester.pump();
    expect(find.text('123456'), findsOneWidget);
  });

  testWidgets('Clipboard la iha kodigu 6 dígitu: kampu mamuk', (tester) async {
    clipboard('telefone 77123 / 12345678');
    await tester.pumpWidget(const MaterialApp(home: KodiguEkran(email: 'a@b.tl', espera: 60, validu: 600)));
    await tester.pump();
    expect(find.text('123456'), findsNothing);
    expect(find.text('12345678'), findsNothing);
  });
}
