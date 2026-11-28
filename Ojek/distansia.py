from decimal import Decimal, ROUND_HALF_UP
from math import radians, sin, cos, asin, sqrt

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


def kalkula_tarifa(km, tipu_viajen='ba_deit'):
    """Return (distansia_total_km, tarifa). Ba no fila = distansia 2x ho tarifa per km seluk."""
    km = Decimal(str(km))
    if tipu_viajen == 'ba_fila':
        total = km * 2
        rate = Decimal(str(settings.TARIFA_BA_FILA_PER_KM))
    else:
        total = km
        rate = Decimal(str(settings.TARIFA_BA_DEIT_PER_KM))
    tarifa = max(total * rate, Decimal(str(settings.TARIFA_MINIMU)))
    return total, tarifa.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def kor_foun(kor_uza):
    """Kór dahuluk iha paleta ne'ebé ojek seluk seidauk uza; se hotu, fila hahú fali."""
    for kor in PALETA_KOR:
        if kor not in kor_uza:
            return kor
    return PALETA_KOR[len(kor_uza) % len(PALETA_KOR)]
