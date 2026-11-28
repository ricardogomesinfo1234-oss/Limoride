import json
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from account.decorators import allowed_users, GRUPU_INTERNU
from account.seguransa import konta_tentativa
from .models import *
from .forms import *
from .depozitu import driver_bele_servisu, driver_bloku, kurangu_tarifa
from .distansia import kalkula_distansia_km, kalkula_tarifa
from .diagnostiku import hamoos_erro, rai_erro, tanda_dashboard, teks_diag


def _grupu(user):
    if user.is_authenticated and user.groups.exists():
        return user.groups.all()[0].name
    return None


def _karetas_driver(d):
    """Lista kareta driver taksi: kareta utama (numero 1) + kareta tambahan (2..N)."""
    if d.jenis_kendaraan != 'taksi':
        return []
    lista = [{
        'numero': 1, 'merek': d.merek_kareta, 'kadeira': d.kadeira_kareta, 'plat': d.plat_motor,
        'naran': d.naran_dono_kareta, 'foto': d.foto_kareta.url if d.foto_kareta else '',
    }]
    for k in d.kareta_tambahan.all():
        lista.append({
            'numero': k.numero, 'merek': k.merek_kareta, 'kadeira': k.kadeira, 'plat': k.plat_kareta,
            'naran': k.naran_dono, 'foto': k.foto_kareta.url if k.foto_kareta else '',
        })
    return lista


def _driver_json(d, diag=False):
    dadus = {
        'id': d.pk,
        'naran': d.naran_kompletu,
        'motor': f'{d.merek_motor} {d.naran_motor}',
        'plat': d.plat_motor,
        'hela_fatin': d.hela_fatin,
        'lat': d.latitude,
        'lng': d.longitude,
        # Seidauk iha GPS live: fatin perkiraan tuir alamat rejistu (pontu tama mapa kedas; la bele bokin)
        'area': None if d.iha_lokasaun else d.area_mapa,
        'area_naran': ', '.join(x for x in reversed(d.lokasaun_nomes) if x),
        # Segundu depois GPS ikus (null = seidauk iha). JS hatudu offline se liu minutu 3
        'umur': int((timezone.now() - d.lokasaun_data).total_seconds()) if d.lokasaun_data else None,
        'kor': d.kor,
        'status': d.status,
        'estadu': d.estadu_mapa,     # bebas (hijau) / order (kuning) / la_aktivu / moras / halangan
        'warna': d.warna_mapa,
        'bele': d.bele_bokin,
        'foto': d.foto_driver.url if d.foto_driver else '',
        'jenis': d.jenis_kendaraan,
        # Taksi: foto no plat kada kareta, kliente hili iha mapa (naran dono la haruka)
        'kareta': [{'numero': k['numero'], 'merek': k['merek'], 'plat': k['plat'], 'foto': k['foto']}
                   for k in _karetas_driver(d)],
        # Taksi: foto kareta utama ba ikon mapa (ojek motor: ikon motor)
        'foto_kareta': d.foto_kareta.url if (d.jenis_kendaraan == 'taksi' and d.foto_kareta) else '',
        'url': reverse('driver_detail', args=[d.pk]),
    }
    if diag:   # staff de'it: razaun GPS seidauk tama (haree Ojek/diagnostiku.py)
        dadus['diag'] = teks_diag(d)
    return dadus


def _libre_driver(driver):
    """Driver fila ba ativu se la iha pedidu ida ne'ebé sei la'o."""
    seidauk = driver.pedidu.filter(status__in=['simu', 'kaer']).exists()
    if driver.status == 'antar' and not seidauk:
        driver.status = 'aktivu'
        driver.save(update_fields=['status'])


