"""API Premiu ba aplikasaun kliente no driver (hanesan pájina Premiu web): bintang Rankin tinan ne'e, premiu
kada nivel bintang ho progresu, premiu ne'ebé hetan ona (automátiku). Menu mosu de'it se admin ativa
(ime: koin_ativu)."""
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from Main.lian import tradus
from Ojek.koin import atribui_premiu, bintang_hau, koin_ativu, nivel_premiu
from Ojek.models import tb_premiu, tb_premiu_hetan
from .permisaun import EhKlienteKaDriver
from .serializers import url_abs

STATUS_TEKS = {'pendente': 'premiu_hein_entrega', 'aprova': 'koin_status_aprova', 'rejeita': 'koin_status_rejeita'}


def _premiu_dict(request):
    user = request.user
    atribui_premiu(user)        # se to'o ona bintang (ex. premiu foun), hetan agora
    b = bintang_hau(user)
    return {
        'ativu': True,
        'tinan': b['tinan'], 'viajen': b['viajen'], 'bintang': b['bintang'], 'tuir_mai': b['tuir_mai'],
        'premiu': [{
            'id': i['premiu'].pk, 'naran': i['premiu'].naran, 'deskrisaun': i['premiu'].deskrisaun,
            'nivel': i['nivel'], 'limite': i['limite'], 'bele': i['bele'], 'persentu': i['persentu'],
            'falta': i['falta'],
            'status': i['hetan'].status if i['hetan'] else '',
            'status_teks': tradus(STATUS_TEKS[i['hetan'].status]) if i['hetan'] else '',
            'foto': url_abs(request, 'api_premiu_foto', i['premiu'].pk) if i['premiu'].foto else '',
        } for i in nivel_premiu(user)],
        'hetan': [{'id': h.pk, 'premiu': h.naran_premiu, 'bintang': h.bintang, 'tinan': h.tinan,
                   'status': h.status, 'status_teks': tradus(STATUS_TEKS[h.status]),
                   'data': timezone.localtime(h.data).isoformat()}
                  for h in tb_premiu_hetan.objects.filter(user=user)[:20]],
    }


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def koin(request):
    if not koin_ativu():
        return Response({'ativu': False})
    return Response(_premiu_dict(request))


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def premiu_foto(request, pk):
    premiu = get_object_or_404(tb_premiu, pk=pk)
    if not premiu.foto:
        raise Http404
    try:
        resposta = FileResponse(premiu.foto.open('rb'))
    except FileNotFoundError:
        raise Http404
    resposta['Cache-Control'] = 'private, max-age=3600'
    return resposta
