"""Driver Online (Kliente): lista driver ne'ebé online agora (GPS ikus liu minutu 3) - Motor Boot, Motor Kiik no
Kareta - ho distánsia, kareta / kadeira, tarifa no butaun Bokin. Regra online hanesan mapa kliente."""
import json
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Exists, OuterRef
from django.shortcuts import render
from django.utils import timezone

from account.decorators import KLIENTE, allowed_users
from .depozitu import driver_bloku
from .distansia import folin_kada_km_tabela, tarifa_json
from .mapa_driver import ONLINE_SEGUNDU
from .models import PEDIDU_LA_O, tb_driver, tb_pedidu
from .views import _karetas_driver


def teks_tarifa(tabela):
    """'1 km $3.00 · +$3.00/km' (hanesan teksTarifa iha mapa.js)."""
    if not tabela or not tabela.get('lista'):
        return ''
    lista = tabela['lista']
    kada_km = folin_kada_km_tabela(tabela)
    if kada_km is not None:
        return f'${kada_km:.2f}/km'
    from Main.templatetags.lian_tags import distansia      # 500 m / 1.5 km
    if tabela.get('km_hahu'):
        partes = [f"{distansia(tabela['km_hahu'])} ${lista[0][1]:.2f}"]
    else:
        partes = [f'{distansia(km)} ${float(folin):.2f}' for km, folin in lista[:3]]
    if tabela.get('aumenta') and tabela.get('pasu'):
        partes.append(f"+${float(tabela['aumenta']) * tabela['pasu']:.2f}/{distansia(tabela['pasu'])}")
    elif tabela.get('aumenta'):
        partes.append(f"+${float(tabela['aumenta']):.2f}/km")
    return ' · '.join(partes)


def drivers_online():
    """Driver online agora: konta ativu + GPS ikus liu minutu 3. Ordem: bele bokin uluk, depois naran."""
    limite = timezone.now() - timedelta(seconds=ONLINE_SEGUNDU)
    la_o = tb_pedidu.objects.filter(driver=OuterRef('pk'), status__in=PEDIDU_LA_O)
    qs = (tb_driver.objects.filter(user__is_active=True, lokasaun_data__gte=limite)
          .exclude(latitude=None).exclude(longitude=None)
          .annotate(ada_order=Exists(la_o)).prefetch_related('kareta_tambahan').order_by('naran_kompletu'))
    tarifa_motor = {k: teks_tarifa(json.loads(tarifa_json(k))) for k in ('ojek', 'ojek_boot')}
    lista = []
    for d in qs:
        karetas = _karetas_driver(d)
        for k in karetas:
            k['tarifa_teks'] = teks_tarifa(k['tarifa'])
        lista.append({
            'd': d,
            'bele': d.bele_bokin and not driver_bloku(d),
            'karetas': karetas,
            'tarifa_teks': '' if karetas else tarifa_motor.get(d.kategoria, ''),
        })
    lista.sort(key=lambda x: not x['bele'])
    return lista


@login_required
@allowed_users(allowed_roles=[KLIENTE])
def driver_online_kliente(request):
    lista = drivers_online()
    return render(request, 'Ojek/driver_online_kliente.html', {
        'lista': lista,
        'total': {k: sum(1 for x in lista if x['d'].kategoria == k) for k in ('ojek_boot', 'ojek', 'taksi')},
    })