def mapa_json(request):
    """Pontu koordenada ojek ba mapa. Admin haree hotu; kliente haree ojek hotu ho konta ativu (la depende ba status).
    Tenke login (fatin ojek la públiku)."""
    if not request.user.is_authenticated:
        return JsonResponse({'erro': 'tenke login'}, status=403)
    qs = tb_driver.objects.annotate(ada_order=Exists(
        tb_pedidu.objects.filter(driver=OuterRef('pk'), status__in=PEDIDU_LA_O))).prefetch_related('kareta_tambahan')
    # ?semua=1 (mapa kliente): ojek ativu ne'ebé seidauk haruka GPS mós tama lista (lat/lng = null)
    if not request.GET.get('semua'):
        qs = qs.exclude(latitude=None).exclude(longitude=None)
    if _grupu(request.user) not in GRUPU_INTERNU:
        # Kliente: ojek ida-idak ho konta ativu (email aprova ona) tama mapa, la depende ba status.
        # Status de'it hodi deside bele bokin ka lae (haree bele_bokin) no kór pontu.
        qs = qs.filter(user__is_active=True)
    internu = _grupu(request.user) in GRUPU_INTERNU
    if internu:
        qs = qs.select_related('user')
    return JsonResponse({'driver': [_driver_json(d, diag=internu) for d in qs]})


@login_required
def driver_detail(request, pk):
    driver = get_object_or_404(tb_driver, pk=pk)
    form = PediduForm(initial={'tipu_viajen': 'ba_deit'})
    karetas = _karetas_driver(driver)
    # ?kareta=N: kareta ne'ebé kliente hili iha mapa (default kareta 1)
    kareta_hili = next((k['numero'] for k in karetas if str(k['numero']) == request.GET.get('kareta')), 1)
    context = {
        'driver': driver,
        'form': form,
        'tarifa_ba_deit': settings.TARIFA_BA_DEIT_PER_KM,
        'tarifa_ba_fila': settings.TARIFA_BA_FILA_PER_KM,
        'tarifa_minimu': settings.TARIFA_MINIMU,
        'karetas': karetas,
        'kareta_hili': kareta_hili,
        # ?tipu=ba_deit (menu Bokin) / aluga (menu Aluga); mamuk = hatudu opsaun hotu
        'menu': request.GET.get('tipu') if request.GET.get('tipu') in ('ba_deit', 'aluga') else '',
        'tarifa_aluga': tb_tarifa.folin_aluga(),
    }
    return render(request, 'Ojek/driver_detail.html', context)


def _haruka_notifikasaun(request, pedidu):
    driver = pedidu.driver
    naran = pedidu.kliente.get_full_name() or pedidu.kliente.username
    if pedidu.tipu_viajen == 'aluga':
        tipu = f'aluga {pedidu.loron_aluga} loron'
        mensajem = f'Pedidu foun husi {naran} ({tipu}): ${pedidu.tarifa}'
    else:
        tipu = "ba no fila" if pedidu.tipu_viajen == 'ba_fila' else "ba de'it"
        mensajem = f'Pedidu foun husi {naran} ({tipu}): {pedidu.distansia_total_km} km, ${pedidu.tarifa}'
    mensajem += f' - {pedidu.plat_hili}'
    if pedidu.destinu_deskrisaun:
        mensajem += f' - {pedidu.destinu_deskrisaun}'
    notif = tb_notifikasaun.objects.create(driver=driver, pedidu=pedidu, mensajem=mensajem[:200])
    link = request.build_absolute_uri(reverse('notifikasaun_loke', args=[notif.pk]))
    try:
        send_mail(
            subject='LIMORIDE - Pedidu foun',
            message=f'{mensajem}\n\nloke link ne\'e atu haree pedidu no rota iha aplikasaun:\n{link}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[driver.email],
            fail_silently=True,
        )
    except Exception:
        pass
    return notif


