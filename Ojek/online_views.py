from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Min
from django.shortcuts import render
from django.utils import timezone

from account.decorators import GRUPU_INTERNU, allowed_users
from .models import tb_driver, tb_kareta_taksi, tb_transasaun
from .munisipiu_staff import filtra_driver

# Driver online = status Aktivu + GPS atualiza iha minutu 3 ikus
MINUTU_ONLINE = 3

TIPU_DASHBOARD = ('hotu', 'motor', 'kareta')
PERIODU = [('loron', 'Loron'), ('semana', 'Semana'), ('fulan', 'Fulan'), ('tinan', 'Tinan')]


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def online_dashboard(request, tipu='hotu'):
    """Driver online: submenu Hotu / Motor / Kareta."""
    if tipu not in TIPU_DASHBOARD:
        tipu = 'hotu'
    limite = timezone.now() - timedelta(minutes=MINUTU_ONLINE)
    aktivu = filtra_driver(tb_driver.objects.filter(status='aktivu'), request.user)
    online = (aktivu.filter(lokasaun_data__gte=limite)
              .select_related('municipiu', 'postu', 'suku', 'aldeia')
              .prefetch_related('kareta_tambahan')
              .order_by('-lokasaun_data'))
    motor = [d for d in online if d.jenis_kendaraan == 'ojek']
    kareta = [d for d in online if d.jenis_kendaraan == 'taksi']
    return render(request, 'Ojek/online_dashboard.html', {
        'tipu': tipu,
        'motor': motor,
        'kareta': kareta,
        'total_online': len(motor) + len(kareta),
        'total_aktivu': aktivu.count(),
        'minutu': MINUTU_ONLINE,
    })


# ---------- Relatoriu: registu driver tuir periodu ----------

def _bucket(data, periodu):
    """Chave ba periodu ida-idak (loron, semana, fulan, tinan)."""
    if periodu == 'loron':
        return data.isoformat()
    if periodu == 'semana':
        return (data - timedelta(days=data.weekday())).isoformat()
    if periodu == 'fulan':
        return data.strftime('%Y-%m')
    return str(data.year)


def _lista_periodu(periodu, hoje, primeiru_ano):
    """Lista (chave, label) ba periodu: loron 30, semana 12, fulan 12, tinan hotu."""
    if periodu == 'loron':
        return [((hoje - timedelta(days=i)).isoformat(), (hoje - timedelta(days=i)).strftime('%d/%m'))
                for i in range(29, -1, -1)]
    if periodu == 'semana':
        inicio = hoje - timedelta(days=hoje.weekday())
        semanas = [inicio - timedelta(weeks=i) for i in range(11, -1, -1)]
        return [(s.isoformat(), s.strftime('%d/%m')) for s in semanas]
    if periodu == 'fulan':
        lista, ano, mes = [], hoje.year, hoje.month
        for _ in range(12):
            lista.insert(0, (f'{ano:04d}-{mes:02d}', f'{mes:02d}/{ano}'))
            mes -= 1
            if mes == 0:
                mes, ano = 12, ano - 1
        return lista
    return [(str(a), str(a)) for a in range(primeiru_ano, hoje.year + 1)]


def _relatoriu(periodu, dados, hoje, primeiru_ano, osan=()):
    """Kalkulu husi dadus driver: Feto/Mane, Motor/Kareta, Motor Kiik/Boot, marka kareta,
    depozitu no rendimentu aplikasaun ba periodu hili."""
    lista = _lista_periodu(periodu, hoje, primeiru_ano)
    kontu = {k: {'Feto': 0, 'Mane': 0, 'Motor': 0, 'Kareta': 0, 'Kiik': 0, 'Boot': 0,
                 'depozitu': Decimal('0'), 'rendimentu': Decimal('0'), 'marka': {}} for k, _ in lista}
    for d in dados:
        k = _bucket(d['data_registu'], periodu)
        if k not in kontu:
            continue
        kontu[k][d['sexu']] = kontu[k].get(d['sexu'], 0) + 1
        if d['jenis_kendaraan'] == 'ojek':
            kontu[k]['Motor'] += 1
            kontu[k]['Boot' if d['tipu_motor'] == 'boot' else 'Kiik'] += 1
        else:
            kontu[k]['Kareta'] += 1
            for m in d.get('marka', []):
                kontu[k]['marka'][m] = kontu[k]['marka'].get(m, 0) + 1
    # Osan: depozitu (+) no rendimentu aplikasaun (komisaun viajen + multa)
    for o in osan:
        k = _bucket(o['loron'], periodu)
        if k not in kontu:
            continue
        if o['tipu'] == 'deposito':
            kontu[k]['depozitu'] += o['montante']
        else:
            kontu[k]['rendimentu'] -= o['montante']
    return lista, kontu


