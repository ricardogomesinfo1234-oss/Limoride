import json
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q, Subquery
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from account.decorators import allowed_users, GRUPU_INTERNU
from account.seguransa import konta_tentativa
from Main.lian import tradus
from Main.push import haruka_push
from .signals import toka_fali
from .models import *
from .forms import *
from .depozitu import driver_bele_servisu, driver_bloku, kurangu_tarifa
from .chat import CHAT_ATIVU, CHAT_LALAIS, parte_chat
from .mapa_driver import driver_online
from .multa import (aplika_multa_kansela, liga_multa, multa_ba, multa_hein, muda_multa, selu_multa, solta_multa,
                    total_deve)
from .distansia import (kalkula_distansia_km, kalkula_distansia_dalan_km, kalkula_tarifa, modelu_kareta,
                        tabela_kareta, tarifa_json, tarifa_kareta_ba)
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
    # Tarifa Kareta (Admin hatama): tuir total kadeira, depois merek / modelu, depois jerál
    for k in lista:
        k['modelu'], k['tarifa'] = tarifa_kareta_ba(k['merek'], k['kadeira'])
    return lista


def _tabela_kareta_hili(driver, numero):
    """Tabela tarifa ba kareta ne'ebé kliente hili (numero) iha driver taksi ida."""
    k = next((k for k in _karetas_driver(driver) if k['numero'] == numero), None)
    return k['tarifa'] if k else None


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
        'status_pedidu': getattr(d, 'status_pedidu', None),   # pendente / simu / kaer / None
        'warna': d.warna_mapa,
        'bele': d.bele_bokin,
        'foto': d.foto_driver.url if d.foto_driver else '',
        # Motor: foto motor rejistu (popup pontu iha mapa kliente)
        'foto_motor': d.foto_motor.url if (d.jenis_kendaraan == 'ojek' and d.foto_motor) else '',
        'jenis': d.jenis_kendaraan,
        'tipu_motor': d.tipu_motor if d.jenis_kendaraan == 'ojek' else '',
        'kategoria': d.kategoria,          # ojek_boot / ojek (motor kiik) / taksi
        # Taksi: foto no plat kada kareta, kliente hili iha mapa (naran dono la haruka)
        'kareta': [{'numero': k['numero'], 'merek': k['merek'], 'plat': k['plat'], 'foto': k['foto'],
                    'kadeira': k['kadeira'], 'tarifa': k['tarifa']}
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
    la_o = tb_pedidu.objects.filter(driver=OuterRef('pk'), status__in=PEDIDU_LA_O)
    qs = tb_driver.objects.annotate(
        ada_order=Exists(la_o),
        # Status pedidu ikus ne'ebé la'o hela (pendente / simu / kaer) ba lista status driver iha mapa kliente
        status_pedidu=Subquery(la_o.order_by('-id').values('status')[:1]),
    ).prefetch_related('kareta_tambahan')
    # ?semua=1 (mapa kliente): ojek ativu ne'ebé seidauk haruka GPS mós tama lista (lat/lng = null)
    if not request.GET.get('semua'):
        qs = qs.exclude(latitude=None).exclude(longitude=None)
    if _grupu(request.user) not in GRUPU_INTERNU:
        # Kliente: ojek ida-idak ho konta ativu (email aprova ona) tama mapa, la depende ba status.
        # Status de'it hodi deside bele bokin ka lae (haree bele_bokin) no kór pontu.
        qs = qs.filter(user__is_active=True)
    internu = _grupu(request.user) in GRUPU_INTERNU
    if internu:
        from .munisipiu_staff import filtra_driver
        qs = filtra_driver(qs.select_related('user'), request.user)   # Staff: driver munisípiu nian de'it
    lista = [_driver_json(d, diag=internu) for d in qs]
    if not internu:
        # Driver ne'ebe kliente bokin ona / antar hela: koordenada la haruka (la hatudu iha mapa), lista de'it
        for d in lista:
            if d['estadu'] == 'order':
                d['lat'] = d['lng'] = d['area'] = None
    return JsonResponse({'driver': lista})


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
        # Tarifa tuir KM (Admin hatama) ba jenis kendaraan driver ne'e
        'tarifa_json': tarifa_json(driver.kategoria),
        # Multa kansela uluk ne'ebé kliente seidauk selu (selu ba driver iha viajen tuir mai)
        'multa_deve': total_deve(request.user) if _grupu(request.user) == 'Kliente' else 0,
        'karetas': karetas,
        'kareta_hili': kareta_hili,
        # JS: folin troka tuir kareta ne'ebé kliente hili (Tarifa Kareta tuir merek)
        'tarifa_kareta_json': json.dumps({str(k['numero']): k['tarifa'] for k in karetas}),
    }
    return render(request, 'Ojek/driver_detail.html', context)


