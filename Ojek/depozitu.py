from decimal import Decimal
from functools import wraps
from math import ceil

from django.db import transaction
from django.shortcuts import redirect

from .models import tb_depozitu, tb_tarifa_aumenta, tb_transasaun


def folin_kurangu(pedidu):
    """Folin ne'ebé aplikasi kurangu husi depozitu driver ba viajen ida: kurangu kada KM (Admin hatama
    iha Tarifa KM) x distansia (km la tomak sa'e: 2.3 km = 3 km). La liu tarifa. Seidauk hatama: tarifa tomak."""
    konfig = tb_tarifa_aumenta.objects.filter(jenis_kendaraan=pedidu.driver.jenis_kendaraan).first()
    if konfig is None or konfig.komisaun_kada_km is None:
        return pedidu.tarifa
    km = pedidu.distansia_total_km or pedidu.distansia_km or Decimal('0')
    n = max(1, ceil(Decimal(str(km)) - Decimal('0.000001')))
    return min(konfig.komisaun_kada_km * n, pedidu.tarifa)


def garante_depozitu(driver):
    """Driver foun: kria depozitu ho saldo 0 (bloku te hatama deposito)."""
    dep, _ = tb_depozitu.objects.get_or_create(driver=driver)
    return dep


@transaction.atomic
def aumenta_depozitu(driver, montante):
    """Hatama deposito ba driver ida. Retorna depozitu ne'ebé atualiza ona."""
    dep = tb_depozitu.objects.select_for_update().get(pk=garante_depozitu(driver).pk)
    dep.saldo = (dep.saldo or Decimal('0')) + Decimal(montante)
    dep.save(update_fields=['saldo'])
    tb_transasaun.objects.create(depozitu=dep, tipu='deposito', montante=montante, saldo_depois=dep.saldo)
    return dep


@transaction.atomic
def kurangu_tarifa(pedidu):
    """Bainhira viajen remata: kurangu aplikasi (kada KM) kurangu husi depozitu. La kurangu tan dala rua ba pedidu ida."""
    dep = tb_depozitu.objects.select_for_update().filter(driver=pedidu.driver).first()
    if dep is None:
        return  # driver antigu (la iha depozitu): la kurangu
    if tb_transasaun.objects.filter(pedidu=pedidu, tipu='tarifa').exists():
        return
    folin = folin_kurangu(pedidu)
    dep.saldo = dep.saldo - folin
    dep.save(update_fields=['saldo'])
    tb_transasaun.objects.create(
        depozitu=dep, tipu='tarifa', montante=-folin, saldo_depois=dep.saldo, pedidu=pedidu)


def driver_bloku(driver):
    """True bainhira driver iha depozitu no saldo ka'ik ona (<= 0)."""
    if driver is None:
        return False
    dep = tb_depozitu.objects.filter(driver=driver).first()
    return dep is not None and dep.saldo <= 0


def driver_bele_servisu(view_func):
    """Bloku pájina driver bainhira depozitu la iha. Uza iha leten @allowed_users(['Driver'])."""
    @wraps(view_func)
    def wrapper_func(request, *args, **kwargs):
        driver = getattr(request.user, 'driver', None)
        if driver_bloku(driver):
            return redirect('driver_bloku')
        return view_func(request, *args, **kwargs)
    return wrapper_func
