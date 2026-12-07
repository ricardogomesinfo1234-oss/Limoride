"""Web Push automátiku: pedidu foun / kansela (driver), mensajem chat (kliente no driver), status pedidu (kliente)."""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from Main.push import dalan, haruka_push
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
    titulu = 'Pedidu kansela' if instance.kansela else 'Pedidu foun!'
    path = dalan('pedidu_detail', instance.pedidu_id) if instance.kansela else dalan('driver_mapa')
    haruka_push(instance.driver.user, titulu, instance.mensajem, path, 'pedidu')


@receiver(post_save, sender=tb_mensajem)
def push_chat(sender, instance, created, **kwargs):
    if not created:
        return
    pedidu = instance.pedidu
    if instance.husi == 'kliente':
        alvu, naran = pedidu.driver.user, pedidu.kliente.first_name or pedidu.kliente.username
    else:
        alvu, naran = pedidu.kliente, pedidu.driver.naran_kompletu
    teks = instance.teks or {'foto': '📷 Foto', 'audio': '🎤 Mensajem voz'}.get(instance.tipu, '...')
    haruka_push(alvu, f'Mensajem foun · {naran}', teks, dalan('chat_pajina', pedidu.pk), 'chat')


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
    haruka_push(instance.kliente, titulu, teks, dalan('pedidu_detail', instance.pk), f'pedidu-{instance.pk}')
