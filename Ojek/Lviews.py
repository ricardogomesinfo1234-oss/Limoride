from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Q
from django.db.models.functions import TruncDay, TruncMonth, TruncWeek, TruncYear
from django.shortcuts import render, get_object_or_404
from django.utils import timezone

from account.decorators import allowed_users, GRUPU_INTERNU, GRUPU_KELOLA
from account.models import tb_notifikasaun_staff
from .diagnostiku import teks_diag
from .multa import total_deve
from .munisipiu_staff import driver_ka_404, filtra_driver
from .rankin import BINTANG_LIMITE, rankin_driver, rankin_kliente, tinan_ne
from .models import *


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def mapa_admin(request):
    return render(request, 'Ojek/mapa_admin.html', {'driver': filtra_driver(tb_driver.objects.all(), request.user)})


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def lista_driver(request):
    status = request.GET.get('status', '')
    driver = filtra_driver(tb_driver.objects.select_related('user').order_by('-id'), request.user)
    if status == 'hein_aprova':
        driver = driver.filter(user__is_active=False)
    elif status:
        driver = driver.filter(status=status)
    driver = list(driver)
    for d in driver:
        d.diag = teks_diag(d)   # razaun GPS seidauk tama mapa (mamuk = di'ak)
    context = {'driver': driver, 'status_hili': status, 'status_lista': STATUS_DRIVER}
    return render(request, 'Ojek/lista_driver.html', context)


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def driver_admin_detail(request, pk):
    """Detalle driver: dadus, pendapatan, no fatin hotu ne'ebé nia antar kliente ba."""
    driver = driver_ka_404(request.user, pk, tb_driver.objects.select_related(
        'user', 'municipiu', 'postu', 'suku', 'aldeia', 'depozitu').prefetch_related('kareta_tambahan'))
    for n in tb_notifikasaun_staff.objects.filter(jenis='driver', driver_id=driver.pk).exclude(lee_husi=request.user):
        n.lee_husi.add(request.user)   # loke detalle = notifikasaun lee ona
    remata = driver.pedidu.filter(status='remata')
    total = remata.aggregate(n=Count('id'), km=Sum('distansia_total_km'), osan=Sum('tarifa'))
    context = {
        'driver': driver,
        'total': total,
        'viajen': remata.select_related('kliente')[:50],
    }
    return render(request, 'Ojek/driver_admin_detail.html', context)


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU + ['Driver', 'Kliente'])
def lista_pedidu(request):
    grupu = request.user.groups.all()[0].name
    pedidu = tb_pedidu.objects.select_related('kliente', 'driver')
    if grupu == 'Kliente':
        pedidu = pedidu.filter(kliente=request.user)
    elif grupu == 'Driver':
        pedidu = pedidu.filter(driver__user=request.user)
    else:
        pedidu = filtra_driver(pedidu, request.user, 'driver__')   # Staff: viajen driver munisípiu nian de'it
    context = {
        'pedidu': pedidu[:1000],      # tabela: buka + paginator iha pájina (DataTables)
        'grupu': grupu,
        # Kliente: total multa kansela ne'ebé seidauk selu (selu ba driver iha viajen tuir mai)
        'multa_deve': total_deve(request.user) if grupu == 'Kliente' else 0,
    }
    return render(request, 'Ojek/lista_pedidu.html', context)


# ---------- Relatoriu pendapatan ----------

PERIODU = ('loron', 'semana', 'fulan', 'tinan', 'hotu')


def _tama_loron(d):
    return timezone.make_aware(datetime.combine(d, time.min))


def _hahu_semana(d):
    return d - timedelta(days=d.weekday())  # Segunda-feira


