import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import 'api.dart';
import 'konfig.dart';
import 'lian.dart';

/// Mensajem badak iha okos ekran (erro: mean)
void hatuduMensajem(BuildContext context, Object mensajem, {bool erro = false}) {
  if (!context.mounted) return;
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(
      content: Text(mensajem.toString()),
      backgroundColor: erro ? Kor.mean : Kor.navy,
    ));
}

/// Item menu okos: ikon + label. onTap null = ekran agora (item dahuluk).
class MenuOkosItem {
  final IconData ikon;
  final String label;
  final VoidCallback? onTap;
  final int badge; // numeru mean (ex: notifikasaun foun)
  const MenuOkosItem(this.ikon, this.label, [this.onTap, this.badge = 0]);
}

/// Menu okos (footer, hanesan web): menu HOTU hanesan ikon + naran (la iha sidebar / folha menu).
/// Menu barak liu ekran -> bele hili ba karuk/loos (scroll horizontál). Item index 0 = pájina agora.
class MenuOkos extends StatelessWidget {
  final List<MenuOkosItem> items;
  final int ativu;
  const MenuOkos({super.key, required this.items, this.ativu = 0});

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Kor.kaixa,
      elevation: 10,
      child: SafeArea(
        top: false,
        child: SizedBox(
          height: 64,
          child: LayoutBuilder(builder: (context, c) {
            // Item uitoan: fahe luan hanesan; barak: luan 84 no scroll
            final luan = (c.maxWidth / items.length).clamp(84.0, 130.0);
            return ListView(
              scrollDirection: Axis.horizontal,
              children: [
                for (var n = 0; n < items.length; n++)
                  _item(items[n], luan, n == ativu),
              ],
            );
          }),
        ),
      ),
    );
  }

  Widget _item(MenuOkosItem i, double luan, bool hili) {
    final kor = hili ? Kor.matak : Colors.grey.shade600;
    return SizedBox(
      width: luan,
      child: InkWell(
        onTap: i.onTap,
        child: Stack(children: [
          if (hili)
            Positioned(
              top: 0,
              left: luan * .22,
              right: luan * .22,
              child: Container(
                height: 3,
                decoration: const BoxDecoration(
                    color: Kor.laranja, borderRadius: BorderRadius.vertical(bottom: Radius.circular(3))),
              ),
            ),
          Center(
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              Badge(
                isLabelVisible: i.badge > 0,
                label: Text('${i.badge}'),
                child: Icon(i.ikon, color: kor, size: 24),
              ),
              const SizedBox(height: 3),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 2),
                child: Text(i.label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: kor)),
              ),
            ]),
          ),
        ]),
      ),
    );
  }
}

/// Pájina ne'ebé loke husi menu okos: menu okos hatudu nafatin iha okos (hanesan web).
/// [menu] = MenuOkos ho item ne'ebé ativu (pájina ne'e).
class EkranHoMenu extends StatelessWidget {
  final Widget ekran;
  final Widget menu;
  const EkranHoMenu({super.key, required this.ekran, required this.menu});

  @override
  Widget build(BuildContext context) => Scaffold(body: ekran, bottomNavigationBar: menu);
}

/// Loke pájina husi menu okos. Pájina menu seluk ne'ebé loke hela (iha leten [rotaPrinsipal]) taka uluk,
/// nune'e pájina la tumpuk. Fila Future bainhira pájina ne'e taka.
Future<void> lokeHusiMenu(BuildContext context, Route<dynamic>? rotaPrinsipal, Widget ekran, Widget menu) {
  final nav = Navigator.of(context);
  if (rotaPrinsipal != null) nav.popUntil((r) => r == rotaPrinsipal);
  return nav.push(MaterialPageRoute(builder: (_) => EkranHoMenu(ekran: ekran, menu: menu)));
}

/// Bintang rankin (0-5, viajen iha tinan ida)
class Bintang extends StatelessWidget {
  final int n;
  final double size;
  const Bintang(this.n, {super.key, this.size = 16});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: List.generate(
        5,
        (i) => Icon(i < n ? Icons.star_rounded : Icons.star_outline_rounded,
            size: size, color: i < n ? Kor.laranja : Colors.grey.shade400),
      ),
    );
  }
}

/// Foto husi server (presiza token): bulat ho ikon se la iha foto
class FotoRede extends StatelessWidget {
  final String url;
  final double size;
  final IconData ikon;
  final Color kor;
  const FotoRede(this.url, {super.key, this.size = 56, this.ikon = Icons.person, this.kor = Kor.navy});

  @override
  Widget build(BuildContext context) {
    final fallback = CircleAvatar(
      radius: size / 2,
      backgroundColor: kor,
      child: Icon(ikon, color: Colors.white, size: size * 0.55),
    );
    if (url.isEmpty) return fallback;
    return ClipOval(
      child: Image.network(
        url,
        headers: Api.i.headers,
        width: size,
        height: size,
        fit: BoxFit.cover,
        errorBuilder: (_, __, ___) => fallback,
      ),
    );
  }
}

/// Status pedidu ho kór
class StatusChip extends StatelessWidget {
  final String status, teks;
  const StatusChip(this.status, this.teks, {super.key});

  static Color kor(String status) {
    switch (status) {
      case 'pendente':
        return Kor.laranja;
      case 'simu':
        return Kor.azul;
      case 'kaer':
        return Kor.navyKlaru;
      case 'remata':
        return Kor.matak;
      default:
        return Kor.mean;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(color: kor(status).withOpacity(0.14), borderRadius: BorderRadius.circular(20)),
      child: Text(teks, style: TextStyle(color: kor(status), fontWeight: FontWeight.w700, fontSize: 12.5)),
    );
  }
}

