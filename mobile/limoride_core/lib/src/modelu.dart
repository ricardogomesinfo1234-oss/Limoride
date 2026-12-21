import 'package:latlong2/latlong.dart';

import 'tarifa.dart';

double _d(dynamic v) => v == null ? 0 : (v as num).toDouble();
double? _dn(dynamic v) => v == null ? null : (v as num).toDouble();
int _i(dynamic v) => v == null ? 0 : (v as num).toInt();
String _s(dynamic v) => v?.toString() ?? '';

/// Uza-na'in ne'ebé tama (kliente ka driver)
class Ime {
  final int id;
  final String naran, email, rola, telefone;
  final int bintang, viajenTinan;
  // Driver de'it
  final String jenis, plat, foto, status, deskrisaunHalangan, tipuMotor;
  final double? saldo;
  final bool bloku, trokaPassword;
  final double multaDeve; // kliente: multa kansela seidauk selu
  final bool koinAtivu; // menu Koin mosu de'it se admin ativa

  Ime.fromJson(Map<String, dynamic> j)
      : id = _i(j['id']),
        naran = _s(j['naran']),
        email = _s(j['email']),
        rola = _s(j['rola']),
        telefone = _s(j['telefone']),
        bintang = _i(j['bintang']),
        viajenTinan = _i(j['viajen_tinan']),
        jenis = _s(j['jenis']),
        plat = _s(j['plat']),
        foto = _s(j['foto']),
        status = _s(j['status']),
        deskrisaunHalangan = _s(j['deskrisaun_halangan']),
        tipuMotor = _s(j['tipu_motor']),
        saldo = _dn(j['saldo']),
        bloku = j['bloku'] == true,
        trokaPassword = j['troka_password'] == true,
        multaDeve = _d(j['multa_deve']),
        koinAtivu = j['koin_ativu'] == true;
}

class Kareta {
  final int numero, kadeira;
  final String merek, plat, foto, kor;
  /// Folin bokin kareta ne'e tuir merek / modelu (Tarifa Kareta); null = tarifa Kareta jerál
  final TabelaTarifa? tarifa;

  Kareta.fromJson(Map<String, dynamic> j)
      : numero = _i(j['numero']),
        kadeira = _i(j['kadeira']),
        merek = _s(j['merek']),
        plat = _s(j['plat']),
        foto = _s(j['foto']),
        kor = _s(j['kor']),
        tarifa = j['tarifa'] is Map ? TabelaTarifa.fromJson((j['tarifa'] as Map).cast()) : null;
}

/// Driver iha mapa kliente
class DriverMapa {
  final int id, bintang, viajenTinan;
  final String naran, jenis, plat, veikulu, kor, foto, fotoMotor, status, tipuMotor, kategoria;
  final bool online;
  final double? lat, lng, km;
  final List<Kareta> kareta;

  DriverMapa.fromJson(Map<String, dynamic> j)
      : id = _i(j['id']),
        bintang = _i(j['bintang']),
        viajenTinan = _i(j['viajen_tinan']),
        naran = _s(j['naran']),
        jenis = _s(j['jenis']),
        plat = _s(j['plat']),
        veikulu = _s(j['veikulu']),
        kor = _s(j['kor']),
        foto = _s(j['foto']),
        fotoMotor = _s(j['foto_motor']),
        status = _s(j['status']),
        tipuMotor = _s(j['tipu_motor']),
        kategoria = j['kategoria'] == null ? (j['jenis'] == 'taksi' ? 'taksi' : 'ojek') : _s(j['kategoria']),
        online = j['online'] == true,
        lat = _dn(j['lat']),
        lng = _dn(j['lng']),
        km = _dn(j['km']),
        kareta = ((j['kareta'] as List?) ?? []).map((k) => Kareta.fromJson((k as Map).cast())).toList();

  bool get taksi => jenis == 'taksi';
  bool get boot => tipuMotor == 'boot';
  LatLng? get pozisaun => lat == null || lng == null ? null : LatLng(lat!, lng!);
}

