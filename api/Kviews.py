"""API Kliente (mapa, estimasaun, bokin) no komun (pedidu, kansela, chat, foto) ba aplikasaun Flutter."""
from datetime import timedelta

from django.db import transaction
from django.db.models import Exists, OuterRef
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from account.decorators import DRIVER, grupu_user
from Main.lian import tradus
from Ojek.chat import (CHAT_ATIVU, hamoos_chat_kada_loron, hamoos_lista, hamoos_mensajem, mensajem_ba, parte_chat)
from Ojek.chat_views import MENSAJEM_KADA_MINUTU
from Ojek.depozitu import driver_bloku
from Ojek.fatin_views import resposta_buka, resposta_naran
from Ojek.distansia import kalkula_distansia_dalan_km, kalkula_distansia_km, kalkula_tarifa
from Ojek.forms import KanselaForm, MensajemForm, PediduForm
from Ojek.models import (KANSELA_RAZAUN, PEDIDU_LA_O, RAZAUN_DRIVER, RAZAUN_KLIENTE, tb_driver, tb_mensajem,
                         tb_notifikasaun, tb_pedidu)
from Ojek.multa import liga_multa
from Ojek.views import _haruka_notifikasaun, _kansela, _karetas_driver, _tabela_kareta_hili, liu_tempu
from Ojek.signals import toka_fali
from .erro import erro, erro_form
from .permisaun import EhKliente, EhKlienteKaDriver
from .serializers import (BokinSerializer, EstimasaunSerializer, KanselaSerializer, ONLINE_SEGUNDU, driver_dict,
                          mensajem_dict, naran_user, pedidu_dict, viajen_tinan_driver)


def _driver_disponivel(jenis=None):
    """Driver ne'ebé bele bokin agora: Aktivu, GPS online (minutu 3), la iha pedidu la'o, depozitu la bloku.
    jenis = kategoria: ojek_boot (Motor Boot) / ojek (Motor Kiik) / taksi."""
    la_o = tb_pedidu.objects.filter(driver=OuterRef('pk'), status__in=PEDIDU_LA_O)
    qs = (tb_driver.objects.filter(status='aktivu', user__is_active=True,
                                   lokasaun_data__gte=timezone.now() - timedelta(seconds=ONLINE_SEGUNDU))
          .exclude(latitude=None).exclude(longitude=None)
          .annotate(ada_order=Exists(la_o)).filter(ada_order=False)
          .prefetch_related('kareta_tambahan'))
    if jenis == 'taksi':
        qs = qs.filter(jenis_kendaraan='taksi')
    elif jenis in ('ojek', 'ojek_boot'):
        qs = qs.filter(jenis_kendaraan='ojek', tipu_motor='boot' if jenis == 'ojek_boot' else 'kiik')
    return [d for d in qs if not driver_bloku(d)]


def _parte(request, pedidu):
    """'kliente' / 'driver' se pedidu ne'e nian; None = la bele haree."""
    if pedidu.kliente_id == request.user.pk:
        return 'kliente'
    if grupu_user(request.user) == DRIVER and pedidu.driver.user_id == request.user.pk:
        return 'driver'
    return None


# ---------- Kliente: mapa, estimasaun, bokin ----------

@api_view(['GET'])
@permission_classes([EhKliente])
def driver_lista(request):
    """Driver online ne'ebé bele bokin, sorta tuir distansia (?lat=&lng= pozisaun kliente, ?jenis=ojek|taksi)."""
    try:
        lat, lng = float(request.GET['lat']), float(request.GET['lng'])
    except (KeyError, ValueError):
        lat = lng = None
    jenis = request.GET.get('jenis') if request.GET.get('jenis') in ('ojek', 'ojek_boot', 'taksi') else None
    viajen = viajen_tinan_driver()
    lista = []
    for d in _driver_disponivel(jenis):
        km = kalkula_distansia_km(lat, lng, d.latitude, d.longitude) if lat is not None else None
        lista.append(driver_dict(request, d, km=km, viajen=viajen.get(d.pk, 0)))
    lista.sort(key=lambda x: (x['km'] is None, x['km'] or 0))
    return Response({'driver': lista, 'total': len(lista)})