def _hahu_fulan(d, liu=0):
    """Loron 1 fulan ne'ebé liu fulan-<liu> husi d."""
    indeks = d.year * 12 + (d.month - 1) - liu
    return date(indeks // 12, indeks % 12 + 1, 1)


def _total(qs, hahu=None):
    if hahu is not None:
        qs = qs.filter(data_remata__gte=_tama_loron(hahu))
    agr = qs.aggregate(osan=Sum('tarifa'), km=Sum('distansia_total_km'), n=Count('id'))
    return {'osan': agr['osan'] or Decimal('0'), 'km': agr['km'] or Decimal('0'), 'n': agr['n']}


def _bucket(periodu, ohin, primeiru):
    """Lista loron hahu husi bucket (ba grafiku) + format label + Trunc."""
    if periodu == 'loron':
        hahu = ohin - timedelta(days=29)
        lista = [hahu + timedelta(days=i) for i in range(30)]
        return hahu, lista, '%d/%m', TruncDay
    if periodu == 'semana':
        hahu = _hahu_semana(ohin) - timedelta(weeks=11)
        lista = [hahu + timedelta(weeks=i) for i in range(12)]
        return hahu, lista, '%d/%m', TruncWeek
    if periodu == 'fulan':
        hahu = _hahu_fulan(ohin, 11)
        lista = [_hahu_fulan(ohin, 11 - i) for i in range(12)]
        return hahu, lista, '%m/%Y', TruncMonth
    if periodu == 'tinan':
        ano_ikus = ohin.year
        ano_dahuluk = primeiru.year if primeiru else ano_ikus
        lista = [date(a, 1, 1) for a in range(ano_dahuluk, ano_ikus + 1)]
        return None, lista, '%Y', TruncYear
    # hotu: fulan hotu husi pedidu dahuluk to'o agora (maximu 60 fulan)
    dahuluk = _hahu_fulan(primeiru or ohin)
    total_fulan = min(60, (ohin.year - dahuluk.year) * 12 + ohin.month - dahuluk.month + 1)
    lista = [_hahu_fulan(ohin, total_fulan - 1 - i) for i in range(total_fulan)]
    return None, lista, '%m/%Y', TruncMonth


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def relatoriu(request):
    """Relatoriu pendapatan. Staff: driver iha nia munisípiu de'it."""
    ohin = timezone.localdate()
    periodu = request.GET.get('periodu', 'fulan')
    if periodu not in PERIODU:
        periodu = 'fulan'
    driver_id = request.GET.get('driver', '')
    driver_bele = filtra_driver(tb_driver.objects.all(), request.user)
    driver_hili = driver_bele.filter(pk=driver_id).first() if driver_id.isdigit() else None

    remata = filtra_driver(tb_pedidu.objects.filter(status='remata', data_remata__isnull=False), request.user, 'driver__')
    if driver_hili:
        remata = remata.filter(driver=driver_hili)

    # Kartaun total: loron, semana, fulan, tinan ne'e no total hotu
    kartaun = [
        ('loron', _total(remata, ohin)),
        ('semana', _total(remata, _hahu_semana(ohin))),
        ('fulan', _total(remata, _hahu_fulan(ohin))),
        ('tinan', _total(remata, date(ohin.year, 1, 1))),
        ('hotu', _total(remata)),
    ]

    # Seri grafiku (kolunu): pendapatan ba bucket ida-idak, bucket mamuk = 0
    dahuluk = remata.order_by('data_remata').values_list('data_remata', flat=True).first()
    primeiru = timezone.localtime(dahuluk).date() if dahuluk else None
    hahu, lista_bucket, formatu, fungsaun = _bucket(periodu, ohin, primeiru)
    janela = remata.filter(data_remata__gte=_tama_loron(hahu)) if hahu else remata
    dadus = {
        (b['bucket'].date() if hasattr(b['bucket'], 'date') else b['bucket']): b
        for b in janela.annotate(bucket=fungsaun('data_remata')).order_by('bucket')
        .values('bucket').annotate(osan=Sum('tarifa'), km=Sum('distansia_total_km'), n=Count('id'))
    }
    seri = []
    for b in lista_bucket:
        linha = dadus.get(b)
        seri.append({
            'label': b.strftime(formatu),
            'osan': float(linha['osan']) if linha else 0.0,
            'km': float(linha['km']) if linha else 0.0,
            'n': linha['n'] if linha else 0,
        })

    # Pendapatan ida-idak driver iha janela hanesan
    filtru = Q(pedidu__status='remata')
    if hahu:
        filtru &= Q(pedidu__data_remata__gte=_tama_loron(hahu))
    drivers = driver_bele.annotate(
        n=Count('pedidu', filter=filtru),
        km=Sum('pedidu__distansia_total_km', filter=filtru),
        osan=Sum('pedidu__tarifa', filter=filtru),
    ).order_by('-osan', 'naran_kompletu')
    if driver_hili:
        drivers = drivers.filter(pk=driver_hili.pk)

    # Fatin destinu: kliente antar ba ne'ebé (viajen ikus iha janela)
    viajen = janela.select_related('kliente', 'driver').order_by('-data_remata')[:50]

    context = {
        'periodu': periodu,
        'periodu_lista': PERIODU,
        'driver_hili': driver_hili,
        'driver_hotu': driver_bele.order_by('naran_kompletu'),
        'kartaun': kartaun,
        'seri': seri,
        'drivers': drivers,
        'viajen': viajen,
        'grafiku': {
            'seri': seri,
            'drivers': [
                {'naran': d.naran_kompletu, 'kor': d.kor, 'osan': float(d.osan or 0),
                 'n': d.n, 'km': float(d.km or 0)}
                for d in drivers
            ],
        },
    }
    return render(request, 'Ojek/relatoriu.html', context)


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def rankin(request):
    """Rankin tinan ida: kliente ne'ebé bokin barak liu no driver ne'ebé antar barak liu (viajen remata).
    Tinan foun: hahú fali husi zero (konta tuir data_remata iha tinan ne'ebé hili)."""
    tinan_agora = tinan_ne()
    try:
        tinan = int(request.GET.get('tinan') or tinan_agora)
    except ValueError:
        tinan = tinan_agora
    dahuluk = tb_pedidu.objects.filter(status='remata', data_remata__isnull=False).order_by('data_remata').first()
    hahu = timezone.localtime(dahuluk.data_remata).year if dahuluk else tinan_agora
    return render(request, 'Ojek/rankin.html', {
        'tinan': tinan,
        'tinan_lista': list(range(tinan_agora, min(hahu, tinan_agora) - 1, -1)),
        'rankin_driver': rankin_driver(tinan),
        'rankin_kliente': rankin_kliente(tinan),
        'limite': list(zip(range(1, 6), BINTANG_LIMITE)),
    })