def _haruka_notifikasaun(request, pedidu):
    driver = pedidu.driver
    naran = pedidu.kliente.get_full_name() or pedidu.kliente.username
    tipu = "ba no fila" if pedidu.tipu_viajen == 'ba_fila' else "ba de'it"
    mensajem = f'Pedidu foun husi {naran} ({tipu}): {pedidu.distansia_total_km} km, ${pedidu.tarifa}'
    mensajem += f' - {pedidu.plat_hili}'
    if pedidu.destinu_deskrisaun:
        mensajem += f' - {pedidu.destinu_deskrisaun}'
    if pedidu.patokan:
        mensajem += f' - {tradus("patokan")}: {pedidu.patokan}'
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

    form = PediduForm(request.POST)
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
        km = kalkula_distansia_dalan_km(pedidu.foti_lat, pedidu.foti_lng, pedidu.destinu_lat, pedidu.destinu_lng)
        pedidu.distansia_km = round(km, 2)
        # Kareta: tarifa tuir merek / modelu kareta ne'ebé kliente hili (Tarifa Kareta)
        pedidu.distansia_total_km, pedidu.tarifa = kalkula_tarifa(
            pedidu.distansia_km, pedidu.tipu_viajen, driver.kategoria,
            tabela=_tabela_kareta_hili(driver, kareta_numero) if kareta_numero else None)
        # Driver simu ka rejeita husi notifikasaun (bunyi to'o driver responde)
        pedidu.status = 'pendente'
        pedidu.save()
        liga_multa(pedidu)        # multa kansela uluk ne'ebé seidauk selu: driver ne'e simu osan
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
    context = {
        'pedidu': pedidu,
        # Menu razaun kansela: kliente (hein/simu) ka driver (simu ona, molok ba foti)
        'razaun_kansela': RAZAUN_DRIVER if _grupu(request.user) == 'Driver' else RAZAUN_KLIENTE,
    }
    # Chat kliente-driver: kliente/driver bele haruka; Admin/Staff lee de'it
    parte = parte_chat(request.user, pedidu)
    context['parte_chat'] = parte
    # Multa: kliente nia multa uluk ne'ebé driver tenke simu; folin multa se kansela agora (depois simu)
    context['multa_hein'] = multa_hein(pedidu)
    grupu = _grupu(request.user)
    if pedidu.status == 'simu' and grupu in ('Kliente', 'Driver'):
        context['multa_kansela'] = multa_ba(pedidu.driver.jenis_kendaraan, 'driver' if grupu == 'Driver' else 'kliente')
    context['chat_lalais'] = CHAT_LALAIS.get(parte, [])
    # Pendente: driver iha minutu 2 atu simu (konta-tempu iha ekran)
    if pedidu.status == 'pendente':
        pasa = (timezone.now() - pedidu.data_pedidu).total_seconds()
        context['resta_segundu'] = max(0, int(pedidu_limite_segundu() - pasa))
    return render(request, 'Ojek/pedidu_detail.html', context)


