from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Min
from django.shortcuts import render
from django.utils import timezone

from account.decorators import GRUPU_INTERNU, allowed_users
from .models import tb_driver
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


def _relatoriu(periodu, dados, hoje, primeiru_ano):
    """Kalkulu husi dadus driver: Feto/Mane no Motor/Kareta ba periodu hili."""
    lista = _lista_periodu(periodu, hoje, primeiru_ano)
    kontu = {k: {'Feto': 0, 'Mane': 0, 'Motor': 0, 'Kareta': 0} for k, _ in lista}
    for d in dados:
        k = _bucket(d['data_registu'], periodu)
        if k not in kontu:
            continue
        kontu[k][d['sexu']] = kontu[k].get(d['sexu'], 0) + 1
        kontu[k]['Motor' if d['jenis_kendaraan'] == 'ojek' else 'Kareta'] += 1
    return lista, kontu


def _totais(kontu):
    t = {'Feto': 0, 'Mane': 0, 'Motor': 0, 'Kareta': 0}
    for c in kontu.values():
        for k in t:
            t[k] += c.get(k, 0)
    t['total'] = t['Feto'] + t['Mane']
    t['sexu_liu'] = 'Feto' if t['Feto'] > t['Mane'] else ('Mane' if t['Mane'] > t['Feto'] else 'Empata')
    t['jenis_liu'] = 'Motor' if t['Motor'] > t['Kareta'] else ('Kareta' if t['Kareta'] > t['Motor'] else 'Empata')
    return t


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def online_relatoriu(request):
    """Relatoriu registu driver: chart loron/semana/fulan/tinan, total Feto/Mane no Motor/Kareta."""
    periodu = request.GET.get('periodu', 'loron')
    if periodu not in dict(PERIODU):
        periodu = 'loron'

    hoje = timezone.localdate()
    drivers = filtra_driver(tb_driver.objects.all(), request.user)   # Staff: munisípiu nian de'it
    dados = list(drivers.values('data_registu', 'sexu', 'jenis_kendaraan'))
    primeiru = drivers.aggregate(m=Min('data_registu'))['m']
    primeiru_ano = primeiru.year if primeiru else hoje.year

    lista, kontu = _relatoriu(periodu, dados, hoje, primeiru_ano)
    grafiku = {
        'labels': [label for _, label in lista],
        'feto': [kontu[k]['Feto'] for k, _ in lista],
        'mane': [kontu[k]['Mane'] for k, _ in lista],
        'motor': [kontu[k]['Motor'] for k, _ in lista],
        'kareta': [kontu[k]['Kareta'] for k, _ in lista],
    }

    # Resumu ba periodu hotu (ba tabela)
    resumu = []
    for kodigu, naran in PERIODU:
        _, kontu_p = _relatoriu(kodigu, dados, hoje, primeiru_ano)
        resumu.append({'kodigu': kodigu, 'naran': naran, **_totais(kontu_p)})

    return render(request, 'Ojek/online_relatoriu.html', {
        'tipu': 'relatoriu',
        'periodu': periodu,
        'periodu_lista': PERIODU,
        'grafiku': grafiku,
        'resumu': resumu,
        'totais_hili': _totais(kontu),
    })