@login_required
@allowed_users(allowed_roles=['Kliente'])
@require_POST
def bokin(request, pk):
    driver = get_object_or_404(tb_driver, pk=pk)
    if not driver.bele_bokin or driver_bloku(driver):
        messages.error(request, 'driver_la_disponivel')
        return redirect('driver_detail', pk=pk)
    if request.user.pedidu.filter(status__in=['pendente', 'simu', 'kaer']).exists():
        messages.error(request, 'iha_pedidu_ativu')
        return redirect('lista_pedidu')

    data = request.POST.copy()
    aluga = data.get('tipu_viajen') == 'aluga'
    loron = None
    if aluga:
        # Aluga: taksi de'it; presiza tarifa loron no jumlah loron (1-30); tenke hili destinu iha mapa
        folin_aluga = tb_tarifa.folin_aluga()
        if driver.jenis_kendaraan != 'taksi' or folin_aluga <= 0:
            messages.error(request, 'aluga_la_disponivel')
            return redirect('driver_detail', pk=pk)
        try:
            loron = int(data.get('loron_aluga', ''))
        except ValueError:
            loron = None
        if loron is None or not 1 <= loron <= 30:
            messages.error(request, 'dadus_la_kompletu')
            return redirect('driver_detail', pk=pk)

    form = PediduForm(data)
    if not form.is_valid():
        messages.error(request, 'dadus_la_kompletu')
        return redirect('driver_detail', pk=pk)

    kareta_numero = None
    if driver.jenis_kendaraan == 'taksi':
        # Kliente tenke hili kareta ida ne'ebé iha ona iha driver ne'e
        numeros = [k['numero'] for k in _karetas_driver(driver)]
        try:
            kareta_numero = int(request.POST.get('kareta_numero', ''))
        except ValueError:
            kareta_numero = None
        if kareta_numero not in numeros:
            messages.error(request, 'dadus_la_kompletu')
            return redirect('driver_detail', pk=pk)

    with transaction.atomic():
        pedidu = form.save(commit=False)
        pedidu.kliente = request.user
        pedidu.driver = driver
        pedidu.kareta_numero = kareta_numero
        if aluga:
            pedidu.loron_aluga = loron
            pedidu.distansia_km = 0
            pedidu.distansia_total_km = 0
            # Folin kada loron (admin determina) x loron hira
            pedidu.tarifa = (Decimal(str(folin_aluga)) * loron).quantize(Decimal('0.01'))
        else:
            km = kalkula_distansia_km(pedidu.foti_lat, pedidu.foti_lng, pedidu.destinu_lat, pedidu.destinu_lng)
            pedidu.distansia_km = round(km, 2)
            pedidu.distansia_total_km, pedidu.tarifa = kalkula_tarifa(pedidu.distansia_km, pedidu.tipu_viajen)
        # Driver simu ka rejeita husi notifikasaun (bunyi to'o driver responde)
        pedidu.status = 'pendente'
        pedidu.save()
        _haruka_notifikasaun(request, pedidu)
    messages.success(request, 'pedidu_tama')
    return redirect('pedidu_detail', pk=pedidu.pk)


def _bele_haree_pedidu(user, pedidu):
    grupu = _grupu(user)
    if grupu in GRUPU_INTERNU:
        return True
    if grupu == 'Kliente':
        return pedidu.kliente_id == user.id
    if grupu == 'Driver':
        return pedidu.driver.user_id == user.id
    return False


@login_required
def pedidu_detail(request, pk):
    pedidu = get_object_or_404(tb_pedidu, pk=pk)
    if not _bele_haree_pedidu(request.user, pedidu):
        return render(request, 'Home/404.html', status=403)
    return render(request, 'Ojek/pedidu_detail.html', {'pedidu': pedidu})


@login_required
def pedidu_json(request, pk):
    pedidu = get_object_or_404(tb_pedidu, pk=pk)
    if not _bele_haree_pedidu(request.user, pedidu):
        return JsonResponse({'erro': 'ditolak'}, status=403)
    d = pedidu.driver
    return JsonResponse({
        'status': pedidu.status,
        'ativu': pedidu.ativu,
        'ba': reverse('pedidu_detail', args=[pedidu.pedidu_foun_id]) if pedidu.pedidu_foun_id else None,
        'driver': {'lat': d.latitude, 'lng': d.longitude, 'kor': d.kor, 'naran': d.naran_kompletu,
               'warna': d.warna_mapa, 'estadu': d.estadu_mapa, 'jenis': d.jenis_kendaraan},
        'foti': [pedidu.foti_lat, pedidu.foti_lng],
        'destinu': [pedidu.destinu_lat, pedidu.destinu_lng],
    })