@login_required
def pedidu_json(request, pk):
    pedidu = get_object_or_404(tb_pedidu, pk=pk)
    if not _bele_haree_pedidu(request.user, pedidu):
        return JsonResponse({'erro': 'ditolak'}, status=403)
    liu_tempu(request, [pedidu])   # driver la simu iha minutu 2: kansela no pasa ba driver besik seluk
    if pedidu.kliente_id == request.user.pk:
        toka_fali(pedidu)       # driver seidauk simu: notifikasaun driver toka fali
    d = pedidu.driver
    return JsonResponse({
        'status': pedidu.status,
        'ativu': pedidu.ativu,
        'ba': reverse('pedidu_detail', args=[pedidu.pedidu_foun_id]) if pedidu.pedidu_foun_id else None,
        'resta': (max(0, int(pedidu_limite_segundu() - (timezone.now() - pedidu.data_pedidu).total_seconds()))
                  if pedidu.status == 'pendente' else None),
        'driver': {'lat': d.latitude, 'lng': d.longitude, 'kor': d.kor, 'naran': d.naran_kompletu,
               'warna': d.warna_mapa, 'estadu': d.estadu_mapa, 'jenis': d.jenis_kendaraan},
        'foti': [pedidu.foti_lat, pedidu.foti_lng],
        'destinu': [pedidu.destinu_lat, pedidu.destinu_lng],
        'to_o': bool(pedidu.data_to_o) and pedidu.status == 'simu',
    })


# ---------- Aksi driver ----------

@login_required
@allowed_users(allowed_roles=['Driver'])
@driver_bele_servisu
def driver_dashboard(request):
    driver = request.user.driver
    # Notifikasaun: pájina rasik (menu okos 'Notifikasaun'), la iha dashboard
    context = {
        'driver': driver,
        'pedidu_ativu': driver.pedidu.filter(status__in=['pendente', 'simu', 'kaer']).select_related(
            'kliente', 'kliente__kliente_perfil').annotate(   # chat_foun = mensajem kliente seidauk lee
            chat_foun=Count('mensajem', filter=Q(mensajem__husi='kliente', mensajem__lee_ona=False)),
            # Kliente deve multa kansela uluk: driver tenke simu osan molok viajen
            iha_multa=Exists(tb_pedidu.objects.filter(multa_selu_iha=OuterRef('pk'), multa_lunas=False))),
        'razaun_kansela': RAZAUN_DRIVER,
        'multa_driver_kansela': multa_ba(driver.jenis_kendaraan, 'driver'),
    }
    return render(request, 'Ojek/driver_dashboard.html', context)


@login_required
@allowed_users(allowed_roles=['Driver'])
def driver_notifikasaun(request):
    """Notifikasaun driver (menu okos): pedidu foun / kansela, pájina ida = 10."""
    driver = request.user.driver
    notifikasaun = Paginator(driver.notifikasaun.select_related('pedidu__kliente'), 10).get_page(request.GET.get('pajina'))
    return render(request, 'Ojek/driver_notifikasaun.html', {'driver': driver, 'notifikasaun': notifikasaun})


@login_required
@allowed_users(allowed_roles=['Driver'])
@driver_bele_servisu
def driver_mapa_hotu(request):
    """Mapa Driver: driver haree driver hotu ne'ebé online agora tuir sira-nia fatin (Hotu / Motor / Kareta)."""
    return render(request, 'Ojek/driver_mapa_hotu.html', {'driver': request.user.driver})


@login_required
@allowed_users(allowed_roles=['Driver'])
def driver_mapa_hotu_json(request):
    """JSON ba Mapa Driver: driver online hotu (status Aktivu + GPS ikus liu minutu 3)."""
    return JsonResponse({'driver': driver_online(request.user.driver)})


@login_required
@allowed_users(allowed_roles=['Driver'])
@driver_bele_servisu
def driver_mapa(request):
    "Ita-nia lokasaun: mapa driver ne'ebé login ho email nia rasik, ho rota OSRM ba pedidu ativu."
    driver = request.user.driver
    context = {
        'driver': driver,
        # Aksi pedidu hotu iha mapa (Kaer, Remata, Halangan, Multa): driver la presiza ba detalle
        'razaun_kansela': RAZAUN_DRIVER,
        'multa_driver_kansela': multa_ba(driver.jenis_kendaraan, 'driver'),
    }
    return render(request, 'Ojek/driver_mapa.html', context)