def _totais(kontu):
    t = {'Feto': 0, 'Mane': 0, 'Motor': 0, 'Kareta': 0, 'Kiik': 0, 'Boot': 0,
         'depozitu': Decimal('0'), 'rendimentu': Decimal('0')}
    marka = {}
    for c in kontu.values():
        for k in t:
            t[k] += c.get(k, 0)
        for m, n in c['marka'].items():
            marka[m] = marka.get(m, 0) + n
    t['total'] = t['Feto'] + t['Mane']
    t['sexu_liu'] = 'Feto' if t['Feto'] > t['Mane'] else ('Mane' if t['Mane'] > t['Feto'] else 'Empata')
    t['jenis_liu'] = 'Motor' if t['Motor'] > t['Kareta'] else ('Kareta' if t['Kareta'] > t['Motor'] else 'Empata')
    t['motor_liu'] = ('Motor Kiik' if t['Kiik'] > t['Boot']
                      else ('Motor Boot' if t['Boot'] > t['Kiik'] else 'Empata'))
    t['marka'] = sorted(marka.items(), key=lambda x: (-x[1], x[0]))
    t['marka_liu'] = t['marka'][0][0] if t['marka'] else '-'
    return t


def _naran_marka(m):
    return ' '.join((m or '').split()).title() or 'La hatene'


def _dadus_driver(drivers):
    """Dadus driver ba relatoriu; kareta: marka kareta dahuluk + kareta tambahan."""
    dados = list(drivers.values('id', 'data_registu', 'sexu', 'jenis_kendaraan', 'tipu_motor', 'merek_kareta'))
    tambahan = {}
    for driver_id, marka in tb_kareta_taksi.objects.filter(driver__in=drivers).values_list('driver_id', 'merek_kareta'):
        tambahan.setdefault(driver_id, []).append(_naran_marka(marka))
    for d in dados:
        if d['jenis_kendaraan'] != 'ojek':
            d['marka'] = [_naran_marka(d['merek_kareta'])] + tambahan.get(d['id'], [])
    return dados


def _dadus_osan(drivers):
    """Transasaun depozitu, komisaun viajen no multa husi driver sira (loron lokál)."""
    trans = tb_transasaun.objects.filter(depozitu__driver__in=drivers, tipu__in=['deposito', 'tarifa', 'multa'])
    return [{'loron': timezone.localtime(t['data']).date(), 'tipu': t['tipu'], 'montante': t['montante']}
            for t in trans.values('data', 'tipu', 'montante')]


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def online_relatoriu(request):
    """Relatoriu registu driver: chart loron/semana/fulan/tinan, total Feto/Mane no Motor/Kareta."""
    periodu = request.GET.get('periodu', 'loron')
    if periodu not in dict(PERIODU):
        periodu = 'loron'

    hoje = timezone.localdate()
    drivers = filtra_driver(tb_driver.objects.all(), request.user)   # Staff: munisípiu nian de'it
    dados = _dadus_driver(drivers)
    osan = _dadus_osan(drivers)
    primeiru = drivers.aggregate(m=Min('data_registu'))['m']
    primeiru_ano = primeiru.year if primeiru else hoje.year

    lista, kontu = _relatoriu(periodu, dados, hoje, primeiru_ano, osan)
    totais_hili = _totais(kontu)
    grafiku = {
        'labels': [label for _, label in lista],
        'feto': [kontu[k]['Feto'] for k, _ in lista],
        'mane': [kontu[k]['Mane'] for k, _ in lista],
        'motor': [kontu[k]['Motor'] for k, _ in lista],
        'kareta': [kontu[k]['Kareta'] for k, _ in lista],
        'kiik': [kontu[k]['Kiik'] for k, _ in lista],
        'boot': [kontu[k]['Boot'] for k, _ in lista],
        'depozitu': [float(kontu[k]['depozitu']) for k, _ in lista],
        'rendimentu': [float(kontu[k]['rendimentu']) for k, _ in lista],
        'marka_labels': [m for m, _ in totais_hili['marka']],
        'marka_total': [n for _, n in totais_hili['marka']],
    }

    # Resumu ba periodu hotu (ba tabela)
    resumu = []
    for kodigu, naran in PERIODU:
        _, kontu_p = _relatoriu(kodigu, dados, hoje, primeiru_ano, osan)
        resumu.append({'kodigu': kodigu, 'naran': naran, **_totais(kontu_p)})

    return render(request, 'Ojek/online_relatoriu.html', {
        'tipu': 'relatoriu',
        'periodu': periodu,
        'periodu_lista': PERIODU,
        'grafiku': grafiku,
        'resumu': resumu,
        'totais_hili': totais_hili,
    })
