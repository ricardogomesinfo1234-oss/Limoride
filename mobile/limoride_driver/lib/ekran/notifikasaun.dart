import 'package:flutter/material.dart';
import 'package:limoride_core/limoride_core.dart';

/// Notifikasaun driver (menu okos, hanesan pájina web): pedidu foun / kansela, pájina ida = 10.
class NotifikasaunEkran extends StatefulWidget {
  const NotifikasaunEkran({super.key});

  @override
  State<NotifikasaunEkran> createState() => _NotifikasaunEkranState();
}

class _NotifikasaunEkranState extends State<NotifikasaunEkran> {
  List<Map<String, dynamic>> _notif = [];
  int _pajina = 1, _total = 1;
  bool _hein = true;

  @override
  void initState() {
    super.initState();
    _karrega();
  }

  Future<void> _karrega() async {
    setState(() => _hein = true);
    try {
      final j = await Api.i.get('driver/notifikasaun/', query: {'pajina': '$_pajina'});
      if (!mounted) return;
      setState(() {
        _notif = (j['notifikasaun'] as List).map((n) => (n as Map).cast<String, dynamic>()).toList();
        _pajina = (j['pajina'] as num?)?.toInt() ?? 1;
        _total = (j['total_pajina'] as num?)?.toInt() ?? 1;
      });
    } catch (e) {
      if (mounted) hatuduMensajem(context, e, erro: true);
    } finally {
      if (mounted) setState(() => _hein = false);
    }
  }

  void _ba(int pajina) {
    _pajina = pajina;
    _karrega();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(t('notifikasaun'))),
      body: RefreshIndicator(
        onRefresh: _karrega,
        child: ListView(padding: const EdgeInsets.all(10), children: [
          if (_hein && _notif.isEmpty)
            const Padding(padding: EdgeInsets.all(30), child: Center(child: CircularProgressIndicator()))
          else if (_notif.isEmpty)
            Padding(
              padding: const EdgeInsets.all(24),
              child: Text(t('la_iha_notifikasaun'), style: const TextStyle(color: Colors.black54)),
            )
          else
            Card(
              child: Column(
                children: _notif
                    .map((n) => ListTile(
                          leading: Icon(n['kansela'] == true ? Icons.cancel : Icons.notifications,
                              color: n['kansela'] == true ? Kor.mean : Kor.navy),
                          title: Text('${n['teks']}', style: const TextStyle(fontSize: 14)),
                          subtitle: Text('${n['data']}'),
                          trailing: n['foun'] == true
                              ? Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                  decoration: BoxDecoration(color: Kor.mean, borderRadius: BorderRadius.circular(10)),
                                  child: Text(t('foun'), style: const TextStyle(color: Colors.white, fontSize: 11)),
                                )
                              : null,
                        ))
                    .toList(),
              ),
            ),
          if (_total > 1)
            Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
              TextButton(onPressed: _pajina <= 1 ? null : () => _ba(_pajina - 1), child: Text('« ${t('pajina_uluk')}')),
              Text('$_pajina / $_total'),
              TextButton(
                  onPressed: _pajina >= _total ? null : () => _ba(_pajina + 1),
                  child: Text('${t('pajina_tuir_mai')} »')),
            ]),
        ]),
      ),
    );
  }
}