@login_required
@allowed_users(allowed_roles=['Kliente'])
def pedidu_kliente_json(request):
    """Pedidu kliente nian (24 oras ikus): status atual. Layout polling no hatudu notifikasaun + bunyi bainhira
    driver simu, rejeita, kaer ka remata (haree Layout.html)."""
    sejak = timezone.now() - timedelta(days=1)
    liu_tempu(request, request.user.pedidu.filter(status='pendente'))
    pedidu = (request.user.pedidu.filter(data_pedidu__gte=sejak, pedidu_foun=None).select_related('driver')
              .annotate(chat_foun=Count('mensajem', filter=Q(mensajem__husi='driver', mensajem__lee_ona=False)))
              .order_by('-id')[:5])
    for p in pedidu:
        toka_fali(p)            # driver seidauk simu: notifikasaun driver toka fali
    return JsonResponse({'pedidu': [{
        'id': p.pk, 'status': p.status, 'driver': p.driver.naran_kompletu,
        'url': reverse('pedidu_detail', args=[p.pk]),
        # Driver kansela: razaun ba notifikasaun kliente (lian kliente nian)
        'kansela_husi': p.kansela_husi, 'razaun': p.teks_kansela,
        'chat': p.chat_foun,      # mensajem chat foun husi driver
    } for p in pedidu]})


def _teks_notif(notif):
    """Notifikasaun kansela: naran kliente + razaun tuir lian driver nian; seluk: mensajem rai ona."""
    if notif.kansela and notif.pedidu.kansela_razaun:
        kliente = notif.pedidu.kliente
        return f'{kliente.get_full_name() or kliente.username} · {notif.pedidu.teks_kansela}'
    return notif.mensajem


def _teks_ba_kliente(driver, pedidu):
    """'Ba kliente 0.8 km · ' (distansia lurus husi GPS driver ba fatin foti). Seidauk iha GPS: mamuk."""
    if driver.latitude is None or driver.longitude is None:
        return ''
    km = kalkula_distansia_km(driver.latitude, driver.longitude, pedidu.foti_lat, pedidu.foti_lng)
    return f"{tradus('ba_kliente_km')} {km:.1f} km · {tradus('viajen_km')} "


