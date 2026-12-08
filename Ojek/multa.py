"""Multa kansela: kliente ka driver ne'ebé kansela pedidu DEPOIS driver simu ona (status 'simu').
- Driver kansela: multa kurangu kedas husi depozitu driver (lunas kedas).
- Kliente kansela: kliente deve multa (pedidu ne'e). Pedidu tuir mai: driver foun simu osan, klik 'Lunas',
  multa fahe rua: metade ba driver (driver rai), metade ba admin (kurangu husi depozitu / setor driver).
  Ex. multa $0.50 -> driver $0.25, admin $0.25.
"""
from decimal import Decimal

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone

from .models import tb_depozitu, tb_multa_kansela, tb_pedidu, tb_transasaun

PEDIDU_ATIVU = ('pendente', 'simu', 'kaer')


def multa_ba(jenis_kendaraan, husi):
    """Folin multa ba 'kliente' ka 'driver' tuir jenis kendaraan (Admin hatama). 0 = la iha multa."""
    konfig = tb_multa_kansela.objects.filter(jenis_kendaraan=jenis_kendaraan).first()
    if konfig is None:
        return Decimal('0')
    return konfig.multa_driver if husi == 'driver' else konfig.multa_kliente


def _kurangu_depozitu(driver, montante, pedidu):
    """Kurangu multa husi depozitu driver (rejista transasaun 'multa')."""
    if driver.modu_selu == 'setor' and montante > 0:
        tb_depozitu.objects.get_or_create(driver=driver)   # setor: multa sai deve maske seidauk iha depozitu
    dep = tb_depozitu.objects.select_for_update().filter(driver=driver).first()
    if dep is None or montante <= 0:
        return
    dep.saldo = dep.saldo - montante
    dep.save(update_fields=['saldo'])
    tb_transasaun.objects.create(depozitu=dep, tipu='multa', montante=-montante, saldo_depois=dep.saldo, pedidu=pedidu)


@transaction.atomic
def aplika_multa_kansela(pedidu, husi, status_molok):
    """Pedidu kansela ona. Multa de'it se driver simu ona (status_molok = 'simu')."""
    if status_molok != 'simu':
        return Decimal('0')
    folin = multa_ba(pedidu.driver.jenis_kendaraan, husi)
    if folin <= 0:
        return Decimal('0')
    pedidu.multa = folin
    if husi == 'driver':
        _kurangu_depozitu(pedidu.driver, folin, pedidu)
        pedidu.multa_lunas = True
        pedidu.data_lunas = timezone.now()
    pedidu.save(update_fields=['multa', 'multa_lunas', 'data_lunas'])
    return folin


def multa_kliente_deve(kliente):
    """Pedidu ne'ebé kliente kansela no seidauk selu multa."""
    return tb_pedidu.objects.filter(kliente=kliente, kansela_husi='kliente', multa__gt=0, multa_lunas=False)


def total_deve(kliente):
    return multa_kliente_deve(kliente).aggregate(t=Sum('multa'))['t'] or Decimal('0')


def liga_multa(pedidu_foun):
    """Pedidu foun: multa kliente ne'ebé seidauk selu tama ba pedidu ne'e (driver foun mak simu osan)."""
    multa_kliente_deve(pedidu_foun.kliente).filter(
        Q(multa_selu_iha=None) | ~Q(multa_selu_iha__status__in=PEDIDU_ATIVU)
    ).exclude(pk=pedidu_foun.pk).update(multa_selu_iha=pedidu_foun)


def multa_hein(pedidu):
    """Multa kliente ne'ebé driver pedidu ne'e tenke simu (seidauk lunas)."""
    return pedidu.multa_tuan.filter(multa_lunas=False).aggregate(t=Sum('multa'))['t'] or Decimal('0')


def parte_admin(total):
    """Multa kliente: metade ba admin (aplikasaun), metade driver rai. Ex. $0.50 -> admin $0.25."""
    return (Decimal(total) / 2).quantize(Decimal('0.01'))


@transaction.atomic
def selu_multa(pedidu):
    """Driver simu ona osan multa husi kliente: multa hotu sai 'lunas'.
    Driver rai metade; metade ba admin kurangu husi depozitu / setor driver ne'e."""
    hein = list(pedidu.multa_tuan.select_for_update().filter(multa_lunas=False))
    total = sum((m.multa for m in hein), Decimal('0'))
    if not hein:
        return total
    agora = timezone.now()
    for m in hein:
        m.multa_lunas = True
        m.data_lunas = agora
        m.save(update_fields=['multa_lunas', 'data_lunas'])
    _kurangu_depozitu(pedidu.driver, parte_admin(total), pedidu)
    return total


def solta_multa(pedidu):
    """Pedidu ne'e la la'o (kansela/rejeita) molok selu: multa fila ba kliente, selu iha pedidu tuir mai."""
    pedidu.multa_tuan.filter(multa_lunas=False).update(multa_selu_iha=None)


def muda_multa(pedidu, foun):
    """Rejeita -> pedidu pasa ba driver seluk: multa ne'ebé hein mós pasa ba pedidu foun."""
    pedidu.multa_tuan.filter(multa_lunas=False).update(multa_selu_iha=foun)
