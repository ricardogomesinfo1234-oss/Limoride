from decimal import Decimal
from functools import wraps

from django.db import transaction
from django.shortcuts import redirect

from .models import tb_depozitu, tb_komisaun, tb_transasaun


def folin_kurangu(pedidu):
    """Folin ne'ebé aplikasi kurangu husi depozitu driver ba viajen ida (Admin hatama iha Tarifa KM):
    folin fixu kada viajen tuir jenis kendaraan (ex. Motor $0.25, Kareta $1.00), la depende ba km.
    La liu tarifa. La iha regra ba jenis kendaraan ne'e: tarifa tomak."""
    konfig = tb_komisaun.objects.filter(jenis_kendaraan=pedidu.driver.jenis_kendaraan).first()
    if konfig is None:
        return pedidu.tarifa
    return min(konfig.folin, pedidu.tarifa)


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
    if pedidu.driver.modu_selu == 'setor':
        garante_depozitu(pedidu.driver)  # setor: rejista deve maske seidauk iha depozitu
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
    """Depozitu: True bainhira saldo hotu (<= 0). Setor: True bainhira deve husi loron uluk seidauk setor."""
    if driver is None:
        return False
    dep = tb_depozitu.objects.filter(driver=driver).first()
    return dep is not None and dep.bloku


def driver_bele_servisu(view_func):
    """Bloku pájina driver bainhira depozitu la iha. Uza iha leten @allowed_users(['Driver'])."""
    @wraps(view_func)
    def wrapper_func(request, *args, **kwargs):
        driver = getattr(request.user, 'driver', None)
        if driver_bloku(driver):
            return redirect('driver_bloku')
        return view_func(request, *args, **kwargs)
    return wrapper_func
