"""API Premiu tuir fitun ba aplikasaun kliente no driver (hanesan pájina Premiu web): premiu iha orden ho fitun 5
(tuir viajen), foti premiu ne'ebé fitun nakonu (fitun fila ba mamuk), premiu foti ona. Menu mosu de'it se admin
ativa (ime: koin_ativu)."""
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from account.models import tb_log
from Main.lian import tradus
from Ojek.koin import foti_premiu, koin_ativu, premiu_hau
from Ojek.models import tb_premiu, tb_premiu_hetan
from .erro import erro
from .permisaun import EhKlienteKaDriver
from .serializers import url_abs

STATUS_TEKS = {'pendente': 'premiu_hein_entrega', 'aprova': 'koin_status_aprova', 'rejeita': 'koin_status_rejeita'}


def _premiu_dict(request):
    user = request.user
    d = premiu_hau(user)
    return {
        'ativu': True,
        'viajen': d['viajen'],
        'nakonu_hotu': d['nakonu_hotu'],          # fitun nakonu hotu: tenke hili premiu ida
        'pendente': [h.naran_premiu for h in d['pendente']],
        'premiu': [{
            'id': i['premiu'].pk, 'naran': i['premiu'].naran, 'deskrisaun': i['premiu'].deskrisaun,
            'viajen': i['premiu'].viajen, 'fitun': i['fitun'], 'bele': i['bele'], 'persentu': i['persentu'],
            'falta': i['falta'],
            'foto': url_abs(request, 'api_premiu_foto', i['premiu'].pk) if i['premiu'].foto else '',
        } for i in d['lista']],
        'hetan': [{'id': h.pk, 'premiu': h.naran_premiu, 'viajen': h.viajen,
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


@api_view(['POST'])
@permission_classes([EhKlienteKaDriver])
def koin_foti(request):
    """Foti premiu {premiu: id} (fitun nakonu): fitun fila ba mamuk, Admin entrega iha painel."""
    premiu = tb_premiu.objects.filter(pk=request.data.get('premiu') or 0).first()
    if premiu is None:
        return erro('koin_premiu_la_iha', 404, 'la_iha')
    hetan, xave = foti_premiu(request.user, premiu)
    if xave:
        return erro(xave, 400, xave)
    tb_log.rai(request, 'premiu_foti', f'Foti premiu {premiu.naran} (app)')
    return Response({**_premiu_dict(request), 'mensajem': tradus('premiu_foti_ok')})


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