@api_view(['GET'])
@permission_classes([EhKliente])
def fatin(request):
    """Buka fatin LIMORIDE (?q=naran): Admin hatama, koordenada loos. ?google=1: mós fatin Google."""
    return Response(resposta_buka(request, request.GET.get('q')))


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def fatin_naran(request):
    """Naran fatin husi koordenada (?lat=&lng=), Google; google_ativu = False: aplikasaun uza OpenStreetMap."""
    return Response(resposta_naran(request))


@api_view(['POST'])
@permission_classes([EhKliente])
def estimasaun(request):
    """Distansia tuir dalan (OSRM) + tarifa molok bokin (hanesan kalkulasaun bainhira bokin)."""
    s = EstimasaunSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    v = s.validated_data
    km = round(kalkula_distansia_dalan_km(v['foti_lat'], v['foti_lng'], v['destinu_lat'], v['destinu_lng']), 2)
    # Tarifa tuir kategoria driver hili (Motor Boot / Motor Kiik / Kareta), ka kategoria ne'ebé kliente hili
    driver = tb_driver.objects.filter(pk=v.get('driver')).first() if v.get('driver') else None
    tabela = None
    if driver and driver.jenis_kendaraan == 'taksi':
        tabela = _tabela_kareta_hili(driver, v.get('kareta_numero') or 1)   # tarifa tuir merek kareta
    total, tarifa = kalkula_tarifa(km, v['tipu_viajen'], driver.kategoria if driver else v['jenis'], tabela=tabela)
    return Response({'distansia_km': km, 'distansia_total_km': float(total), 'tarifa': float(tarifa),
                     'tipu_viajen': v['tipu_viajen'], 'jenis': v['jenis']})


@api_view(['POST'])
@permission_classes([EhKliente])
def bokin(request):
    """Bokin driver. 'driver' mamuk = sistema hili driver besik liu (buka otomatiku) tuir 'jenis'.
    Driver tenke simu iha minutu 2; la simu: sistema pasa ba driver besik seluk."""
    s = BokinSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    v = s.validated_data
    if request.user.pedidu.filter(status__in=PEDIDU_LA_O).exists():
        return erro('iha_pedidu_ativu', 409)
    if v.get('driver'):
        driver = tb_driver.objects.filter(pk=v['driver']).first()
        if driver is None or not driver.bele_bokin or driver_bloku(driver) or not driver.user.is_active:
            return erro('driver_la_disponivel', 409)
    else:
        kandidatu = _driver_disponivel(v['jenis'])
        if not kandidatu:
            return erro('la_iha_driver_besik', 404, 'la_iha_driver')
        driver = min(kandidatu, key=lambda d: kalkula_distansia_km(v['foti_lat'], v['foti_lng'], d.latitude, d.longitude))
    kareta_numero = None
    if driver.jenis_kendaraan == 'taksi':
        numeros = [k['numero'] for k in _karetas_driver(driver)]
        kareta_numero = v.get('kareta_numero') or 1
        if kareta_numero not in numeros:
            return erro('dadus_la_kompletu', 400)
    form = PediduForm({k: v[k] for k in ('foti_lat', 'foti_lng', 'destinu_lat', 'destinu_lng',
                                          'destinu_deskrisaun', 'patokan', 'tipu_viajen')})
    if not form.is_valid():
        return erro_form(form)
    with transaction.atomic():
        pedidu = form.save(commit=False)
        pedidu.kliente = request.user
        pedidu.driver = driver
        pedidu.kareta_numero = kareta_numero
        km = kalkula_distansia_dalan_km(pedidu.foti_lat, pedidu.foti_lng, pedidu.destinu_lat, pedidu.destinu_lng)
        pedidu.distansia_km = round(km, 2)
        pedidu.distansia_total_km, pedidu.tarifa = kalkula_tarifa(
            pedidu.distansia_km, pedidu.tipu_viajen, driver.kategoria,
            tabela=_tabela_kareta_hili(driver, kareta_numero) if kareta_numero else None)
        pedidu.status = 'pendente'
        pedidu.save()
        liga_multa(pedidu)
        _haruka_notifikasaun(request, pedidu)
    return Response(pedidu_dict(request, pedidu, 'kliente'), status=201)


