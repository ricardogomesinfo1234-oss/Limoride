from decimal import Decimal
from functools import wraps

from django.db import transaction
from django.db.models import Q
from django.shortcuts import redirect

from .models import tb_depozitu, tb_komisaun, tb_transasaun


# Padraun bainhira Admin seidauk hatama regra iha Tarifa KM
KURANGU_PADRAUN = {'ojek': Decimal('0.25'), 'taksi': Decimal('1.00')}


def folin_kada_viajen(driver):
    """Osan aplikasaun nian kada viajen (Tarifa KM: Motor $0.25, Kareta $1.00).
    Setor = kliente hira x osan ne'e; LA sura husi tarifa ne'ebé kliente selu (tuir distánsia)."""
    konfig = tb_komisaun.objects.filter(jenis_kendaraan=driver.jenis_kendaraan).first()
    if konfig is not None:
        return konfig.folin
    return KURANGU_PADRAUN.get(driver.jenis_kendaraan, KURANGU_PADRAUN['ojek'])


def folin_kurangu(pedidu):
    """Folin ne'ebé aplikasi kurangu husi depozitu driver ba viajen ida: folin fixu tuir jenis kendaraan
    (Motor $0.25, Kareta $1.00). La depende ba km no la depende ba tarifa kliente."""
    return folin_kada_viajen(pedidu.driver)


def garante_depozitu(driver):
    """Driver foun: kria depozitu ho saldo 0 (bloku te hatama deposito)."""
    dep, _ = tb_depozitu.objects.get_or_create(driver=driver)
    return dep


@transaction.atomic
def aumenta_depozitu(driver, montante, loron_selu=None):
    """Hatama deposito ba driver ida. loron_selu = setor ba deve loron ida (Rekap). Retorna depozitu ne'ebé atualiza ona."""
    dep = tb_depozitu.objects.select_for_update().get(pk=garante_depozitu(driver).pk)
    dep.saldo = (dep.saldo or Decimal('0')) + Decimal(montante)
    dep.save(update_fields=['saldo'])
    tb_transasaun.objects.create(depozitu=dep, tipu='deposito', montante=montante, saldo_depois=dep.saldo,
                                 loron_selu=loron_selu)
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


def _sura_fali(dep, base):
    """Sura fali saldo_depois transasaun hotu (tuir data) no saldo depozitu, hahú husi base."""
    saldo = base
    for t in dep.transasaun.order_by('data', 'id'):
        saldo += t.montante
        if t.saldo_depois != saldo:
            t.saldo_depois = saldo
            t.save(update_fields=['saldo_depois'])
    dep.saldo = saldo
    dep.save(update_fields=['saldo'])
    return dep


def _base(dep):
    """Saldo molok transasaun dahuluk (normal 0)."""
    total = sum((t.montante for t in dep.transasaun.all()), Decimal('0'))
    return dep.saldo - total


@transaction.atomic
def edit_transasaun(transasaun, montante):
    """Admin edit montante transasaun ida (hatama pozitivu; tarifa/multa sai negativu). Saldo sura fali."""
    dep = tb_depozitu.objects.select_for_update().get(pk=transasaun.depozitu_id)
    base = _base(dep)
    montante = abs(Decimal(montante))
    transasaun.montante = montante if transasaun.tipu == 'deposito' else -montante
    transasaun.save(update_fields=['montante'])
    return _sura_fali(dep, base)


@transaction.atomic
def hamoos_transasaun(transasaun):
    """Admin hamoos transasaun (ex. hatama sala). Saldo sura fali."""
    dep = tb_depozitu.objects.select_for_update().get(pk=transasaun.depozitu_id)
    base = _base(dep)
    transasaun.delete()
    return _sura_fali(dep, base)


def rekap_loron(dep, loron=30):
    """Rekap kada loron (24 oras, tuir oras lokál): kliente hira (viajen remata), folin kurangu
    (tarifa + multa) no folin setor / deposito. Loron foun iha leten."""
    from datetime import timedelta
    from django.utils import timezone
    if dep is None:
        return []
    hahu = timezone.localdate() - timedelta(days=loron - 1)
    rekap = {}
    folin = folin_kada_viajen(dep.driver)
    for t in dep.transasaun.filter(Q(data__gte=timezone.now() - timedelta(days=loron + 1)) | Q(loron_selu__gte=hahu)):
        # Setor ho 'loron_selu' (butaun Selu iha rekap) tama iha loron ne'ebé nia selu, la'ós loron hatama
        data = t.loron_selu or timezone.localtime(t.data).date()
        if data < hahu:
            continue
        r = rekap.setdefault(data, {'data': data, 'kliente': 0, 'kurangu': Decimal('0'), 'setor': Decimal('0'),
                                    'tarifa': Decimal('0'), 'multa': Decimal('0')})
        if t.tipu == 'tarifa':
            r['kliente'] += 1
            r['tarifa'] += -t.montante          # ex. kliente 4 x $0.25 = $1.00
        elif t.tipu == 'multa':
            r['multa'] += -t.montante
        if t.montante < 0:
            r['kurangu'] += -t.montante
        else:
            r['setor'] += t.montante
    lista = sorted(rekap.values(), key=lambda r: r['data'], reverse=True)
    for r in lista:
        r['restu'] = r['setor'] - r['kurangu']   # pozitivu = setor liu; negativu = deve loron ne'e
        r['deve'] = -r['restu'] if r['restu'] < 0 else Decimal('0')
        r['lunas'] = r['kurangu'] > 0 and r['restu'] >= 0       # selu ona hotu: mosu $0 / Lunas (matak)
        # Fórmula: kliente x $0.25 (hatudu de'it se loos ho tarifa ne'ebé kurangu duni)
        r['formula'] = folin * r['kliente'] if folin is not None and folin * r['kliente'] == r['tarifa'] else None
    return lista


def marka_lunas(dep, transasaun):
    """Istóriku: marka transasaun ida-idak t.lunas = True bainhira loron (24 oras) ne'e selu ona hotu
    (Rekap restu >= 0). Loron lunas: tarifa/multa no saldo hatudu matak; seidauk selu: mean."""
    from django.utils import timezone
    lista = list(transasaun)
    loron_lunas = {r['data'] for r in rekap_loron(dep, loron=400) if r['restu'] >= 0} if dep else set()
    for t in lista:
        t.lunas = (t.loron_selu or timezone.localtime(t.data).date()) in loron_lunas
    return lista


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
