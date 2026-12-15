"""Dashboard Owner: rezumu ohin nian iha pájina ida (driver online, viajen la'o, pedidu, kliente foun, rendimentu, rekap)."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Exists, OuterRef, Q, Sum
from django.shortcuts import render
from django.utils import timezone

from account.decorators import ADMIN, OWNER, SUPERADMIN, allowed_users
from .models import PEDIDU_LA_O, tb_driver, tb_pedidu, tb_transasaun
from .online_views import MINUTU_ONLINE
from .rankin import rankin_driver, rankin_kliente, tinan_ne

ZERU = Decimal('0.00')


def _naran_kliente(user):
    return user.first_name or user.email or user.username


@login_required
@allowed_users(allowed_roles=[OWNER, SUPERADMIN, ADMIN])
def owner_dashboard(request):
    agora = timezone.now()
    ohin = timezone.localdate()

    # Driver online: status Aktivu + GPS atualiza iha minutu 3 ikus
    online = list(tb_driver.objects.filter(status='aktivu', lokasaun_data__gte=agora - timedelta(minutes=MINUTU_ONLINE))
                  .annotate(ada_order=Exists(tb_pedidu.objects.filter(driver=OuterRef('pk'), status__in=PEDIDU_LA_O)))
                  .order_by('-lokasaun_data'))
    online_livre = [d for d in online if not d.ada_order]

    # Driver iha viajen: pedidu simu ka pasajeiru kaer ona
    viajen_lao = (tb_pedidu.objects.filter(status__in=['simu', 'kaer'])
                  .select_related('driver', 'kliente').order_by('-data_pedidu'))

    # Pedidu ohin nian
    pedidu_ohin = tb_pedidu.objects.filter(data_pedidu__date=ohin)
    konta = pedidu_ohin.aggregate(
        total=Count('id'),
        pendente=Count('id', filter=Q(status='pendente')),
        lao=Count('id', filter=Q(status__in=['simu', 'kaer'])),
        remata=Count('id', filter=Q(status='remata')),
        kansela=Count('id', filter=Q(status__in=['kansela', 'rejeita'])),
    )
    pedidu_ikus = pedidu_ohin.select_related('driver', 'kliente').order_by('-data_pedidu')[:10]

    # Kliente foun ohin
    kliente_foun = list(User.objects.filter(groups__name='Kliente', date_joined__date=ohin).order_by('-date_joined'))

    # Rendimentu ohin: tarifa viajen remata (driver) + osan aplikasaun (kurangu + multa)
    remata_ohin = tb_pedidu.objects.filter(status='remata', data_remata__date=ohin)
    total_tarifa = remata_ohin.aggregate(s=Sum('tarifa'))['s'] or ZERU
    trans_ohin = tb_transasaun.objects.filter(data__date=ohin)
    osan_app = -(trans_ohin.filter(tipu__in=['tarifa', 'multa']).aggregate(s=Sum('montante'))['s'] or ZERU)
    depozitu_ohin = trans_ohin.filter(tipu='deposito').aggregate(s=Sum('montante'))['s'] or ZERU

    # Rendimentu loron 7 ikus (grafiku badak)
    loron7 = []
    for i in range(6, -1, -1):
        loron = ohin - timedelta(days=i)
        s = tb_pedidu.objects.filter(status='remata', data_remata__date=loron).aggregate(s=Sum('tarifa'), n=Count('id'))
        loron7.append({'loron': loron, 'folin': s['s'] or ZERU, 'n': s['n']})
    maks = max((x['folin'] for x in loron7), default=ZERU) or Decimal('1')
    for x in loron7:
        x['pursentu'] = int(x['folin'] * 100 / maks)

    # Rekap di'ak liu ohin: driver ho viajen/osan barak liu, kliente bokin barak liu
    top_driver_ohin = list(remata_ohin.values('driver', 'driver__naran_kompletu', 'driver__jenis_kendaraan')
                           .annotate(n=Count('id'), folin=Sum('tarifa')).order_by('-n', '-folin')[:5])
    top_kliente_ohin = [
        {'naran': x['kliente__first_name'] or x['kliente__email'] or x['kliente__username'], 'n': x['n'], 'folin': x['folin']}
        for x in remata_ohin.values('kliente', 'kliente__first_name', 'kliente__email', 'kliente__username')
        .annotate(n=Count('id'), folin=Sum('tarifa')).order_by('-n', '-folin')[:5]]

    tinan = tinan_ne()
    context = {
        'ohin': ohin,
        'online': online,
        'online_livre': online_livre,
        'viajen_lao': viajen_lao,
        'konta': konta,
        'pedidu_ikus': pedidu_ikus,
        'kliente_foun': kliente_foun,
        'total_tarifa': total_tarifa,
        'osan_app': osan_app,
        'depozitu_ohin': depozitu_ohin,
        'loron7': loron7,
        'top_driver_ohin': top_driver_ohin,
        'top_kliente_ohin': top_kliente_ohin,
        'tinan': tinan,
        'top_driver_tinan': rankin_driver(tinan, limite=5),
        'top_kliente_tinan': [dict(r, naran=_naran_kliente(r['kliente'])) for r in rankin_kliente(tinan, limite=5)],
        'minutu': MINUTU_ONLINE,
    }
    return render(request, 'Ojek/owner_dashboard.html', context)
