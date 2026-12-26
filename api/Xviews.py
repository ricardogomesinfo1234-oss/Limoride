"""API tan ba aplikasaun Flutter atu hanesan web: driver hotu ho status (lista ojek, lista status, lenda),
lista chat, nada notifikasaun, disionáriu lian (Tetun / Indonesia / English / Português)."""
from datetime import timedelta

from django.db.models import Exists, F, OuterRef, Subquery
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from account.decorators import DRIVER, grupu_user
from account.models import NADA_LISTA, tb_nada
from Main.lian import DISIONARIU, LIAN_BASE, LISTA_LIAN, tradus
from Ojek.chat import mensajem_ba
from Ojek.chat_views import _pedidu_chat
from Ojek.depozitu import driver_bloku
from Ojek.distansia import kalkula_distansia_km
from Ojek.models import PEDIDU_LA_O, tb_driver, tb_mensajem, tb_pedidu
from .erro import erro
from .permisaun import EhKliente, EhKlienteKaDriver
from .serializers import ONLINE_SEGUNDU, driver_dict, url_foto_driver, viajen_tinan_driver


@api_view(['GET'])
@permission_classes([EhKliente])
def driver_hotu(request):
    """Driver hotu (konta ativu), hanesan mapa web: lista ojek + lista status + kór pontu.
    estadu: bebas / order / la_aktivu / moras / halangan; status_pedidu: pendente / simu / kaer / None.
    Driver ne'ebé iha order: koordenada la haruka (la hatudu iha mapa)."""
    try:
        lat, lng = float(request.GET['lat']), float(request.GET['lng'])
    except (KeyError, ValueError):
        lat = lng = None
    la_o = tb_pedidu.objects.filter(driver=OuterRef('pk'), status__in=PEDIDU_LA_O)
    qs = (tb_driver.objects.filter(user__is_active=True)
          .annotate(ada_order=Exists(la_o), status_pedidu=Subquery(la_o.order_by('-id').values('status')[:1]))
          .prefetch_related('kareta_tambahan'))
    viajen = viajen_tinan_driver()
    lista = []
    for d in qs:
        estadu = d.estadu_mapa
        online = bool(d.lokasaun_data and (timezone.now() - d.lokasaun_data).total_seconds() <= ONLINE_SEGUNDU)
        km = (kalkula_distansia_km(lat, lng, d.latitude, d.longitude)
              if lat is not None and d.iha_lokasaun else None)
        dadus = driver_dict(request, d, km=km, viajen=viajen.get(d.pk, 0))
        dadus.update({
            'estadu': estadu,
            'warna': d.warna_mapa,
            'status_pedidu': d.status_pedidu,
            'online': online and d.iha_lokasaun,
            # Bele bokin: Aktivu, GPS online, la iha order, depozitu la bloku (hanesan mapa web)
            'bele': d.bele_bokin and online and not driver_bloku(d),
            'hela_fatin': d.hela_fatin,
            'status_teks': tradus(f'status_{d.status}'),
        })
        if estadu == 'order':
            dadus['lat'] = dadus['lng'] = None
        lista.append(dadus)
    # Bele bokin uluk, depois besik liu
    lista.sort(key=lambda x: (not x['bele'], x['km'] is None, x['km'] or 0, x['naran']))
    return Response({'driver': lista, 'total': len(lista)})


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def chat_lista(request):
    """Lista konversa chat (pedidu ida = chat ida), foun liu iha leten (hanesan menu Chat web)."""
    pedidu, parte = _pedidu_chat(request.user)
    pedidu = pedidu.order_by(F('mensajem_ikus').desc(nulls_last=True), '-pk')[:50]
    lista = []
    for p in pedidu:
        ikus = mensajem_ba(p, parte).order_by('-pk').first()
        seluk_naran = p.driver.naran_kompletu if parte == 'kliente' else (p.kliente.get_full_name() or p.kliente.username)
        if ikus is None:
            teks = f"{tradus('pedidu')} #{p.pk} · {tradus('pedidu_' + p.status)}"
        elif ikus.hamoos_hotu:
            teks = '🚫 ' + tradus('chat_hamoos_ona')
        elif ikus.teks:
            teks = ikus.teks
        else:
            teks = ('📷 ' + tradus('chat_foto')) if ikus.tipu == 'foto' else ('🎤 ' + tradus('chat_voz'))
        lista.append({
            'pedidu': p.pk, 'naran': seluk_naran, 'teks': teks[:120],
            'ita': bool(ikus and ikus.husi == parte),
            'ora': timezone.localtime(ikus.data if ikus else p.data_pedidu).strftime('%d/%m %H:%M'),
            'foun': p.chat_foun, 'status': p.status,
            'foto': url_foto_driver(request, p.driver) if parte == 'kliente' else '',
        })
    return Response({'chat': lista})


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def chat_foun(request):
    """Ikon chat iha header: total mensajem seidauk lee + menu chat hatudu ka lae."""
    from Ojek.chat import menu_chat_hatudu
    pedidu, parte = _pedidu_chat(request.user)
    seluk = 'driver' if parte == 'kliente' else 'kliente'
    foun = tb_mensajem.objects.filter(pedidu__in=pedidu.values('pk'), husi=seluk, lee_ona=False)
    m = foun.select_related('pedidu__driver', 'pedidu__kliente').order_by('-pk').first()
    ikus = None
    if m:       # aplikasaun loke hela: avizu iha leten (ekran) ho naran no testu; klik = loke chat
        p = m.pedidu
        naran = p.driver.naran_kompletu if parte == 'kliente' else (p.kliente.get_full_name() or p.kliente.username)
        teks = m.teks or ('📷 ' + tradus('chat_foto') if m.tipu == 'foto' else '🎤 ' + tradus('chat_voz'))
        ikus = {'id': m.pk, 'pedidu': p.pk, 'naran': naran, 'teks': teks[:120]}
    return Response({'n': foun.count(), 'ikus': ikus, 'hatudu': menu_chat_hatudu(request.user)})


