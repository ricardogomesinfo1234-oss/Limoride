"""Chat kliente-driver: hamoos foto/voz tuan (testu rai nafatin)."""
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from account.decorators import grupu_user
from .models import tb_mensajem, tb_pedidu

# Chat loke de'it depois driver simu pedidu: simu (ba foti) no kaer (iha dalan) = bele haruka;
# remata = lee de'it (istóriku). Pendente (driver seidauk simu) ka rejeita = la iha chat.
CHAT_ATIVU = ('simu', 'kaer')


def chat_hatudu(pedidu):
    """Menu chat mosu? Depois driver simu ona pedidu. Kansela: de'it se iha ona mensajem (kansela depois simu)."""
    if pedidu.status in ('simu', 'kaer', 'remata'):
        return True
    return pedidu.status == 'kansela' and pedidu.mensajem.exists()

def menu_chat_hatudu(user):
    """Menu chat (ikon header + menu sidebar) mosu bainhira iha order ne'ebe driver simu ona, inklui order
    remata (istoriku chat). Seidauk order (ka order pendente de'it) = menu chat la mosu."""
    grupu = grupu_user(user)
    if grupu == 'Kliente':
        pedidu, seluk = tb_pedidu.objects.filter(kliente=user), 'driver'
    elif grupu == 'Driver':
        pedidu, seluk = tb_pedidu.objects.filter(driver__user=user), 'kliente'
    else:
        return False
    # Istoriku chat: order ne'ebe driver simu ona (simu/kaer/remata) ka kansela ne'ebe iha mensajem
    if pedidu.filter(status__in=('simu', 'kaer', 'remata')).exists():
        return True
    return tb_mensajem.objects.filter(pedidu__in=pedidu).exists()

# Mensajem lalais (xave disionáriu): driver bele haruka la presiza hakerek bainhira kondús
CHAT_LALAIS = {
    'driver': ['lalais_driver_to_o', 'lalais_driver_dalan', 'lalais_driver_hein', 'lalais_driver_iha_neebe'],
    'kliente': ['lalais_kliente_hein', 'lalais_kliente_mai', 'lalais_kliente_telefone', 'lalais_kliente_obrigadu'],
}


def parte_chat(user, pedidu):
    """Chat ba ema na'in rua de'it: kliente ne'ebé halo pedidu (pedidu.kliente_id) no driver pedidu ne'e
    (pedidu.driver.user_id), no de'it depois driver simu pedidu (chat_hatudu).
    Return 'kliente' / 'driver'; ema seluk hotu (driver/kliente seluk, Admin, Staff) ka pedidu seidauk simu = None."""
    if not user.is_authenticated or not chat_hatudu(pedidu):
        return None
    grupu = grupu_user(user)
    if grupu == 'Kliente' and pedidu.kliente_id == user.id:
        return 'kliente'
    if grupu == 'Driver' and pedidu.driver.user_id == user.id:
        return 'driver'
    return None


def hamoos_chat_tuan():
    """Hamoos file foto/voz husi pedidu ne'ebé remata ona no liu loron CHAT_LORON_RAI. Return hira mak hamoos."""
    limite = timezone.now() - timedelta(days=settings.CHAT_LORON_RAI)
    tuan = (tb_mensajem.objects.exclude(arkivu='').filter(data__lt=limite)
            .exclude(pedidu__status__in=CHAT_ATIVU))
    total = 0
    for mensajem in tuan:
        mensajem.arkivu.delete(save=False)   # hamoos file iha disku
        mensajem.arkivu = ''
        mensajem.save(update_fields=['arkivu'])
        total += 1
    return total


def hamoos_chat_kada_loron():
    """Hamoos chat tuan dala ida kada loron (bainhira ema haruka mensajem), la presiza tarefa agendada."""
    if cache.add('chat_hamoos_tuan', 1, 24 * 3600):
        hamoos_chat_tuan()
