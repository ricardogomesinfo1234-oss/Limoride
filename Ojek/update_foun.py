"""Update foun ba kliente / driver: kada Admin muda dadus ne'ebé sira haree (tarifa, aplikasaun, premiu...),
pájina Aplikasaun (Admin) hatudu automátiku link + mensajem atu fahe liu WhatsApp ka kopia."""
import json
from datetime import timedelta

from django.utils import timezone

from account.models import tb_log
from Main.lian import tradus
from .distansia import folin_tuir_tabela, tarifa_json
from .models import KATEGORIA_TARIFA

LORON_UPDATE = 30            # hatudu update iha loron 30 ikus de'it

# aksaun iha tb_log -> (xave titulu, ba se: kliente / driver / hotu, dalan link)
UPDATE_AKSAUN = {
    'tarifa': ('upd_tarifa', 'hotu', '/#folin'),
    'komisaun': ('upd_komisaun', 'driver', '/aplikasaun/driver/'),
    'tempu_simu': ('upd_tempu_simu', 'driver', '/aplikasaun/driver/'),
    'premiu_tambah': ('upd_premiu', 'kliente', '/koin-hau/'),
    'premiu_edit': ('upd_premiu', 'kliente', '/koin-hau/'),
    'koin_konfig': ('upd_premiu', 'kliente', '/koin-hau/'),
    'kontaktu_website': ('upd_kontaktu', 'hotu', '/#kontaktu'),
}


def rezumu_tarifa():
    """Tarifa agora (hanesan server sura): 'Motor Boot: 1 km $1.25 · 2 km $1.50 · 5 km $2.25 | ...'."""
    parte = []
    for jenis, naran in KATEGORIA_TARIFA:
        tabela = json.loads(tarifa_json(jenis))
        folin = ' · '.join(f'{km} km ${folin_tuir_tabela(km, tabela)}' for km in (1, 2, 5))
        parte.append(f'{naran}: {folin}')
    return ' | '.join(parte)


def update_foun(request, lista_aplikasaun):
    """Lista update foun (foun liu uluk), ida kada tema: {'titulu', 'ba', 'link', 'teks', 'data'}."""
    host = f'{request.scheme}://{request.get_host()}'
    hahu = timezone.now() - timedelta(days=LORON_UPDATE)
    lista, iha = [], set()
    for a in lista_aplikasaun:                     # versaun foun aplikasaun (kliente / driver)
        if a.versaun and a.iha_download and a.data >= hahu:
            teks = f"{tradus('upd_aplikasaun')} {a}{': ' + a.mensajem if a.mensajem else ''}"
            lista.append({'titulu': f"{tradus('upd_aplikasaun')} {a}", 'ba': a.app,
                          'link': f'{host}/aplikasaun/{a.app}/', 'teks': teks, 'data': a.data})
    for log in tb_log.objects.filter(aksaun__in=UPDATE_AKSAUN, data__gte=hahu).order_by('-id')[:200]:
        xave, ba, dalan = UPDATE_AKSAUN[log.aksaun]
        if xave in iha:
            continue                               # tema ida: hatudu ida ikus de'it
        iha.add(xave)
        detail = rezumu_tarifa() if log.aksaun == 'tarifa' else log.deskrisaun
        lista.append({'titulu': tradus(xave), 'ba': ba, 'link': f'{host}{dalan}',
                      'teks': f'{tradus(xave)}: {detail}' if detail else tradus(xave), 'data': log.data})
    return sorted(lista, key=lambda u: u['data'], reverse=True)