# ---------- Aksi driver ----------

@login_required
@allowed_users(allowed_roles=['Driver'])
@driver_bele_servisu
def driver_dashboard(request):
    driver = request.user.driver
    context = {
        'driver': driver,
        'notifikasaun': driver.notifikasaun.select_related('pedidu__kliente')[:10],
        'pedidu_ativu': driver.pedidu.filter(status__in=['pendente', 'simu', 'kaer']).select_related(
            'kliente', 'kliente__kliente_perfil'),
    }
    return render(request, 'Ojek/driver_dashboard.html', context)


@login_required
@allowed_users(allowed_roles=['Driver'])
@driver_bele_servisu
def driver_mapa(request):
    "Ita-nia lokasaun: mapa driver ne'ebé login ho email nia rasik, ho rota OSRM ba pedidu ativu."
    return render(request, 'Ojek/driver_mapa.html', {'driver': request.user.driver})


@login_required
@allowed_users(allowed_roles=['Kliente'])
def pedidu_kliente_json(request):
    """Pedidu kliente nian (24 oras ikus): status atual. Layout polling no hatudu notifikasaun + bunyi bainhira
    driver simu, rejeita, kaer ka remata (haree Layout.html)."""
    sejak = timezone.now() - timedelta(days=1)
    pedidu = request.user.pedidu.filter(data_pedidu__gte=sejak, pedidu_foun=None).select_related('driver').order_by('-id')[:5]
    return JsonResponse({'pedidu': [{
        'id': p.pk, 'status': p.status, 'driver': p.driver.naran_kompletu,
        'url': reverse('pedidu_detail', args=[p.pk]),
    } for p in pedidu]})


@login_required
@allowed_users(allowed_roles=['Driver'])
def driver_pedidu_json(request):
    """Dashboard driver koko mudansa pedidu/notifikasaun (la presiza muat fali pájina)."""
    driver = request.user.driver
    tanda_dashboard(driver.pk)     # sinál: dashboard loke (ba diagnóstiku GPS)
    pendente = driver.pedidu.filter(status='pendente').select_related('kliente').order_by('-id')
    ikus = pendente.first()
    aktivu = driver.pedidu.filter(status__in=['simu', 'kaer']).order_by('-id').first()   # ba rota iha mapa driver
    notif = driver.notifikasaun.filter(lee_ona=False).order_by('-id').first()           # notifikasaun foun ba bunyi
    return JsonResponse({
        'n': driver.pedidu.filter(status__in=['pendente', 'simu', 'kaer']).count(),
        'baru': driver.notifikasaun.filter(lee_ona=False).count(),
        'notif': None if not notif else {'url': reverse('notifikasaun_loke', args=[notif.pk]), 'teks': notif.mensajem,
                                         'kansela': notif.pedidu.status == 'kansela'},
        # Pedidu ne'ebé seidauk responde: dashboard hasoru bunyi (soru) to'o driver simu ka rejeita
        'pendente': pendente.count(),
        'ikus': None if not ikus else {
            'id': ikus.pk,
            'kliente': ikus.kliente.get_full_name() or ikus.kliente.username,
            'km': str(ikus.distansia_km), 'tarifa': str(ikus.tarifa),
            'teks': (f'Aluga {ikus.loron_aluga} loron' if ikus.tipu_viajen == 'aluga' else f'{ikus.distansia_total_km} km')
                    + f' · ${ikus.tarifa}' + (f' · {ikus.destinu_deskrisaun}' if ikus.destinu_deskrisaun else ''),
            'url': reverse('pedidu_detail', args=[ikus.pk]),
        },
        # Pedidu la'o (simu = ba foti kliente, kaer = ba destinu): dashboard dezeña rota OSRM iha mapa
        'aktivu': None if not aktivu else {
            'id': aktivu.pk, 'status': aktivu.status,
            'foti': [aktivu.foti_lat, aktivu.foti_lng], 'destinu': [aktivu.destinu_lat, aktivu.destinu_lng],
        },
    })