# ---------- Komun: pedidu, kansela, chat ----------

@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def pedidu_lista(request):
    """Pedidu ita-nian (50 ikus): kliente = pedidu ne'ebé bokin; driver = pedidu ne'ebé simu."""
    if grupu_user(request.user) == DRIVER:
        qs, parte = tb_pedidu.objects.filter(driver=request.user.driver), 'driver'
    else:
        qs, parte = tb_pedidu.objects.filter(kliente=request.user, pedidu_foun=None), 'kliente'
    qs = qs.select_related('driver', 'kliente', 'kliente__kliente_perfil').order_by('-id')[:50]
    return Response({'pedidu': [pedidu_dict(request, p, parte) for p in qs]})


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def pedidu_detail(request, pk):
    """Status pedidu + pozisaun live driver (aplikasaun husu kada segundu 3).
    Pendente liu minutu 2: kansela automatiku, 'pedidu_foun' = pedidu ba driver besik seluk."""
    pedidu = get_object_or_404(tb_pedidu.objects.select_related('driver', 'kliente'), pk=pk)
    parte = _parte(request, pedidu)
    if not parte:
        return erro('api_la_bele', 403, 'la_bele')
    liu_tempu(request, [pedidu])
    if parte == 'kliente':
        toka_fali(pedidu)          # driver seidauk simu: notifikasaun driver toka fali
    return Response(pedidu_dict(request, pedidu, parte))


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def razaun_kansela(request):
    lista = RAZAUN_DRIVER if grupu_user(request.user) == DRIVER else RAZAUN_KLIENTE
    return Response({'razaun': [{'xave': k, 'teks': tradus(f'razaun_{k}')} for k, _ in KANSELA_RAZAUN if k in lista]})


@api_view(['POST'])
@permission_classes([EhKlienteKaDriver])
def pedidu_kansela(request, pk):
    """Kansela (kliente: hein/simu; driver: hein/simu molok foti) ho razaun. Depois simu: multa tuir regra."""
    pedidu = get_object_or_404(tb_pedidu, pk=pk)
    parte = _parte(request, pedidu)
    if not parte:
        return erro('api_la_bele', 403, 'la_bele')
    if pedidu.status not in ('pendente', 'simu'):
        return erro('kansela_la_bele', 409)
    s = KanselaSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    form = KanselaForm({'kansela_razaun': s.validated_data['razaun'],
                        'kansela_deskrisaun': s.validated_data['deskrisaun']}, instance=pedidu, husi=parte)
    if not form.is_valid():
        return erro_form(form)
    with transaction.atomic():
        _kansela(form, parte)
        if parte == 'kliente':
            tb_notifikasaun.objects.create(
                driver=pedidu.driver, pedidu=pedidu, kansela=True,
                mensajem=f'{naran_user(request.user)} kansela pedidu #{pedidu.pk}: {pedidu.teks_kansela}'[:200])
    pedidu.refresh_from_db()
    return Response(pedidu_dict(request, pedidu, parte))


