"""Web Push: haruka notifikasaun ba telemóvel uza-na'in (mosu iha ekran maske aplikasaun taka / haree Facebook).
Klik notifikasaun -> loke aplikasaun iha pájina loos. Haruka depois transasaun remata.
PythonAnywhere la hala'o thread iha web app: haruka direta (timeout badak). PUSH_THREAD=True ba server seluk."""
import json
import logging
import threading

from django.conf import settings
from django.db import transaction
from django.urls import get_script_prefix, reverse

log = logging.getLogger(__name__)


def push_ativu():
    return bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)


def dalan(naran, *args):
    """reverse() la ho prefix zona (ex: '/painel'): baze subskrisaun mak hatama prefix ne'ebé loos."""
    url = reverse(naran, args=args)
    prefix = get_script_prefix().rstrip('/')
    if prefix and url.startswith(prefix + '/'):
        url = url[len(prefix):]
    return url


def _haruka(subs, titulu, teks, path, tag, penting=False):
    from pywebpush import WebPushException, webpush
    from account.models import tb_push
    for s in subs:
        dadus = json.dumps({'titulu': titulu, 'teks': teks, 'url': s['baze'].rstrip('/') + path, 'tag': tag,
                            'penting': penting})
        try:
            webpush(
                subscription_info={'endpoint': s['endpoint'], 'keys': {'p256dh': s['p256dh'], 'auth': s['auth']}},
                data=dadus, vapid_private_key=settings.VAPID_PRIVATE_KEY,
                vapid_claims={'sub': f'mailto:{settings.VAPID_EMAIL}'},
                ttl=3600, headers={'Urgency': 'high'}, timeout=5)
        except WebPushException as e:
            status = getattr(e.response, 'status_code', None)
            if status in (404, 410):       # subskrisaun la ativu ona (desinstala / hamoos izin)
                tb_push.objects.filter(endpoint=s['endpoint']).delete()
            else:
                log.warning('Web push falla (%s): %s', status, e)
        except Exception as e:     # rede / servidor push: la bele estraga aplikasaun
            log.warning('Web push falla: %s', e)


def haruka_push(user, titulu, teks, path, tag, penting=False):
    """Haruka notifikasaun ba telemóvel hotu husi user. path = dalan relativu (husi dalan()).
    penting = notifikasaun hela iha ekran to'o uza-na'in klik (pedidu foun)."""
    if not push_ativu() or user is None:
        return
    from account.models import tb_push
    subs = list(tb_push.objects.filter(user=user).values('endpoint', 'p256dh', 'auth', 'baze'))
    if not subs:
        return
    teks = (teks or '')[:180]
    args = (subs, titulu, teks, path, tag, penting)
    if getattr(settings, 'PUSH_THREAD', False):
        transaction.on_commit(lambda: threading.Thread(target=_haruka, args=args, daemon=True).start())
    else:
        transaction.on_commit(lambda: _haruka(*args))