@login_required
@allowed_users(allowed_roles=['Driver'])
@require_POST
def driver_lokasaun(request):
    # Ojek ida-idak haruka lokasaun kada segundu 5; limite 40/minutu hodi proteje husi flood
    if konta_tentativa(f'lokasaun:{request.user.pk}', 60) > 40:
        return JsonResponse({'erro': 'barak liu'}, status=429)
    try:
        dadus = json.loads(request.body)
        lat, lng = float(dadus['lat']), float(dadus['lng'])
    except (ValueError, KeyError, TypeError):
        return JsonResponse({'erro': 'dadus la validu'}, status=400)
    if abs(lat) > 90 or abs(lng) > 180:
        return JsonResponse({'erro': 'koordenada la validu'}, status=400)
    driver = request.user.driver
    driver.latitude, driver.longitude, driver.lokasaun_data = lat, lng, timezone.now()
    driver.save(update_fields=['latitude', 'longitude', 'lokasaun_data'])
    tanda_dashboard(driver.pk)
    hamoos_erro(driver.pk)
    return JsonResponse({'ok': True})


@login_required
@allowed_users(allowed_roles=['Driver'])
@require_POST
def driver_gps_erro(request):
    "Browser driver relata GPS la bele (izin la fó, la hetan...): staff haree razaun iha mapa/lista."
    try:
        dadus = json.loads(request.body)
        kode, msg = int(dadus.get('kode', 0)), str(dadus.get('msg', ''))
    except (ValueError, TypeError, AttributeError):
        return JsonResponse({'erro': 'dadus la validu'}, status=400)
    rai_erro(request.user.driver.pk, kode, msg)
    return JsonResponse({'ok': True})


@login_required
@allowed_users(allowed_roles=['Driver'])
def notifikasaun_loke(request, pk):
    """Ojek loke mensajem -> pedidu iha aplikasaun (mapa no rota live)."""
    notif = get_object_or_404(tb_notifikasaun, pk=pk, driver=request.user.driver)
    notif.lee_ona = True
    notif.save(update_fields=['lee_ona'])
    return redirect('pedidu_detail', pk=notif.pedidu_id)


def _pedidu_driver(request, pk):
    return get_object_or_404(tb_pedidu, pk=pk, driver=request.user.driver)


@login_required
@allowed_users(allowed_roles=['Driver'])
@driver_bele_servisu
@require_POST
def pedidu_simu(request, pk):
    with transaction.atomic():
        pedidu = _pedidu_driver(request, pk)
        driver = pedidu.driver
        if pedidu.status != 'pendente' or driver.status != 'aktivu':
            messages.error(request, 'la_bele_simu')
            return redirect('driver_dashboard')
        pedidu.status = 'simu'
        pedidu.save(update_fields=['status'])
        pedidu.notifikasaun.update(lee_ona=True)
        driver.status = 'antar'
        driver.save(update_fields=['status'])
    messages.success(request, 'pedidu_simu_ok')
    return redirect('pedidu_detail', pk=pk)


@login_required
@allowed_users(allowed_roles=['Driver'])
@require_POST
def pedidu_rejeita(request, pk):
    pedidu = _pedidu_driver(request, pk)
    if pedidu.status == 'pendente':
        with transaction.atomic():
            pedidu.status = 'rejeita'
            pedidu.save(update_fields=['status'])
            pedidu.notifikasaun.update(lee_ona=True)
            foun = _pasa_ba_driver_seluk(request, pedidu)
        if foun:
            messages.success(request, f'Pedidu pasa ona ba driver seluk: {foun.driver.naran_kompletu}')
    # Driver haree detalle pedidu ne'ebé nia rejeita
    return redirect('pedidu_detail', pk=pk)