@api_view(['GET', 'POST'])
@permission_classes([EhKlienteKaDriver])
def chat(request, pk):
    """GET ?depois=<id>: mensajem foun (mensajem parte seluk sai 'lee ona').
    POST: haruka teks (JSON) ka foto/voz (multipart: tipu, arkivu, duru)."""
    pedidu = get_object_or_404(tb_pedidu.objects.select_related('driver'), pk=pk)
    parte = parte_chat(request.user, pedidu)
    if not parte:
        return erro('chat_la_bele', 403)
    if request.method == 'GET':
        pedidu.mensajem.filter(lee_ona=False).exclude(husi=parte).update(lee_ona=True)
        try:
            depois = int(request.GET.get('depois') or 0)
        except ValueError:
            depois = 0
        lista = mensajem_ba(pedidu, parte).filter(pk__gt=depois).order_by('pk')[:200]
        lee = pedidu.mensajem.filter(husi=parte, lee_ona=True, hamoos_hotu=False).order_by('-pk').first()
        return Response({'mensajem': [mensajem_dict(request, m, parte) for m in lista],
                         'bele_haruka': pedidu.status in CHAT_ATIVU, 'lee_to_o': lee.pk if lee else 0,
                         **hamoos_lista(pedidu, parte)})
    if pedidu.status not in CHAT_ATIVU:
        return erro('chat_taka', 400)
    minutu = timezone.now() - timedelta(minutes=1)
    if pedidu.mensajem.filter(husi=parte, data__gte=minutu).count() >= MENSAJEM_KADA_MINUTU:
        return erro('chat_erro_barak', 429)
    dadus = {'tipu': request.data.get('tipu', 'teks'), 'teks': request.data.get('teks', ''),
             'duru': request.data.get('duru') or None}
    form = MensajemForm(dadus, request.FILES)
    if not form.is_valid():
        return erro_form(form)
    mensajem = form.save(commit=False)
    mensajem.pedidu = pedidu
    mensajem.husi = parte
    mensajem.save()
    hamoos_chat_kada_loron()
    return Response(mensajem_dict(request, mensajem, parte), status=201)


@api_view(['POST'])
@permission_classes([EhKlienteKaDriver])
def chat_hamoos(request, pk):
    """Hamoos mensajem {modu: 'hau' (ba ha'u de'it) / 'hotu' (ba ema na'in rua, mensajem rasik de'it)}."""
    mensajem = get_object_or_404(tb_mensajem.objects.select_related('pedidu__driver'), pk=pk)
    parte = parte_chat(request.user, mensajem.pedidu)
    if not parte:
        return erro('chat_la_bele', 403)
    sala = hamoos_mensajem(mensajem, parte, request.data.get('modu'))
    return erro(sala, 400) if sala else Response({'ok': True})


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def chat_arkivu(request, pk):
    """Foto/voz chat (privadu): kliente no driver pedidu ne'e de'it."""
    mensajem = get_object_or_404(tb_mensajem.objects.select_related('pedidu__driver'), pk=pk)
    if not mensajem.arkivu or not parte_chat(request.user, mensajem.pedidu):
        raise Http404
    try:
        return FileResponse(mensajem.arkivu.open('rb'))
    except FileNotFoundError:
        raise Http404


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def foto_driver(request, pk):
    """Foto driver (?kareta=N: foto kareta taksi, ?motor=1: foto motor). Dokumentu privadu (SIM, STNK) la sai iha ne'e."""
    driver = get_object_or_404(tb_driver, pk=pk)
    arkivu = driver.foto_driver
    kareta = request.GET.get('kareta')
    if request.GET.get('motor') == '1':
        arkivu = driver.foto_motor
    elif kareta:
        if kareta == '1':
            arkivu = driver.foto_kareta
        else:
            k = driver.kareta_tambahan.filter(numero=kareta).first()
            arkivu = k.foto_kareta if k else None
    if not arkivu:
        raise Http404
    try:
        resposta = FileResponse(arkivu.open('rb'))
    except FileNotFoundError:
        raise Http404
    resposta['Cache-Control'] = 'private, max-age=3600'
    return resposta