/// Passu viajen: Haruka -> Driver mai -> Iha dalan -> To'o
class PassuViajen extends StatelessWidget {
  final String status;
  const PassuViajen(this.status, {super.key});

  @override
  Widget build(BuildContext context) {
    final naran = [
      t('app_passu_haruka', 'Pedidu haruka'),
      t('app_passu_mai', 'Driver mai foti'),
      t('app_passu_dalan', 'Iha dalan'),
      t('app_passu_to_o', "To'o ona")
    ];
    final agora = {'pendente': 0, 'simu': 1, 'kaer': 2, 'remata': 3}[status] ?? -1;
    return Row(
      children: List.generate(naran.length, (i) {
        final halo = i < agora || status == 'remata';
        final ativu = i == agora && status != 'remata';
        final kor = halo ? Kor.matak : (ativu ? Kor.laranja : Colors.grey.shade400);
        return Expanded(
          child: Column(children: [
            CircleAvatar(
              radius: 13,
              backgroundColor: kor,
              child: halo
                  ? const Icon(Icons.check, size: 16, color: Colors.white)
                  : Text('${i + 1}', style: const TextStyle(color: Colors.white, fontSize: 12)),
            ),
            const SizedBox(height: 4),
            Text(naran[i],
                style: TextStyle(fontSize: 11.5, fontWeight: ativu ? FontWeight.w700 : FontWeight.w500, color: kor)),
          ]),
        );
      }),
    );
  }
}

/// Butaun ikon kiik ho testu (telefone, chat, navigasaun)
class BotaunIkon extends StatelessWidget {
  final IconData ikon;
  final String teks;
  final Color kor;
  final VoidCallback? onTap;
  final int badge;
  const BotaunIkon(this.ikon, this.teks, {super.key, this.kor = Kor.navy, this.onTap, this.badge = 0});

  @override
  Widget build(BuildContext context) {
    return InkWell(
      borderRadius: BorderRadius.circular(14),
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 4),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Badge(
            isLabelVisible: badge > 0,
            label: Text('$badge'),
            child: CircleAvatar(
              radius: 22,
              backgroundColor: onTap == null ? Colors.grey.shade300 : kor.withOpacity(0.12),
              child: Icon(ikon, color: onTap == null ? Colors.grey : kor),
            ),
          ),
          const SizedBox(height: 4),
          Text(teks, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
        ]),
      ),
    );
  }
}

Future<void> telefone(BuildContext context, String numeru) async {
  if (numeru.isEmpty) return;
  final ok = await launchUrl(Uri.parse('tel:${numeru.replaceAll(' ', '')}'));
  if (!ok && context.mounted) hatuduMensajem(context, t('app_telefone_erro', 'La bele loke telefone.'), erro: true);
}

/// Navigasaun Google Maps (lian + lisuk) ba fatin ida
Future<void> navigasaun(double lat, double lng) async {
  await launchUrl(
    Uri.parse('https://www.google.com/maps/dir/?api=1&destination=$lat,$lng&travelmode=driving'),
    mode: LaunchMode.externalApplication,
  );
}

String folin(double valor) =>
    valor < 0 ? '-\$${(-valor).toStringAsFixed(2)}' : '\$${valor.toStringAsFixed(2)}';

String km(double? valor) {
  if (valor == null) return '-';
  return valor < 1 ? '${(valor * 1000).round()} m' : '${valor.toStringAsFixed(1)} km';
}

String minutuSegundu(int segundu) {
  final s = segundu < 0 ? 0 : segundu;
  return '${s ~/ 60}:${(s % 60).toString().padLeft(2, '0')}';
}

/// Logo LIMORIDE (asset iha limoride_core)
class Logo extends StatelessWidget {
  final double size;
  const Logo({super.key, this.size = 96});

  @override
  Widget build(BuildContext context) => ClipRRect(
        borderRadius: BorderRadius.circular(size * 0.22),
        child: Image.asset('assets/logo.png', package: 'limoride_core', width: size, height: size),
      );
}

/// 'taksi' = kareta, 'ojek_boot' = motor boot (sport), 'ojek' = motor kiik (skuter).
IconData ikonKategoria(String? kategoria) => switch (kategoria) {
      'taksi' => Icons.directions_car,
      'ojek_boot' => Icons.two_wheeler,
      _ => Icons.moped,
    };

/// Imajen kor veíkulu (assets/kendaraan): Motor Kiik / Motor Boot / Kareta. kategoria == null / 'hotu' -> ikon lista.
class GambarKategoria extends StatelessWidget {
  final String? kategoria;
  final double size;
  const GambarKategoria(this.kategoria, {super.key, this.size = 40});

  @override
  Widget build(BuildContext context) {
    final naran = switch (kategoria) {
      'taksi' => 'kareta',
      'ojek_boot' => 'motor_boot',
      'ojek' => 'motor_kiik',
      _ => null,
    };
    if (naran == null) return SizedBox(width: size, height: size, child: Icon(Icons.apps, size: size * 0.7));
    return Image.asset('assets/kendaraan/$naran.png', package: 'limoride_core', width: size, height: size,
        filterQuality: FilterQuality.medium,
        errorBuilder: (_, __, ___) => Icon(ikonKategoria(kategoria), size: size * 0.7));
  }
}

/// Label ba butaun hili veíkulu: imajen veíkulu iha leten, testu iha okos.
/// kategoria == null (Hotu) -> ikon lista.
Widget labelKategoria(String? kategoria, String teks) => Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        GambarKategoria(kategoria, size: 40),
        const SizedBox(height: 2),
        Text(teks,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600)),
      ]),
    );
