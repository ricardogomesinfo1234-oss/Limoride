import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'konfig.dart';
import 'lian.dart';

/// Menu bulat flutuante (hanesan web): butaun 56 bele dada ba fatin hotu iha ekran;
/// toka = loke menu Naroman / Nakukun. Fatin rai iha telemovel.
/// Uza iha MaterialApp.builder: `builder: (context, child) => MenuFlutua(child: child!)`.
class MenuFlutua extends StatefulWidget {
  final Widget child;
  const MenuFlutua({super.key, required this.child});

  @override
  State<MenuFlutua> createState() => _MenuFlutuaState();
}

class _MenuFlutuaState extends State<MenuFlutua> {
  static const double _meda = 56;
  Offset? _fatin; // fraksaun (0..1) husi luan / aas ekran
  Offset? _dada; // pozisaun (piksel) durante dada
  bool _loke = false;

  @override
  void initState() {
    super.initState();
    SharedPreferences.getInstance().then((p) {
      final x = p.getDouble('menu_x'), y = p.getDouble('menu_y');
      if (x != null && y != null && mounted) setState(() => _fatin = Offset(x, y));
    });
  }

  Offset _pozisaun(Size ekran, EdgeInsets seguru) {
    final f = _fatin ?? const Offset(0.95, 0.72);
    final x = (f.dx * ekran.width).clamp(6.0, ekran.width - _meda - 6);
    final y = (f.dy * ekran.height).clamp(seguru.top + 6, ekran.height - _meda - seguru.bottom - 6);
    return Offset(x, y);
  }

  Future<void> _rai() async {
    final p = await SharedPreferences.getInstance();
    await p.setDouble('menu_x', _fatin!.dx);
    await p.setDouble('menu_y', _fatin!.dy);
  }

  @override
  Widget build(BuildContext context) {
    final mq = MediaQuery.of(context);
    final ekran = mq.size;
    final pos = _dada ?? _pozisaun(ekran, mq.padding);
    final nakukun = Tema.nakukun.value;
    final leten = pos.dy > ekran.height / 2; // lista mosu iha leten se butaun iha okos
    final karuk = pos.dx > ekran.width / 2;

    Widget item(bool modu, IconData ikon, String teks) => InkWell(
          borderRadius: BorderRadius.circular(10),
          onTap: () {
            setState(() => _loke = false);
            if (Tema.nakukun.value != modu) Tema.troka();
          },
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 11),
            decoration: BoxDecoration(
              color: nakukun == modu ? Kor.dk(const Color(0xFFE8E9F5), const Color(0xFF23263F)) : null,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Row(mainAxisSize: MainAxisSize.min, children: [
              Icon(ikon, size: 20, color: modu ? Kor.navyTeks : Kor.laranja),
              const SizedBox(width: 10),
              Text(teks, style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: Kor.teks)),
            ]),
          ),
        );

    return Stack(children: [
      widget.child,
      if (_loke)
        Positioned.fill(
          child: GestureDetector(behavior: HitTestBehavior.translucent, onTap: () => setState(() => _loke = false)),
        ),
      if (_loke)
        Positioned(
          left: karuk ? null : pos.dx,
          right: karuk ? ekran.width - pos.dx - _meda : null,
          top: leten ? null : pos.dy + _meda + 6,
          bottom: leten ? ekran.height - pos.dy + 6 : null,
          child: Material(
            color: Kor.kaixa,
            elevation: 8,
            borderRadius: BorderRadius.circular(14),
            child: Padding(
              padding: const EdgeInsets.all(6),
              child: IntrinsicWidth(
                child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  item(false, Icons.light_mode, t('tema_naroman', 'Naroman')),
                  item(true, Icons.dark_mode, t('tema_nakukun', 'Nakukun')),
                ]),
              ),
            ),
          ),
        ),
      Positioned(
        left: pos.dx,
        top: pos.dy,
        child: GestureDetector(
          onTap: () => setState(() => _loke = !_loke),
          onPanStart: (_) => setState(() {
            _loke = false;
            _dada = pos;
          }),
          onPanUpdate: (d) => setState(() => _dada = _dada! + d.delta),
          onPanEnd: (_) {
            setState(() {
              _fatin = Offset(_dada!.dx / ekran.width, _dada!.dy / ekran.height);
              _dada = null; // _pozisaun hatama fali iha laran ekran
            });
            _rai();
          },
          child: Semantics(
            button: true,
            label: t('menu_geser', 'Menu'),
            child: Container(
              width: _meda,
              height: _meda,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                gradient: LinearGradient(
                  colors: nakukun
                      ? const [Color(0xFFF6A53A), Color(0xFFD9861A)]
                      : const [Color(0xFF2B2B8A), Color(0xFF1C1C5E)],
                ),
                border: Border.all(color: nakukun ? const Color(0xFF343852) : Colors.white, width: 3),
                boxShadow: const [BoxShadow(color: Colors.black38, blurRadius: 10, offset: Offset(0, 3))],
              ),
              child: Icon(nakukun ? Icons.light_mode : Icons.dark_mode,
                  size: 26, color: nakukun ? Kor.navy : Kor.laranjaKlaru),
            ),
          ),
        ),
      ),
    ]);
  }
}
