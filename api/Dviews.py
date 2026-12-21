"""API Driver: GPS, status, pedidu (simu / rejeita / kaer / remata / multa lunas), depozitu."""
from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from account.models import tb_log
from account.seguransa import konta_tentativa
from Main.lian import tradus
from Ojek.depozitu import driver_bloku, folin_kada_viajen, marka_lunas, rekap_loron
from Ojek.diagnostiku import hamoos_erro, tanda_dashboard
from Ojek.distansia import kalkula_distansia_km
from Ojek.forms import FotoDriverForm, StatusDriverForm
from Ojek.models import pedidu_limite_segundu, tb_depozitu, tb_mensajem, tb_pedidu
from Ojek.multa import multa_hein, selu_multa, solta_multa
from Ojek.views import _kaer, _pasa_ba_driver_seluk, _remata, liu_tempu, tanda_to_o
from .erro import erro, erro_form
from .permisaun import EhDriver
from .serializers import KoordenadaSerializer, pedidu_dict, url_foto_driver


def _pedidu_driver(request, pk):
    return get_object_or_404(tb_pedidu.objects.select_related('kliente', 'driver'), pk=pk, driver=request.user.driver)


@api_view(['POST'])
@permission_classes([EhDriver])
def lokasaun(request):
    """GPS driver (aplikasaun haruka kada segundu 5). Limite 40/minutu."""
    if konta_tentativa(f'lokasaun:{request.user.pk}', 60) > 40:
        return erro('erro_limite', 429)
    s = KoordenadaSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    driver = request.user.driver
    driver.latitude, driver.longitude = s.validated_data['lat'], s.validated_data['lng']
    driver.lokasaun_data = timezone.now()
    driver.save(update_fields=['latitude', 'longitude', 'lokasaun_data'])
    tanda_dashboard(driver.pk)
    hamoos_erro(driver.pk)
    tanda_to_o(driver)        # to'o fatin foti: kliente simu notifikasaun
    return Response({'ok': True})


@api_view(['POST'])
@permission_classes([EhDriver])
def status(request):
    """Troka status rasik: aktivu / la_aktivu / moras / halangan (moras no halangan presiza deskrisaun)."""
    driver = request.user.driver
    form = StatusDriverForm({'status': request.data.get('status', ''),
                             'deskrisaun_halangan': request.data.get('deskrisaun_halangan', '')}, instance=driver)
    if not form.is_valid():
        return erro_form(form)
    form.save()
    return Response({'ok': True, 'status': driver.status, 'mensajem': tradus('status_ok')})


@api_view(['POST'])
@permission_classes([EhDriver])
def foto(request):
    """Driver troka nia foto profile rasik (multipart: foto_driver). Limite 10 kada oras."""
    if konta_tentativa(f'driver_foto:{request.user.pk}', 3600) > 10:
        return erro('erro_limite', 429)
    form = FotoDriverForm({}, request.FILES, instance=request.user.driver)
    if not form.is_valid():
        return erro_form(form)
    driver = form.save()
    tb_log.rai(request, 'driver_foto', 'Driver troka foto profile (app)')
    return Response({'ok': True, 'foto': url_foto_driver(request, driver), 'mensajem': tradus('foto_driver_ok')})


@api_view(['GET'])
@permission_classes([EhDriver])
def pedidu(request):
    """Aplikasaun driver husu kada segundu 3: pedidu foun (pendente, toka to'o simu/rejeita, minutu 2)
    no pedidu la'o hela (simu = ba foti kliente, kaer = ba destinu)."""
    driver = request.user.driver
    tanda_dashboard(driver.pk)
    liu_tempu(request, driver.pedidu.filter(status='pendente'))
    pendente = list(driver.pedidu.filter(status='pendente').select_related('kliente', 'kliente__kliente_perfil')
                    .order_by('-id')[:5])
    aktivu = (driver.pedidu.filter(status__in=['simu', 'kaer']).select_related('kliente', 'kliente__kliente_perfil')
              .order_by('-id').first())
    lista = []
    for p in pendente:
        dadus = pedidu_dict(request, p, 'driver')
        # Distansia driver -> fatin foti kliente
        dadus['ba_kliente_km'] = (round(kalkula_distansia_km(driver.latitude, driver.longitude, p.foti_lat, p.foti_lng), 2)
                                  if driver.iha_lokasaun else None)
        lista.append(dadus)
    dep = tb_depozitu.objects.filter(driver=driver).first()
    return Response({
        'pendente': lista,
        'aktivu': pedidu_dict(request, aktivu, 'driver') if aktivu else None,
        'chat_foun': tb_mensajem.objects.filter(pedidu__driver=driver, pedidu__status__in=['simu', 'kaer'],
                                                husi='kliente', lee_ona=False).count(),
        'status': driver.status,
        'saldo': float(dep.saldo) if dep else None,
        'bloku': driver_bloku(driver),
        'modu_selu': driver.modu_selu,
        'tenke_setor': float(dep.tenke_setor) if dep else 0.0,
        'limite_segundu': pedidu_limite_segundu(),
    })


@api_view(['POST'])
@permission_classes([EhDriver])
def simu(request, pk):
    """Simu pedidu (pendente, molok minutu 2). Driver ho depozitu bloku la bele simu."""
    if driver_bloku(request.user.driver):
        return erro('api_depozitu_bloku', 403, 'bloku')
    with transaction.atomic():
        p = _pedidu_driver(request, pk)
        liu_tempu(request, [p])
        driver = p.driver
        la_o = driver.pedidu.filter(status__in=['simu', 'kaer']).exclude(pk=p.pk).exists()
        if p.status != 'pendente' or la_o:
            p.notifikasaun.update(lee_ona=True)
            return erro('la_bele_simu', 409)
        p.status = 'simu'
        p.save(update_fields=['status'])
        p.notifikasaun.update(lee_ona=True)
        driver.status = 'antar'
        driver.save(update_fields=['status'])
    return Response(pedidu_dict(request, p, 'driver'))