@api_view(['GET', 'POST'])
@permission_classes([EhKlienteKaDriver])
def nada(request):
    """Nada notifikasaun (hanesan pájina Nada web): pedidu / status no chat. POST {nada_pedidu, nada_chat}."""
    rai, _ = tb_nada.objects.get_or_create(user=request.user)
    valor = [v for v, _ in NADA_LISTA]
    if request.method == 'POST':
        for kampu in ('nada_pedidu', 'nada_chat'):
            v = request.data.get(kampu)
            if v is not None:
                if v not in valor:
                    return erro('nada_erro', 400)
                setattr(rai, kampu, v)
        rai.save()
    return Response({
        'nada_pedidu': rai.nada_pedidu, 'nada_chat': rai.nada_chat,
        'opsaun': [{'valor': v, 'teks': tradus(f'nada_{v}') if f'nada_{v}' in DISIONARIU else n} for v, n in NADA_LISTA],
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def lian(request):
    """Disionáriu lian hotu (hanesan web): ?kodigu=tet|id|en|pt -> {xave: testu}. Aplikasaun rai iha telemovel."""
    kodigu = request.GET.get('kodigu', LIAN_BASE)
    kodigus = [k for k, _ in LISTA_LIAN]
    if kodigu not in kodigus:
        kodigu = LIAN_BASE
    resposta = Response({
        'kodigu': kodigu,
        'lista': [{'kodigu': k, 'naran': n} for k, n in LISTA_LIAN],
        'teks': {xave: (linha.get(kodigu) or linha[LIAN_BASE]) for xave, linha in DISIONARIU.items()},
    })
    resposta['Cache-Control'] = 'public, max-age=3600'
    return resposta


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def tarifa(request):
    """Tabela tarifa KM (Admin hatama) ba motor no kareta: aplikasaun hatudu folin iha kartaun kareta
    hanesan web (teksTarifa) no kalkula lalais molok estimasaun server."""
    import json
    from Ojek.distansia import tarifa_json
    return Response({'ojek': json.loads(tarifa_json('ojek')), 'ojek_boot': json.loads(tarifa_json('ojek_boot')),
                     'taksi': json.loads(tarifa_json('taksi'))})


@api_view(['GET'])
@permission_classes([AllowAny])
def peta(request):
    """Peta Google (satelite / mapa foun liu) ba aplikasaun: URL tile ho sesaun. google = False: OSM / Esri."""
    from Main.google_mapa import peta_konfig
    return Response(peta_konfig('android'))


@api_view(['GET'])
@permission_classes([AllowAny])
def server(request):
    """Aplikasaun loke: server utama mak ida ne'ebé? api = URL API foun (mamuk = kontinua uza server ne'e)."""
    from django.conf import settings
    foun = settings.SERVER_API_FOUN.strip()
    if not (foun.startswith('https://') and foun.endswith('/api/v1/')):
        foun = ''
    return Response({'ok': True, 'api': foun})


@api_view(['GET'])
@permission_classes([AllowAny])
def aplikasaun(request):
    """Aplikasaun loke: iha versaun foun? ?app=kliente|driver&versaun=1.0.37.
    Pedidu / viajen la'o hela: la avizu (driver no kliente la bele bloku iha dalan)."""
    from django.db.models import Q
    from django.urls import reverse
    from Ojek.apk import versaun_foun_liu
    from Ojek.models import tb_aplikasaun, tb_pedidu
    a = tb_aplikasaun.objects.filter(app=request.GET.get('app', '')).first()
    if a is None or not a.ativu or not versaun_foun_liu(a.versaun, request.GET.get('versaun', '')):
        return Response({'foun': False})
    if request.user.is_authenticated and tb_pedidu.objects.filter(
            Q(kliente=request.user) | Q(driver__user=request.user), status__in=['pendente', 'simu', 'kaer']).exists():
        return Response({'foun': False})
    return Response({
        'foun': True, 'versaun': a.versaun, 'mensajem': a.mensajem, 'obrigatoriu': a.obrigatoriu,
        'link': a.link_loja or request.build_absolute_uri(reverse('aplikasaun_download', args=[a.app]))})