def _driver_rejeita_ona(pedidu):
    """Driver hotu ne'ebé rejeita ona pedidu ne'e (pedidu uluk sira ne'ebé pasa mai)."""
    drivers, atual = [pedidu.driver_id], pedidu
    while True:
        uluk = tb_pedidu.objects.filter(pedidu_foun=atual).first()
        if not uluk:
            return drivers
        drivers.append(uluk.driver_id)
        atual = uluk


def _pasa_ba_driver_seluk(request, pedidu):
    """Driver rejeita: buka driver seluk (jenis hanesan, disponivel, dekat liu ba fatin foti) no haruka pedidu foun."""
    kandidatu = [
        d for d in tb_driver.objects.filter(
            status='aktivu', jenis_kendaraan=pedidu.driver.jenis_kendaraan, user__is_active=True)
        .exclude(pk__in=_driver_rejeita_ona(pedidu)).exclude(latitude=None).exclude(longitude=None)
        .exclude(pedidu__status__in=PEDIDU_LA_O)
        if not driver_bloku(d)
    ]
    if not kandidatu:
        return None
    driver = min(kandidatu, key=lambda d: kalkula_distansia_km(pedidu.foti_lat, pedidu.foti_lng, d.latitude, d.longitude))
    foun = tb_pedidu.objects.create(
        kliente=pedidu.kliente, driver=driver, foti_lat=pedidu.foti_lat, foti_lng=pedidu.foti_lng,
        destinu_lat=pedidu.destinu_lat, destinu_lng=pedidu.destinu_lng, destinu_deskrisaun=pedidu.destinu_deskrisaun,
        tipu_viajen=pedidu.tipu_viajen, distansia_km=pedidu.distansia_km, distansia_total_km=pedidu.distansia_total_km,
        tarifa=pedidu.tarifa, status='pendente', loron_aluga=pedidu.loron_aluga,
        kareta_numero=1 if driver.jenis_kendaraan == 'taksi' else None)
    pedidu.pedidu_foun = foun
    pedidu.save(update_fields=['pedidu_foun'])
    _haruka_notifikasaun(request, foun)
    return foun


@login_required
@allowed_users(allowed_roles=['Driver'])
@require_POST
def pedidu_kaer(request, pk):
    pedidu = _pedidu_driver(request, pk)
    if pedidu.status == 'simu':
        pedidu.status = 'kaer'
        pedidu.save(update_fields=['status'])
    return redirect('pedidu_detail', pk=pk)


@login_required
@allowed_users(allowed_roles=['Driver'])
@require_POST
def pedidu_remata(request, pk):
    pedidu = _pedidu_driver(request, pk)
    if pedidu.status == 'kaer':
        pedidu.status = 'remata'
        pedidu.data_remata = timezone.now()
        pedidu.save(update_fields=['status', 'data_remata'])
        kurangu_tarifa(pedidu)  # tarifa bazeia KM kurangu husi depozitu
        _libre_driver(pedidu.driver)
    return redirect('driver_dashboard')


# ---------- Aksi kliente ----------

@login_required
@allowed_users(allowed_roles=['Kliente'])
@require_POST
def pedidu_kansela(request, pk):
    pedidu = get_object_or_404(tb_pedidu, pk=pk, kliente=request.user)
    # Depois pasajeiru foti ona, kliente la bele kansela pedidu
    if pedidu.status in ('pendente', 'simu'):
        pedidu.status = 'kansela'
        pedidu.save(update_fields=['status'])
        _libre_driver(pedidu.driver)
        naran = request.user.get_full_name() or request.user.username
        tb_notifikasaun.objects.create(
            driver=pedidu.driver, pedidu=pedidu, mensajem=f'{naran} kansela pedidu #{pedidu.pk}'[:200])
    return redirect('lista_pedidu')