@api_view(['POST'])
@permission_classes([EhDriver])
def rejeita(request, pk):
    """Rejeita pedidu foun: sistema pasa ba driver besik seluk."""
    p = _pedidu_driver(request, pk)
    if p.status != 'pendente':
        return erro('la_bele_simu', 409)
    with transaction.atomic():
        p.status = 'rejeita'
        p.save(update_fields=['status'])
        p.notifikasaun.update(lee_ona=True)
        foun = _pasa_ba_driver_seluk(request, p)
        if not foun:
            solta_multa(p)
    return Response({'ok': True, 'pasa_ba': foun.driver.naran_kompletu if foun else None})


@api_view(['POST'])
@permission_classes([EhDriver])
def kaer(request, pk):
    """Pasajeiru sa'e ona (manual). Multa kansela uluk husi kliente tenke lunas uluk."""
    p = _pedidu_driver(request, pk)
    if p.status != 'simu':
        return erro('api_status_la_loos', 409)
    if multa_hein(p) > 0:
        return erro('multa_tenke_lunas', 409)
    _kaer(p)
    return Response(pedidu_dict(request, p, 'driver'))


@api_view(['POST'])
@permission_classes([EhDriver])
def remata(request, pk):
    """To'o destinu: viajen remata, kurangu aplikasi husi depozitu, driver libre fali."""
    p = _pedidu_driver(request, pk)
    if p.status != 'kaer':
        return erro('api_status_la_loos', 409)
    _remata(p)
    return Response(pedidu_dict(request, p, 'driver'))


@api_view(['POST'])
@permission_classes([EhDriver])
def multa_lunas(request, pk):
    """Driver simu ona osan multa kansela husi kliente."""
    p = _pedidu_driver(request, pk)
    if p.status not in ('simu', 'kaer'):
        return erro('api_status_la_loos', 409)
    total = selu_multa(p)
    return Response({'ok': True, 'total': float(total or 0), 'pedidu': pedidu_dict(request, p, 'driver')})


@api_view(['GET'])
@permission_classes([EhDriver])
def notifikasaun(request):
    """Notifikasaun driver 15 ikus (pedidu foun / kansela), hanesan lista iha dashboard web."""
    from django.core.paginator import Paginator
    from Ojek.views import _teks_notif
    pajina = Paginator(request.user.driver.notifikasaun.select_related('pedidu__kliente').order_by('-id'), 10)         .get_page(request.GET.get('pajina'))
    lista = pajina.object_list
    foun_total = request.user.driver.notifikasaun.filter(lee_ona=False).count()   # badge menu okos
    return Response({'pajina': pajina.number, 'total_pajina': pajina.paginator.num_pages, 'foun_total': foun_total,
                     'notifikasaun': [{
        'id': n.pk, 'teks': _teks_notif(n), 'kansela': n.kansela, 'foun': not n.lee_ona, 'pedidu': n.pedidu_id,
        'data': timezone.localtime(n.data).strftime('%d/%m/%Y %H:%M'),
    } for n in lista]})


@api_view(['GET'])
@permission_classes([EhDriver])
def depozitu(request):
    """Saldo depozitu + transasaun 30 ikus (deposito +, kurangu aplikasi -, multa -)."""
    from django.db.models import Sum
    dep = tb_depozitu.objects.filter(driver=request.user.driver).first()
    transasaun = marka_lunas(dep, dep.transasaun.order_by('-pk')[:100]) if dep else []
    viajen = tb_pedidu.objects.filter(driver=request.user.driver, status='remata')
    total = viajen.aggregate(km=Sum('distansia_total_km'), tarifa=Sum('tarifa'))
    return Response({
        'viajen_n': viajen.count(),
        'viajen_km': float(total['km'] or 0),
        'viajen_tarifa': float(total['tarifa'] or 0),
        'saldo': float(dep.saldo) if dep else None,
        'bloku': driver_bloku(request.user.driver),
        'modu_selu': request.user.driver.modu_selu,
        'folin_viajen': (lambda f: float(f) if f is not None else None)(folin_kada_viajen(request.user.driver)),
        'jenis_kendaraan': request.user.driver.get_jenis_kendaraan_display(),
        'rekap': [{
            'data': r['data'].strftime('%d/%m/%Y'), 'kliente': r['kliente'], 'kurangu': float(r['kurangu']),
            'tarifa': float(r['tarifa']), 'multa': float(r['multa']),
            'setor': float(r['setor']), 'restu': float(r['restu']), 'lunas': r['lunas'],
            'formula': float(r['formula']) if r['formula'] is not None else None,
        } for r in rekap_loron(dep)],
        'tenke_setor': float(dep.tenke_setor) if dep else 0.0,
        'transasaun': [{
            'id': t.pk, 'tipu': t.tipu, 'tipu_teks': t.get_tipu_display(), 'montante': float(t.montante),
            'saldo_depois': float(t.saldo_depois), 'pedidu': t.pedidu_id, 'lunas': t.lunas,
            'data': timezone.localtime(t.data).strftime('%d/%m/%Y %H:%M'),
        } for t in transasaun],
    })


@api_view(['GET'])
@permission_classes([EhDriver])
def mapa_hotu(request):
    """Mapa Driver (app): driver online hotu ho sira-nia fatin (hanesan pájina web Mapa Driver)."""
    from Ojek.mapa_driver import driver_online
    return Response({'driver': driver_online(request.user.driver)})
