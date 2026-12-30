import json
from decimal import Decimal, ROUND_HALF_UP
from math import ceil, radians, sin, cos, asin, sqrt
from urllib.request import Request, urlopen

from django.conf import settings

# Kór pontu ojek iha mapa, atu ojek ida-idak iha kór ne'ebé la hanesan.
PALETA_KOR = [
    '#e6194b', '#3cb44b', '#4363d8', '#f58231', '#911eb4', '#42d4f4',
    '#f032e6', '#9a6324', '#800000', '#008080', '#000075', '#808000',
    '#ffe119', '#aaffc3', '#ffd8b1', '#a9a9a9', '#bfef45', '#fabed4',
]


def kalkula_distansia_km(lat1, lng1, lat2, lng2):
    """Distansia liña-lurus (haversine) iha km."""
    lat1, lng1, lat2, lng2 = map(radians, (lat1, lng1, lat2, lng2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return 6371 * 2 * asin(sqrt(a))


def kalkula_distansia_dalan_km(lat1, lng1, lat2, lng2):
    """Distansia tuir dalan iha km: Google Routes (se GOOGLE_MAPS_KEY iha), OSRM, ka liña-lurus (haversine)."""
    from Main.google_mapa import distansia_km
    km = distansia_km(lat1, lng1, lat2, lng2)
    if km is not None:
        return km
    if settings.OSRM_URL:
        url = (f'{settings.OSRM_URL}/driving/{float(lng1)},{float(lat1)};{float(lng2)},{float(lat2)}'
               '?overview=false')
        try:
            with urlopen(Request(url, headers={'User-Agent': 'tulahau'}), timeout=5) as resposta:
                dadus = json.load(resposta)
            if dadus.get('code') == 'Ok' and dadus.get('routes'):
                return dadus['routes'][0]['distance'] / 1000
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return kalkula_distansia_km(lat1, lng1, lat2, lng2)


def tabela_tarifa(jenis_kendaraan):
    """Tarifa KM ne'ebé Admin hatama: {'lista': [[km, folin], ...], 'aumenta': folin kada km tan}.
    None se seidauk iha (uza tarifa husi settings)."""
    from .models import tb_tarifa_aumenta, tb_tarifa_km
    lista = [[float(r.km), float(r.folin)] for r in tb_tarifa_km.objects.filter(jenis_kendaraan=jenis_kendaraan)]
    if not lista and jenis_kendaraan == 'ojek_boot':
        return tabela_tarifa('ojek')          # Motor Boot seidauk iha tabela: uza tarifa Motor Kiik
    if not lista:
        return None
    aumenta = tb_tarifa_aumenta.objects.filter(jenis_kendaraan=jenis_kendaraan).first()
    tabela = {'lista': lista, 'aumenta': float(aumenta.folin_kada_km) if aumenta else 0.0}
    if aumenta and aumenta.modu == 'otomatiku':
        tabela['km_hahu'] = float(aumenta.km_hahu)   # folin 1 ba distansia dahuluk ne'e (ex. 1.5 km)
    if aumenta and aumenta.pasu_metru and aumenta.pasu_metru != 1000:
        tabela['pasu'] = aumenta.pasu_metru / 1000   # aumenta kada 500 m (0.5 km) ... la'ós kada km
    return tabela


def _aumenta_pasu(liu_km, aumenta, tabela):
    """Folin tan ba distánsia liu (km) depois liña ikus / distansia dahuluk: sa'e kada pasu tomak
    (pasu padraun 1 km; ex. pasu 0.5 km, aumenta $0.50/km: 0.3 km liu = +$0.25, 1 km liu = +$0.50)."""
    pasu = Decimal(str(tabela.get('pasu') or 1))
    n = max(0, ceil((Decimal(str(liu_km)) - Decimal('0.000001')) / pasu))
    return Decimal(str(aumenta)) * pasu * n


def tarifa_json(jenis_kendaraan):
    """Tabela tarifa ba JavaScript (folinTarifa iha mapa.js). Se seidauk iha tabela: tabela husi settings."""
    tabela = tabela_tarifa(jenis_kendaraan)
    if not tabela:
        rate = settings.TARIFA_BA_DEIT_PER_KM
        tabela = {'lista': [[1, max(rate, settings.TARIFA_MINIMU)]], 'aumenta': rate}
    return json.dumps(tabela)


def folin_tuir_tabela(km, tabela):
    """Folin ba distansia 'km' tuir tabela. KM la tomak sa'e ba km tuir mai (2.3 km = 3 km); minimu 1 km.
    Liu km ikus iha tabela: folin km ikus + aumenta x km hira tan. (Hanesan folinTarifa() iha mapa.js)"""
    lista = tabela['lista']
    kada_km = folin_kada_km_tabela(tabela)
    if kada_km is not None:
        # Tarifa ho Aumenta = $0 (ex. '6 km $6'): folin kada km = folin / km, sura tuir km tomak (5 km = $5)
        km_tomak = max(1, ceil(Decimal(str(km)) - Decimal('0.000001')))
        return (kada_km * km_tomak).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    if tabela.get('km_hahu'):
        # Otomátiku: folin ba distansia dahuluk (ex. 1.5 km), depois aumenta kada km (ka kada pasu) tan
        tan = _aumenta_pasu(Decimal(str(km)) - Decimal(str(tabela['km_hahu'])), tabela['aumenta'], tabela)
        return (Decimal(str(lista[0][1])) + tan).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    # Liña dahuluk ne'ebé km >= distansia (km tabela bele desimál, ex. 1.50 km). Tabela km tomak: 2.3 km = 3 km
    dist = Decimal(str(km)) - Decimal('0.000001')
    for km_tabela, folin in lista:
        if Decimal(str(km_tabela)) >= dist:
            return Decimal(str(folin))
    km_ikus, folin_ikus = lista[-1]
    aumenta = Decimal(str(tabela['aumenta']))
    if aumenta <= 0 and Decimal(str(km_ikus)) > 0:
        # Aumenta $0: km liu liña ikus sura ho folin kada km liña ikus (folin sa'e nafatin tuir distánsia)
        aumenta = Decimal(str(folin_ikus)) / Decimal(str(km_ikus))
    # Liu liña ikus: aumenta kada km (ka kada pasu, ex. 500 m) tan
    tan = _aumenta_pasu(Decimal(str(km)) - Decimal(str(km_ikus)), aumenta, tabela)
    return (Decimal(str(folin_ikus)) + tan).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def folin_kada_km_tabela(tabela):
    """Tarifa ne'ebé la iha Aumenta kada KM ($0) no liña ida de'it (otomátiku ka manuál ho KM ida):
    folin kada km = folin / km (ex. '6 km $6' -> $1/km), nune'e folin sa'e tuir distánsia.
    None = tarifa normál (iha aumenta ka tabela KM barak). Hanesan folinKadaKm() iha mapa.js no Dart."""
    lista = tabela.get('lista') or []
    if not lista or float(tabela.get('aumenta') or 0) > 0:
        return None
    if tabela.get('km_hahu'):
        km, folin = Decimal(str(tabela['km_hahu'])), Decimal(str(lista[0][1]))
    elif len(lista) == 1:
        km, folin = Decimal(str(lista[0][0])), Decimal(str(lista[0][1]))
    else:
        return None
    return folin / km if km > 0 else None


def _normal(teks):
    return ' '.join((teks or '').lower().split())


def modelu_kareta(merek):
    """Tarifa Kareta (merek / modelu) ne'ebé tuir merek kareta driver: hanesan loos uluk,
    depois naran modelu iha merek (ex. 'Avanza' iha 'Toyota Avanza 2019'), naran naruk liu mak manan."""
    from .models import tb_modelu_kareta
    merek = _normal(merek)
    if not merek:
        return None
    lista = list(tb_modelu_kareta.objects.filter(tipu='merek').prefetch_related('tarifa'))
    for m in lista:
        if _normal(m.merek_modelu) == merek:
            return m
    tuir = [m for m in lista if _normal(m.merek_modelu) and _normal(m.merek_modelu) in merek]
    return max(tuir, key=lambda m: len(m.merek_modelu)) if tuir else None


def kategoria_kadeira(kadeira):
    """Tarifa Kareta tipu kadeira ne'ebé kadeira kareta tama (ex. 8 kadeira -> '7 - 9 kadeira'). None se la iha."""
    from .models import tb_modelu_kareta
    try:
        kadeira = int(kadeira or 0)
    except (TypeError, ValueError):
        return None
    if kadeira <= 0:
        return None
    for m in tb_modelu_kareta.objects.filter(tipu='kadeira').prefetch_related('tarifa').order_by('kadeira_hahu'):
        if (m.kadeira_hahu or 0) <= kadeira <= (m.kadeira_to or m.kadeira_hahu or 0):
            return m
    return None


def tarifa_kareta_ba(merek, kadeira=None):
    """Tarifa ba kareta ida: (naran tarifa, tabela).
    Orden: 1) total kadeira (ex. 7 - 9 kadeira)  2) merek / modelu  3) tarifa Kareta jerál."""
    for m in (kategoria_kadeira(kadeira), modelu_kareta(merek)):
        tabela = m.tabela() if m else None
        if tabela:
            return m.merek_modelu, tabela
    return '', json.loads(tarifa_json('taksi'))


def tabela_kareta(merek, kadeira=None):
    """Tabela tarifa ba kareta ida (kadeira -> merek -> jerál). Sempre fila dict (ba JS / app)."""
    return tarifa_kareta_ba(merek, kadeira)[1]


def dadus_tarifa_rejistu():
    """Rejistu driver: Tarifa Kareta (merek / modelu) + tarifa jerál Motor Boot / Motor Kiik / Kareta,
    ba hatudu folin 1 KM, 2 KM... iha sorin kareta no motor (JS)."""
    from .models import tb_modelu_kareta
    lista = list(tb_modelu_kareta.objects.prefetch_related('tarifa'))
    return {
        'modelu': [{'naran': m.merek_modelu, 'tarifa': m.tabela()} for m in lista if m.tipu == 'merek'],
        # Tarifa tuir total kadeira (uluk liu merek)
        'kadeira': [{'naran': m.merek_modelu, 'hahu': m.kadeira_hahu, 'to': m.kadeira_to or m.kadeira_hahu,
                     'tarifa': m.tabela()} for m in lista if m.tipu == 'kadeira' and m.kadeira_hahu],
        'taksi': json.loads(tarifa_json('taksi')),
        'ojek': json.loads(tarifa_json('ojek')),
        'ojek_boot': json.loads(tarifa_json('ojek_boot')),
    }


def kalkula_tarifa(km, tipu_viajen='ba_deit', jenis_kendaraan='ojek', tabela=None):
    """Return (distansia_total_km, tarifa). Ba no fila = distansia 2x.
    Tarifa tuir tabela KM (Admin hatama kada jenis kendaraan); se seidauk iha tabela: folin kada km husi settings.
    tabela = tabela kareta ne'ebé kliente hili (Tarifa Kareta tuir merek)."""
    km = Decimal(str(km))
    total = km * 2 if tipu_viajen == 'ba_fila' else km
    tabela = tabela or tabela_tarifa(jenis_kendaraan)
    if tabela:
        tarifa = folin_tuir_tabela(total, tabela)
    else:
        rate = settings.TARIFA_BA_FILA_PER_KM if tipu_viajen == 'ba_fila' else settings.TARIFA_BA_DEIT_PER_KM
        tarifa = max(total * Decimal(str(rate)), Decimal(str(settings.TARIFA_MINIMU)))
    return total, tarifa.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def kor_foun(kor_uza):
    """Kór dahuluk iha paleta ne'ebé ojek seluk seidauk uza; se hotu, fila hahú fali."""
    for kor in PALETA_KOR:
        if kor not in kor_uza:
            return kor
    return PALETA_KOR[len(kor_uza) % len(PALETA_KOR)]
