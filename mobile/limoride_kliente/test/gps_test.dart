import 'package:flutter_test/flutter_test.dart';
import 'package:limoride_core/limoride_core.dart';

void main() {
  test('FiltruGps: sala liu 50 m la uza se foin hetan pozisaun di\'ak', () {
    final f = FiltruGps();
    final o = DateTime(2026, 1, 1, 8);
    DateTime s(int n) => o.add(Duration(seconds: n));
    expect(f.simu(400, agora: o), true); // dahuluk: simu (ho avizu)
    expect(gpsMetru.value, 400);
    expect(f.simu(120, agora: s(2)), true); // di'ak liu uluk
    expect(f.simu(10, agora: s(4)), true);
    expect(f.simu(300, agora: s(6)), false); // haksoit: la uza
    expect(gpsMetru.value, 10);
    expect(f.simu(45, agora: s(8)), true);
    expect(f.simu(300, agora: s(60)), true); // sinál ladi'ak nafatin
  });
}
