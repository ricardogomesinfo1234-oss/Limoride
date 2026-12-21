"""Notifikasaun automátiku (FCM, aplikasaun Flutter): pedidu foun / kansela (driver), mensajem chat
(kliente no driver), status pedidu (kliente)."""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from Main.push import haruka_push
from .models import tb_mensajem, tb_notifikasaun, tb_pedidu

TEKS_STATUS = {
    'simu': ('Driver simu ona', "Driver mai foti ita agora."),
    'kaer': ('Viajen hahú', 'Ita iha dalan ba destinu.'),
    'remata': ("To'o ona", 'Viajen remata. Obrigadu uza LIMORIDE!'),
    'rejeita': ('Driver la bele', 'Pedidu ba driver seluk.'),
    'kansela': ('Pedidu kansela', 'Driver kansela pedidu.'),
}


@receiver(post_save, sender=tb_notifikasaun)
def push_driver(sender, instance, created, **kwargs):
    if not created:
        return
    if instance.kansela:
        haruka_push(instance.driver.user, 'Pedidu kansela', instance.mensajem, 'pedidu',
                    {'tipu': 'pedidu', 'pedidu_id': instance.pedidu_id}, app='driver')
        return
    push_pedidu_foun(instance.pedidu)


def push_pedidu_foun(p):
    """Driver: naran kliente + ba ne'ebé; toka nada pedidu, hela iha ekran to'o driver klik."""
    naran = p.kliente.get_full_name() or p.kliente.first_name or p.kliente.username
    ba = p.destinu_deskrisaun or f'{p.destinu_lat:.5f}, {p.destinu_lng:.5f}'
    tipu = ' (ba no fila)' if p.tipu_viajen == 'ba_fila' else ''
    teks = f'Ba: {ba}{tipu}\n{p.distansia_total_km} km · ${p.tarifa}'
    if p.patokan:
        teks += f'\n📍 {p.patokan}'
    haruka_push(p.driver.user, f'🚖 Pedidu foun · {naran}', teks, 'pedidu',
                {'tipu': 'pedidu_foun', 'pedidu_id': p.pk}, penting=True, app='driver')


# Pedidu seidauk simu: notifikasaun driver toka fali kada segundu 20 (maks dala 5, minutu 3 nia laran)
TOKA_FALI_SEGUNDU = 20
TOKA_FALI_MAKS = 5


def toka_fali(p):
    """Valia husi polling kliente (aplikasaun kliente loke, hein driver): driver seidauk simu -> push fali
    (telemóvel driver toka nada fali), nune'e driver hatene iha pedidu tama."""
    import time
    from django.core.cache import cache
    from django.utils import timezone
    if p.status != 'pendente' or (timezone.now() - p.data_pedidu).total_seconds() > 180:
        return False
    xave = f'push_toka:{p.pk}'
    agora = time.time()
    n, ikus = cache.get(xave) or (0, agora)
    if n == 0 and ikus == agora:
        cache.set(xave, (0, agora), 600)      # push dahuluk haruka ona bainhira pedidu kria
        return False
    if n >= TOKA_FALI_MAKS or agora - ikus < TOKA_FALI_SEGUNDU:
        return False
    cache.set(xave, (n + 1, agora), 600)
    push_pedidu_foun(p)
    return True


@receiver(post_save, sender=tb_mensajem)
def push_chat(sender, instance, created, **kwargs):
    if not created:
        return
    pedidu = instance.pedidu
    if instance.husi == 'kliente':
        alvu, naran, app = pedidu.driver.user, pedidu.kliente.first_name or pedidu.kliente.username, 'driver'
    else:
        alvu, naran, app = pedidu.kliente, pedidu.driver.naran_kompletu, 'kliente'
    teks = instance.teks or {'foto': '📷 Foto', 'audio': '🎤 Mensajem voz'}.get(instance.tipu, '...')
    haruka_push(alvu, f'Mensajem foun · {naran}', teks, 'chat', {'tipu': 'chat', 'pedidu_id': pedidu.pk, 'naran': naran}, app=app)


@receiver(pre_save, sender=tb_pedidu)
def _status_tuan(sender, instance, **kwargs):
    instance._status_tuan = (tb_pedidu.objects.filter(pk=instance.pk).values_list('status', flat=True).first()
                             if instance.pk else None)


@receiver(post_save, sender=tb_pedidu)
def push_kliente(sender, instance, created, **kwargs):
    tuan = getattr(instance, '_status_tuan', None)
    if created or tuan == instance.status or instance.status not in TEKS_STATUS:
        return
    if instance.status == 'kansela' and instance.kansela_husi != 'driver':
        return      # kliente kansela rasik: la presiza notifikasaun
    titulu, teks = TEKS_STATUS[instance.status]
    if instance.status in ('simu', 'kaer'):
        teks = f'{instance.driver.naran_kompletu}: {teks}'
    haruka_push(instance.kliente, titulu, teks, f'pedidu-{instance.pk}',
                {'tipu': 'pedidu', 'pedidu_id': instance.pk}, app='kliente')
