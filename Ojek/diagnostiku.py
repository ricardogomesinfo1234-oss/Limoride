"""Diagnóstiku GPS driver: server hatene tamba sá driver nia pontu seidauk tama mapa.
Dashboard driver haruka 'sinál' kada segundu 3 (driver_pedidu_json) no relatóriu erro GPS husi browser.
Rai iha cache (la presiza migrasaun)."""
import time

from django.core.cache import cache
from django.utils import timezone

from Main.lian import tradus

DASHBOARD_LOKE_SEGUNDU = 90      # sinál ikus liu ne'e = dashboard taka ona (tab background hanesan halo 60s)


def tanda_dashboard(driver_pk):
    cache.set(f'dash:{driver_pk}', time.time(), 600)


def rai_erro(driver_pk, kode, msg):
    cache.set(f'gps_erro:{driver_pk}', {'kode': kode, 'msg': str(msg)[:120]}, 900)


def hamoos_erro(driver_pk):
    cache.delete(f'gps_erro:{driver_pk}')


def teks_diag(d):
    """Tekstu razaun GPS seidauk tama (tradús tuir lian ativu). Mamuk = GPS di'ak (iha pozisaun foun)."""
    if d.iha_lokasaun and d.lokasaun_data and (timezone.now() - d.lokasaun_data).total_seconds() <= 180:
        return ''
    login = d.user.last_login
    if login is None:
        return tradus('diag_la_login')
    dash = cache.get(f'dash:{d.pk}')
    if dash is None or time.time() - dash > DASHBOARD_LOKE_SEGUNDU:
        return '%s (%s %s)' % (tradus('diag_dash_taka'), tradus('login_ikus'),
                               timezone.localtime(login).strftime('%d/%m %H:%M'))
    erro = cache.get(f'gps_erro:{d.pk}')
    if erro:
        return '%s: %s' % (tradus('diag_erro'), erro['msg'])
    return tradus('diag_hein')
