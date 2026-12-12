"""Koin no premiu: kliente no driver hetan koin automátiku kada viajen remata (tb_koin_konfig.koin_kada_pedidu,
ex. 1.5). Admin kria premiu (naran + foto + koin presiza) ba kliente no driver. Kliente / driver husu troka ->
admin aprova (entrega) -> saldo koin fila ba 0 (hahú fali husi mamuk)."""
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone

from account.decorators import DRIVER, KLIENTE, grupu_user
from .models import tb_koin, tb_koin_istoria, tb_koin_konfig, tb_premiu, tb_troka_koin


def koin_ativu():
    return tb_koin_konfig.atual().ativu


def koin_ba(user):
    """'kliente' / 'driver' (premiu ne'ebé uza-na'in ne'e bele haree), ka None."""
    grupu = grupu_user(user)
    return {KLIENTE: 'kliente', DRIVER: 'driver'}.get(grupu)


def saldo_koin(user):
    k = tb_koin.objects.filter(user=user).first()
    return k.saldo if k else Decimal('0')


def aumenta_koin_pedidu(pedidu):
    """Viajen remata: kliente no driver hetan koin (dala ida de'it kada viajen). Menu Koin la ativu = la hetan."""
    konfig = tb_koin_konfig.atual()
    if not konfig.ativu or konfig.koin_kada_pedidu <= 0:
        return
    for user in (pedidu.kliente, pedidu.driver.user):
        if user is None:
            continue
        try:
            with transaction.atomic():
                koin, _ = tb_koin.objects.select_for_update().get_or_create(user=user)
                koin.saldo += konfig.koin_kada_pedidu
                koin.total_hetan += konfig.koin_kada_pedidu
                koin.save(update_fields=['saldo', 'total_hetan', 'data_atualiza'])
                tb_koin_istoria.objects.create(user=user, tipu='pedidu', montante=konfig.koin_kada_pedidu,
                                               saldo_depois=koin.saldo, pedidu=pedidu)
        except IntegrityError:
            pass        # viajen ne'e hetan koin ona (rollback)


def premiu_lista(user):
    """Premiu loke ba uza-na'in ne'e (kliente ka driver), husi koin ki'ik ba boot."""
    return tb_premiu.objects.filter(ba=koin_ba(user), status='loke').order_by('koin', 'id')


def troka_pendente(user):
    return tb_troka_koin.objects.filter(user=user, status='pendente').first()


def husu_troka(user, premiu):
    """Kliente / driver husu troka koin ho premiu. Retorna (troka, None) ka (None, xave_erro)."""
    if not koin_ativu():
        return None, 'koin_la_ativu'
    if premiu.status != 'loke' or premiu.ba != koin_ba(user):
        return None, 'koin_premiu_la_iha'
    with transaction.atomic():
        koin, _ = tb_koin.objects.select_for_update().get_or_create(user=user)
        if tb_troka_koin.objects.filter(user=user, status='pendente').exists():
            return None, 'koin_troka_hein'
        if koin.saldo < premiu.koin:
            return None, 'koin_la_to'
        troka = tb_troka_koin.objects.create(user=user, premiu=premiu, naran_premiu=premiu.naran, koin=koin.saldo)
    return troka, None


def aprova_troka(troka, admin):
    """Admin entrega premiu: saldo koin fila ba 0 (koin hotu uza ona ba premiu ne'e)."""
    with transaction.atomic():
        troka = tb_troka_koin.objects.select_for_update().get(pk=troka.pk)
        if troka.status != 'pendente':
            return False
        koin, _ = tb_koin.objects.select_for_update().get_or_create(user=troka.user)
        troka.koin = koin.saldo
        tb_koin_istoria.objects.create(user=troka.user, tipu='troka', montante=-koin.saldo, saldo_depois=0)
        koin.saldo = Decimal('0')
        koin.save(update_fields=['saldo', 'data_atualiza'])
        troka.status = 'aprova'
        troka.data_responde = timezone.now()
        troka.responde_husi = admin
        troka.save(update_fields=['koin', 'status', 'data_responde', 'responde_husi'])
    return True


def rejeita_troka(troka, admin):
    """Admin rejeita: koin la mudansa (kliente / driver bele husu fali)."""
    updated = tb_troka_koin.objects.filter(pk=troka.pk, status='pendente').update(
        status='rejeita', data_responde=timezone.now(), responde_husi=admin)
    return bool(updated)


def nivel_premiu(user):
    """Lista premiu ho progresu: (premiu, nivel 1..n = bintang, bele troka ona, persentu)."""
    saldo = saldo_koin(user)
    rezultadu = []
    for i, p in enumerate(premiu_lista(user), start=1):
        persentu = 100 if p.koin <= 0 else min(100, int(saldo * 100 / p.koin))
        rezultadu.append({'premiu': p, 'nivel': i, 'bele': saldo >= p.koin, 'persentu': persentu,
                          'falta': max(Decimal('0'), p.koin - saldo)})
    return rezultadu
