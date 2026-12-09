"""Mapa Driver: driver haree driver hotu ne'ebé online agora (status Aktivu + GPS ikus liu minutu 3)."""
from datetime import timedelta

from django.db.models import Exists, OuterRef
from django.utils import timezone

from .models import PEDIDU_LA_O, tb_driver, tb_pedidu

ONLINE_SEGUNDU = 180     # GPS ikus liu minutu 3 = offline (hanesan mapa kliente)


def driver_online(eu=None):
    """Lista driver online ho koordenada (ba mapa driver web + app). eu = driver ne'ebé haree (marka 'eu')."""
    limite = timezone.now() - timedelta(seconds=ONLINE_SEGUNDU)
    la_o = tb_pedidu.objects.filter(driver=OuterRef('pk'), status__in=PEDIDU_LA_O)
    qs = (tb_driver.objects.filter(user__is_active=True, status='aktivu', lokasaun_data__gte=limite)
          .exclude(latitude=None).exclude(longitude=None)
          .annotate(ada_order=Exists(la_o)).order_by('naran_kompletu'))
    lista = []
    for d in qs:
        lista.append({
            'id': d.pk,
            'naran': d.naran_kompletu,
            'plat': d.plat_motor,
            'jenis': d.jenis_kendaraan,
            'tipu_motor': d.tipu_motor if d.jenis_kendaraan == 'ojek' else '',
            'kategoria': d.kategoria,          # ojek_boot / ojek (motor kiik) / taksi
            'lat': d.latitude,
            'lng': d.longitude,
            'estadu': d.estadu_mapa,           # bebas (hijau) / order (kuning)
            'warna': d.warna_mapa,
            'eu': bool(eu and d.pk == eu.pk),  # ita rasik
        })
    return lista
