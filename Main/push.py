"""Notifikasaun telemovel (aplikasaun Flutter LIMORIDE Kliente / Driver) liuhusi Firebase Cloud Messaging (FCM).
Mosu iha ekran maske aplikasaun taka; pedidu foun toka nada 'pedidu' (kanal Android 'pedidu', som iOS pedidu.wav).
Klik notifikasaun -> aplikasaun loke iha pájina loos (dadus: tipu + pedidu_id).

Konfigurasaun (.env): FCM_PROJECT_ID no FCM_KREDENSIAL (dalan ba file service account JSON husi Firebase).
La iha konfigurasaun: notifikasaun la haruka (aplikasaun la'o nafatin, polling de'it)."""
import logging
import threading
import time
from pathlib import Path

from django.conf import settings
from django.db import transaction

log = logging.getLogger(__name__)

FCM_URL = 'https://fcm.googleapis.com/v1/projects/{}/messages:send'
ESKOPU = ['https://www.googleapis.com/auth/firebase.messaging']
_token = {'valor': None, 'hotu': 0.0}
_xave = threading.Lock()


def push_ativu():
    kredensial = getattr(settings, 'FCM_KREDENSIAL', '')
    return bool(getattr(settings, 'FCM_PROJECT_ID', '') and kredensial and Path(kredensial).exists())


def _token_google():
    """Token OAuth (minutu 60) husi service account; rai iha memória to'o besik hotu."""
    with _xave:
        if _token['valor'] and time.time() < _token['hotu'] - 120:
            return _token['valor']
        from google.auth.transport.requests import Request
        from google.oauth2 import service_account
        kred = service_account.Credentials.from_service_account_file(settings.FCM_KREDENSIAL, scopes=ESKOPU)
        kred.refresh(Request())
        _token['valor'] = kred.token
        _token['hotu'] = kred.expiry.timestamp() if kred.expiry else time.time() + 3000
        return _token['valor']


def kanal_nada(user, tag, penting):
    """Kanal notifikasaun + som tuir nada ne'ebé uza-na'in hili (hanesan pájina Nada web).
    Pedidu foun = pedidu_<nada> (toka repete); chat = chat_<nada chat>; status = status_<nada pedidu>.
    'la_iha' = la iha som (vibra de'it). Return (kanal, som) - som None = la iha som."""
    from account.models import tb_nada
    n = tb_nada.objects.filter(user=user).first()
    pedidu = n.nada_pedidu if n else 'klasiku'
    chat = n.nada_chat if n else 'sinu'
    if penting:
        return f'pedidu_{pedidu}', (None if pedidu == 'la_iha' else f'pedidu_{pedidu}')
    if tag == 'chat':
        return f'chat_{chat}', (None if chat == 'la_iha' else f'nada_{chat}')
    return f'status_{pedidu}', (None if pedidu == 'la_iha' else f'nada_{pedidu}')


def mensajem_fcm(token, titulu, teks, tag, dadus, penting, kanal=None, som=''):
    """Mensajem FCM v1. penting = pedidu foun (toka naruk, vibra, hela iha ekran).
    kanal/som husi kanal_nada (nada uza-na'in); la fó = kanal 'pedidu' / 'jeral'."""
    if kanal is None:
        kanal, som = ('pedidu', 'pedidu') if penting else ('jeral', 'default')
    notif_android = {
        'channel_id': kanal, 'tag': tag,
        'notification_priority': 'PRIORITY_MAX' if penting else 'PRIORITY_HIGH',
        'default_vibrate_timings': True, 'visibility': 'PUBLIC',
        'icon': 'ic_notifikasaun', 'color': '#1C1C5E',
    }
    if som:
        notif_android['sound'] = som
    aps = {'interruption-level': 'time-sensitive' if penting else 'active'}
    if som:
        aps['sound'] = 'default' if som == 'default' else f'{som}.wav'
    return {'message': {
        'token': token,
        'notification': {'title': titulu, 'body': teks},
        # dadus hotu tenke string (FCM)
        'data': {**{k: str(v) for k, v in (dadus or {}).items()}, 'tag': tag, 'penting': '1' if penting else '0'},
        'android': {
            'priority': 'HIGH', 'ttl': '600s' if penting else '3600s',
            'notification': notif_android,
        },
        'apns': {
            'headers': {'apns-priority': '10', 'apns-collapse-id': tag[:64]},
            'payload': {'aps': aps},
        },
    }}


def _haruka(devices, titulu, teks, tag, dadus, penting, kanal=None, som=''):
    import requests
    from account.models import tb_device
    try:
        token = _token_google()
    except Exception as e:      # kredensial sala / rede: la estraga aplikasaun
        log.warning('FCM token falla: %s', e)
        return
    url = FCM_URL.format(settings.FCM_PROJECT_ID)
    for d in devices:
        try:
            r = requests.post(url, json=mensajem_fcm(d['token'], titulu, teks, tag, dadus, penting, kanal, som),
                              headers={'Authorization': f'Bearer {token}'}, timeout=5)
        except Exception as e:
            log.warning('FCM falla: %s', e)
            continue
        if r.status_code == 200:
            continue
        # Token la validu ona (aplikasaun desinstala / token troka): hamoos
        if r.status_code == 404 or 'UNREGISTERED' in r.text or 'registration token is not a valid' in r.text:
            tb_device.objects.filter(token=d['token']).delete()
        else:
            log.warning('FCM falla (%s): %s', r.status_code, r.text[:300])


def haruka_push(user, titulu, teks, tag, dadus=None, penting=False, app=None):
    """Haruka notifikasaun ba telemovel hotu husi user (app = 'kliente' / 'driver' / None = hotu).
    dadus: ex. {'tipu': 'pedidu', 'pedidu_id': 12} -> aplikasaun loke pájina loos bainhira klik."""
    if user is None or not push_ativu():
        return
    from account.models import tb_device
    devices = tb_device.objects.filter(user=user)
    if app:
        devices = devices.filter(app=app)
    devices = list(devices.values('token'))
    if not devices:
        return
    kanal, som = kanal_nada(user, tag, penting)
    args = (devices, titulu, (teks or '')[:180], tag, dadus or {}, penting, kanal, som)
    # PythonAnywhere la hala'o thread iha web app: haruka direta depois transasaun (PUSH_THREAD=True ba server seluk)
    if getattr(settings, 'PUSH_THREAD', False):
        transaction.on_commit(lambda: threading.Thread(target=_haruka, args=args, daemon=True).start())
    else:
        transaction.on_commit(lambda: _haruka(*args))