@login_required
@allowed_users(allowed_roles=['Driver'])
def driver_pedidu_json(request):
    """Dashboard driver koko mudansa pedidu/notifikasaun (la presiza muat fali pájina)."""
    driver = request.user.driver
    tanda_dashboard(driver.pk)     # sinál: dashboard loke (ba diagnóstiku GPS)
    liu_tempu(request, driver.pedidu.filter(status='pendente'))
    pendente = driver.pedidu.filter(status='pendente').select_related('kliente').order_by('-id')
    ikus = pendente.first()
    aktivu = driver.pedidu.filter(status__in=['simu', 'kaer']).order_by('-id').first()   # ba rota iha mapa driver
    # Notifikasaun pedidu foun (pendente): rota ba fatin kliente hatudu kedas, molok driver simu
    aktivu = aktivu or ikus
    notif = driver.notifikasaun.filter(lee_ona=False).order_by('-id').first()           # notifikasaun foun ba bunyi
    chat_foun = tb_mensajem.objects.filter(
        pedidu__driver=driver, pedidu__status__in=CHAT_ATIVU, husi='kliente', lee_ona=False).order_by('-pk')
    return JsonResponse({
        'n': driver.pedidu.filter(status__in=['pendente', 'simu', 'kaer']).count(),
        'baru': driver.notifikasaun.filter(lee_ona=False).count(),
        'notif': None if not notif else {'url': reverse('notifikasaun_loke', args=[notif.pk]), 'teks': _teks_notif(notif),
                                         'kansela': notif.kansela or notif.pedidu.status == 'kansela'},
        # Pedidu ne'ebé seidauk responde: dashboard hasoru bunyi (soru) to'o driver simu ka rejeita
        'pendente': pendente.count(),
        'ikus': None if not ikus else {
            'id': ikus.pk,
            'kliente': ikus.kliente.get_full_name() or ikus.kliente.username,
            'km': str(ikus.distansia_km), 'tarifa': str(ikus.tarifa),
            # Distansia driver -> kliente (foti uluk) + viajen kliente -> destinu
            'teks': _teks_ba_kliente(driver, ikus) + f'{ikus.distansia_total_km} km · ${ikus.tarifa}'
                    + (f' · {ikus.destinu_deskrisaun}' if ikus.destinu_deskrisaun else '')
                    + (f' · {tradus("patokan")}: {ikus.patokan}' if ikus.patokan else ''),
            'url': reverse('pedidu_detail', args=[ikus.pk]),
        },
        # Chat: mensajem kliente seidauk lee (pedidu sei la'o) -> bunyi + kartaun hatudu badge
        'chat': chat_foun.count(),
        'chat_url': reverse('chat_pajina', args=[chat_foun.first().pedidu_id]) if chat_foun.exists() else None,
        # Pedidu la'o (simu = ba foti kliente, kaer = ba destinu): dashboard dezeña rota OSRM iha mapa
        'aktivu': None if not aktivu else {
            'id': aktivu.pk, 'status': aktivu.status,
            'kliente': aktivu.kliente.get_full_name() or aktivu.kliente.username,
            'url': reverse('pedidu_detail', args=[aktivu.pk]),
            # Multa kansela uluk husi kliente: driver simu osan no klik Lunas molok Kaer
            'multa': str(multa_hein(aktivu)) if multa_hein(aktivu) > 0 else None,
            'foti': [aktivu.foti_lat, aktivu.foti_lng], 'destinu': [aktivu.destinu_lat, aktivu.destinu_lng],
            'destinu_naran': aktivu.destinu_deskrisaun,   # naran fatin iha leten pontu destinu
            'patokan': aktivu.patokan,
            # Chat ho kliente (butaun iha panel mapa driver): mosu depois driver simu
            'chat': reverse('chat_pajina', args=[aktivu.pk]) if aktivu.status in CHAT_ATIVU else None,
            'chat_foun': aktivu.mensajem.filter(husi='kliente', lee_ona=False).count(),
            'to_o': bool(aktivu.data_to_o) and aktivu.status == 'simu',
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
    # Status pedidu (Kaer / Remata) la muda automátiku husi GPS: driver klik butaun rasik.
    # To'o fatin foti: kliente simu notifikasaun "driver to'o ona"
    tanda_to_o(driver)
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


def tanda_to_o(driver):
    """GPS driver foun: se pedidu 'simu' no driver besik fatin foti (TO_O_METRU) -> rai data_to_o dala ida
    no haruka notifikasaun ba kliente (driver to'o ona, prontu antar ba destinu). Status la muda (Kaer manual)."""
    if driver.latitude is None or driver.longitude is None:
        return None
    for p in driver.pedidu.filter(status='simu', data_to_o=None).select_related('kliente'):
        metru = kalkula_distansia_km(driver.latitude, driver.longitude, p.foti_lat, p.foti_lng) * 1000
        if metru <= settings.TO_O_METRU:
            if tb_pedidu.objects.filter(pk=p.pk, data_to_o=None).update(data_to_o=timezone.now()):
                haruka_push(p.kliente, tradus('driver_to_o_titulu'), f'{driver.naran_kompletu}: {tradus("driver_to_o_foti")}',
                            f'pedidu-{p.pk}', {'tipu': 'pedidu', 'pedidu_id': p.pk}, app='kliente')
                return p
    return None


def _pedidu_driver(request, pk):
    return get_object_or_404(tb_pedidu, pk=pk, driver=request.user.driver)


def _fila(request, resposta):
    """Aksi husi mapa driver ('Ita nia lokalizasaun', fila=mapa): fila ba mapa, la ba detalle pedidu."""
    if request.POST.get('fila') == 'mapa':
        return redirect('driver_mapa')
    return resposta


@login_required
@allowed_users(allowed_roles=['Driver'])
@driver_bele_servisu
@require_POST
def pedidu_simu(request, pk):
    with transaction.atomic():
        pedidu = _pedidu_driver(request, pk)
        driver = pedidu.driver
        # Simu bele bainhira pedidu sei hein no driver la iha viajen seluk ne'ebé la'o
        # (la depende ba status ONLINE/OFFLINE, nune'e butaun Simu la falla no bunyi la repete)
        la_o = driver.pedidu.filter(status__in=['simu', 'kaer']).exclude(pk=pedidu.pk).exists()
        if pedidu.status != 'pendente' or la_o:
            pedidu.notifikasaun.update(lee_ona=True)     # bunyi para
            messages.error(request, 'la_bele_simu')
            return redirect('pedidu_detail', pk=pk)
        pedidu.status = 'simu'
        pedidu.save(update_fields=['status'])
        pedidu.notifikasaun.update(lee_ona=True)
        driver.status = 'antar'
        driver.save(update_fields=['status'])
    messages.success(request, 'pedidu_simu_ok')
    # Simu ona: loke mapa driver kedas -> rota no distánsia ba fatin kliente hatudu automátiku
    return redirect('driver_mapa')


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
            if not foun:
                solta_multa(pedidu)
        if foun:
            messages.success(request, f'Pedidu pasa ona ba driver seluk: {foun.driver.naran_kompletu}')
    # Driver haree detalle pedidu ne'ebé nia rejeita (husi mapa: fila ba mapa)
    return _fila(request, redirect('pedidu_detail', pk=pk))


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
        patokan=pedidu.patokan,
        tipu_viajen=pedidu.tipu_viajen, distansia_km=pedidu.distansia_km, distansia_total_km=pedidu.distansia_total_km,
        tarifa=pedidu.tarifa, status='pendente',
        kareta_numero=1 if driver.jenis_kendaraan == 'taksi' else None)
    pedidu.pedidu_foun = foun
    pedidu.save(update_fields=['pedidu_foun'])
    muda_multa(pedidu, foun)
    _haruka_notifikasaun(request, foun)
    return foun


def liu_tempu(request, pedidu_sira):
    """Pedidu pendente liu tempu simu (Admin hatama, padraun minutu 2; driver la simu): bokin kansela automatiku no sistema buka driver besik
    seluk (hanesan driver rejeita). Valia husi polling kliente no driver (la presiza cron)."""
    limite_segundu = pedidu_limite_segundu()
    limite = timezone.now() - timedelta(seconds=limite_segundu)
    for pedidu in pedidu_sira:
        if pedidu.status != 'pendente' or pedidu.data_pedidu > limite:
            continue
        with transaction.atomic():
            # Polling rua iha tempu hanesan: ida de'it mak muda (la kria pedidu foun dala rua)
            if not tb_pedidu.objects.filter(pk=pedidu.pk, status='pendente').update(status='rejeita'):
                continue
            pedidu.status = 'rejeita'
            pedidu.notifikasaun.update(lee_ona=True)
            foun = _pasa_ba_driver_seluk(request, pedidu)
            if not foun:
                solta_multa(pedidu)
        # Driver tuan: notifikasaun pedidu (toka hela) troka ho 'liu tempu'; kliente hatene pedidu ba ne'ebé
        minutu = limite_segundu // 60
        haruka_push(pedidu.driver.user, 'Pedidu liu tempu',
                    f'Ita la simu iha minutu {minutu}. Pedidu pasa ba driver seluk.', 'pedidu',
                    {'tipu': 'liu_tempu', 'pedidu_id': pedidu.pk}, app='driver')
        if foun:
            haruka_push(pedidu.kliente, 'Buka driver seluk',
                        f'Driver la simu iha minutu {minutu}. Pedidu ba {foun.driver.naran_kompletu}.',
                        f'pedidu-{foun.pk}', {'tipu': 'pedidu', 'pedidu_id': foun.pk}, app='kliente')
        else:
            haruka_push(pedidu.kliente, 'La iha driver', 'Driver la simu no agora la iha driver seluk. Koko bokin fali.',
                        f'pedidu-{pedidu.pk}', {'tipu': 'pedidu', 'pedidu_id': pedidu.pk}, app='kliente')


@login_required
@allowed_users(allowed_roles=['Driver'])
@require_POST
def pedidu_kaer(request, pk):
    pedidu = _pedidu_driver(request, pk)
    if pedidu.status == 'simu' and multa_hein(pedidu) > 0:
        # Kliente tenke selu multa kansela uluk molok viajen hahú
        messages.error(request, 'multa_tenke_lunas')
        return _fila(request, redirect('pedidu_detail', pk=pk))
    if pedidu.status == 'simu':
        _kaer(pedidu)
    return _fila(request, redirect('pedidu_detail', pk=pk))


@login_required
@allowed_users(allowed_roles=['Driver'])
@require_POST
def pedidu_remata(request, pk):
    pedidu = _pedidu_driver(request, pk)
    if pedidu.status == 'kaer':
        _remata(pedidu)
    return _fila(request, redirect('driver_dashboard'))


def _kaer(pedidu):
    """Driver foti ona kliente: viajen ba destinu hahú."""
    pedidu.status = 'kaer'
    pedidu.save(update_fields=['status'])


def _remata(pedidu):
    """Viajen remata: tarifa bazeia KM kurangu husi depozitu, driver libre fali."""
    pedidu.status = 'remata'
    pedidu.data_remata = timezone.now()
    pedidu.save(update_fields=['status', 'data_remata'])
    kurangu_tarifa(pedidu)
    _libre_driver(pedidu.driver)
    # Premiu: fitun premiu ida foin nakonu -> notifikasaun ba kliente / driver (se menu Premiu ativu)
    from .koin import avisu_pedidu
    avisu_pedidu(pedidu)


# ---------- Aksi kliente ----------

@login_required
@allowed_users(allowed_roles=['Kliente'])
@require_POST
def pedidu_kansela(request, pk):
    """Kliente kansela (hein simu ka driver simu ona): hili razaun -> notifikasaun + bunyi ba driver kedas."""
    pedidu = get_object_or_404(tb_pedidu, pk=pk, kliente=request.user)
    # Depois pasajeiru foti ona, kliente la bele kansela pedidu
    if pedidu.status not in ('pendente', 'simu'):
        return redirect('pedidu_detail', pk=pk)
    form = KanselaForm(request.POST, instance=pedidu, husi='kliente')
    if not form.is_valid():
        messages.error(request, 'kansela_hili_razaun')
        return redirect('pedidu_detail', pk=pk)
    with transaction.atomic():
        _kansela(form, 'kliente')
        naran = request.user.get_full_name() or request.user.username
        tb_notifikasaun.objects.create(
            driver=pedidu.driver, pedidu=pedidu, kansela=True,
            mensajem=f'{naran} kansela pedidu #{pedidu.pk}: {pedidu.teks_kansela}'[:200])
    messages.success(request, 'kansela_ok')
    return redirect('lista_pedidu')


@login_required
@allowed_users(allowed_roles=['Driver'])
@require_POST
def pedidu_multa_lunas(request, pk):
    """Driver simu ona osan multa kansela husi kliente: multa sai 'lunas' (lista pedidu kliente fila ba $0)."""
    pedidu = _pedidu_driver(request, pk)
    if pedidu.status in ('simu', 'kaer'):
        total = selu_multa(pedidu)
        if total:
            messages.success(request, 'multa_lunas_ok')
    return _fila(request, redirect('pedidu_detail', pk=pk))


def _kansela(form, husi):
    """Rai kansela (status, se mak kansela, razaun, deskrisaun) no libre driver.
    Kansela depois driver simu ona: multa (driver = kurangu depozitu; kliente = deve, selu iha pedidu tuir mai)."""
    status_molok = form.instance.status
    pedidu = form.save(commit=False)
    pedidu.status = 'kansela'
    pedidu.kansela_husi = husi
    pedidu.data_kansela = timezone.now()
    pedidu.save()
    pedidu.notifikasaun.filter(kansela=False).update(lee_ona=True)   # bunyi pedidu foun para
    solta_multa(pedidu)                       # multa tuan ne'ebé seidauk selu fila ba kliente
    aplika_multa_kansela(pedidu, husi, status_molok)
    _libre_driver(pedidu.driver)
    return pedidu


@login_required
@allowed_users(allowed_roles=['Driver'])
@require_POST
def pedidu_kansela_driver(request, pk):
    """Driver iha halangan (notifikasaun foun ka simu ona, molok ba foti): hili razaun -> kliente simu
    notifikasaun kedas (haree Layout.html) no bele buka ojek seluk."""
    pedidu = _pedidu_driver(request, pk)
    if pedidu.status not in ('pendente', 'simu'):
        messages.error(request, 'kansela_la_bele')
        return _fila(request, redirect('pedidu_detail', pk=pk))
    form = KanselaForm(request.POST, instance=pedidu, husi='driver')
    if not form.is_valid():
        messages.error(request, 'kansela_hili_razaun')
        return _fila(request, redirect('pedidu_detail', pk=pk))
    with transaction.atomic():
        _kansela(form, 'driver')
    messages.success(request, 'kansela_ok')
    return _fila(request, redirect('driver_dashboard'))











