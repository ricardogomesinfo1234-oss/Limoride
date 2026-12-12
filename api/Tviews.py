"""API Dadus Test ba aplikasaun HP kliente (KLIENTE TEST de'it): tarifa tuir kategoria kadeira / merek / jerál
ho KM test (1, 2, 3, 5, 10) no driver test (kareta 5-7-12 kadeira, motor) ho status online.
Hanesan pájina Dadus Test iha painel, maibé iha HP."""
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from Main.lian import tradus
from Ojek.dadus_test import DRIVER_TEST, KLIENTE_TEST, KM_TEST, _dadus, driver_test, online_driver_test
from Ojek.distansia import dadus_tarifa_rejistu, tabela_tarifa, tarifa_json, tarifa_kareta_ba
from Ojek.mapa_driver import ONLINE_SEGUNDU
from Ojek.models import kategoria_tarifa
from .erro import erro
from .permisaun import EhKliente


def eh_kliente_test(user):
    return user.username == KLIENTE_TEST['email']


def _veikulu_test(tipu):
    """Kareta / motor driver test ho tabela tarifa ne'ebé sistema uza (app sura folin ho TabelaTarifa)."""
    import json
    d = _dadus(tipu)
    if d['jenis'] == 'taksi':
        lista = [{'numero': 1, 'merek': d['merek'], 'kadeira': d['kadeira'], 'plat': d['plat']}] + d['kareta_tambahan']
        rezultadu = []
        for k in lista:
            naran, tabela = tarifa_kareta_ba(k['merek'], k['kadeira'])
            rezultadu.append({**k, 'tarifa_naran': naran or tradus('tarifa_jeral_kareta'), 'tarifa': tabela})
        return rezultadu
    kategoria = kategoria_tarifa(d['jenis'], d['tipu_motor'])
    tabela = tabela_tarifa(kategoria) or json.loads(tarifa_json(kategoria))
    return [{'numero': 1, 'merek': d['merek'], 'kadeira': None, 'plat': d['plat'],
             'tarifa_naran': tradus('kategoria_' + kategoria), 'tarifa': tabela}]


@api_view(['GET', 'POST'])
@permission_classes([EhKliente])
def dadus_test(request):
    """GET: dadus test. POST: driver test hotu online agora (GPS iha Dili) atu haree iha mapa / Driver Online."""
    if not eh_kliente_test(request.user):
        return erro('api_la_bele', 403, 'la_bele')
    if request.method == 'POST':
        for tipu in DRIVER_TEST:
            online_driver_test(tipu)
    agora = timezone.now()
    driver = []
    for tipu, d in DRIVER_TEST.items():
        dr = driver_test(tipu)
        online = bool(dr and dr.lokasaun_data and (agora - dr.lokasaun_data).total_seconds() <= ONLINE_SEGUNDU)
        driver.append({'tipu': tipu, 'naran': d['naran'], 'iha': dr is not None, 'online': online,
                       'status': tradus(f'status_{dr.status}') if dr else '', 'veikulu': _veikulu_test(tipu)})
    tarifa = dadus_tarifa_rejistu()
    kategoria = sorted(tarifa['kadeira'], key=lambda k: k['hahu'])
    return Response({
        'km': KM_TEST,
        'kategoria': [{'naran': k['naran'], 'kadeira': f"{k['hahu']} - {k['to']}" if k['to'] != k['hahu']
                       else str(k['hahu']), 'tarifa': k['tarifa']} for k in kategoria if k['tarifa']],
        'merek': [m for m in tarifa['modelu'] if m['tarifa']],
        'jeral': [{'naran': tradus('kategoria_' + k), 'tarifa': tarifa[k]} for k in ('taksi', 'ojek', 'ojek_boot')],
        'driver': driver,
    })