/// Pedidu (order)
class Pedidu {
  final int id;
  final String status, statusTeks, data, tipuViajen, plat, destinuNaran, patokan;
  final double distansiaKm, distansiaTotalKm, tarifa, multaHein;
  final LatLng foti, destinu;
  final int? resta, pediduFoun, karetaNumero;
  final String kanselaHusi, kanselaRazaun;
  final bool chat, beleKansela;
  final int chatFoun;
  // Driver
  final int driverId;
  final String driverNaran, driverJenis, driverFoto, driverTelefone, driverKor;
  final LatLng? driverPozisaun;
  // Kliente (ba driver)
  final String klienteNaran, klienteTelefone;
  final double? baKlienteKm;
  // Hanesan tabela detalle web
  final String tipuViajenTeks, multaEstadu, kanselaHusiTeks, dataKansela;
  final double multa, multaKanselaAgora;
  final bool toO; // driver to'o ona fatin foti (prontu antar kliente)

  Pedidu.fromJson(Map<String, dynamic> j)
      : id = _i(j['id']),
        status = _s(j['status']),
        statusTeks = _s(j['status_teks']),
        data = _s(j['data']),
        tipuViajen = _s(j['tipu_viajen']),
        plat = _s(j['plat']),
        destinuNaran = _s((j['destinu'] as Map?)?['naran']),
        patokan = _s(j['patokan']),
        distansiaKm = _d(j['distansia_km']),
        distansiaTotalKm = _d(j['distansia_total_km']),
        tarifa = _d(j['tarifa']),
        multaHein = _d(j['multa_hein']),
        foti = LatLng(_d((j['foti'] as Map)['lat']), _d((j['foti'] as Map)['lng'])),
        destinu = LatLng(_d((j['destinu'] as Map)['lat']), _d((j['destinu'] as Map)['lng'])),
        resta = j['resta'] == null ? null : _i(j['resta']),
        pediduFoun = j['pedidu_foun'] == null ? null : _i(j['pedidu_foun']),
        karetaNumero = j['kareta_numero'] == null ? null : _i(j['kareta_numero']),
        kanselaHusi = _s(j['kansela_husi']),
        kanselaRazaun = _s(j['kansela_razaun']),
        chat = j['chat'] == true,
        beleKansela = j['bele_kansela'] == true,
        chatFoun = _i(j['chat_foun']),
        driverId = _i((j['driver'] as Map)['id']),
        driverNaran = _s((j['driver'] as Map)['naran']),
        driverJenis = _s((j['driver'] as Map)['jenis']),
        driverFoto = _s((j['driver'] as Map)['foto']),
        driverTelefone = _s((j['driver'] as Map)['telefone']),
        driverKor = _s((j['driver'] as Map)['kor']),
        driverPozisaun = (j['driver'] as Map)['lat'] == null
            ? null
            : LatLng(_d((j['driver'] as Map)['lat']), _d((j['driver'] as Map)['lng'])),
        klienteNaran = _s((j['kliente'] as Map?)?['naran']),
        klienteTelefone = _s((j['kliente'] as Map?)?['telefone']),
        baKlienteKm = _dn(j['ba_kliente_km']),
        tipuViajenTeks = _s(j['tipu_viajen_teks']),
        multaEstadu = _s(j['multa_estadu']),
        kanselaHusiTeks = _s(j['kansela_husi_teks']),
        dataKansela = _s(j['data_kansela']),
        multa = _d(j['multa']),
        multaKanselaAgora = _d(j['multa_kansela_agora']),
        toO = j['to_o'] == true;

  bool get ativu => status == 'pendente' || status == 'simu' || status == 'kaer';
  bool get taksi => driverJenis == 'taksi';
  bool get baFila => tipuViajen == 'ba_fila';
}

class Mensajem {
  final int id;
  final bool ita, leeOna, hamoos; // hamoos = hamoos ona ba ema na'in rua
  final String husi, tipu, teks, arkivu, ora;
  final int? duru;

  Mensajem.fromJson(Map<String, dynamic> j)
      : id = _i(j['id']),
        ita = j['ita'] == true,
        leeOna = j['lee_ona'] == true,
        hamoos = j['hamoos'] == true,
        husi = _s(j['husi']),
        tipu = _s(j['tipu']),
        teks = _s(j['teks']),
        arkivu = _s(j['arkivu']),
        ora = _s(j['ora']),
        duru = j['duru'] == null ? null : _i(j['duru']);

  /// Mensajem ne'e hamoos ona ba hotu: testu / foto / voz lakon
  Mensajem.hamoosOna(Mensajem m)
      : id = m.id,
        ita = m.ita,
        leeOna = m.leeOna,
        hamoos = true,
        husi = m.husi,
        tipu = 'teks',
        teks = '',
        arkivu = '',
        ora = m.ora,
        duru = null;
}
