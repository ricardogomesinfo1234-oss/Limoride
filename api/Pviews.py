"""API Koin no Premiu ba aplikasaun kliente no driver (hanesan pájina Koin web): saldo, premiu ho bintang no
progresu, husu troka, istóriku. Menu Koin mosu de'it se admin ativa (ime: koin_ativu)."""
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from account.models import tb_log
from Main.lian import tradus
from Ojek.koin import husu_troka, koin_ativu, nivel_premiu, saldo_koin, troka_pendente
from Ojek.models import tb_koin_istoria, tb_koin_konfig, tb_premiu, tb_troka_koin
from .erro import erro
from .permisaun import EhKlienteKaDriver
from .serializers import url_abs


def _koin_dict(request):
    user = request.user
    pendente = troka_pendente(user)
    return {
        'ativu': True,
        'saldo': float(saldo_koin(user)),
        'koin_kada_pedidu': float(tb_koin_konfig.atual().koin_kada_pedidu),
        'pendente': pendente.naran_premiu if pendente else '',
        'premiu': [{
            'id': i['premiu'].pk, 'naran': i['premiu'].naran, 'deskrisaun': i['premiu'].deskrisaun,
            'koin': float(i['premiu'].koin), 'nivel': i['nivel'], 'bele': i['bele'], 'persentu': i['persentu'],
            'falta': float(i['falta']),
            'foto': url_abs(request, 'api_premiu_foto', i['premiu'].pk) if i['premiu'].foto else '',
        } for i in nivel_premiu(user)],
        'troka': [{'id': t.pk, 'premiu': t.naran_premiu, 'status': t.status,
                   'status_teks': tradus({'pendente': 'koin_hein', 'aprova': 'koin_status_aprova',
                                          'rejeita': 'koin_status_rejeita'}[t.status]),
                   'data': timezone.localtime(t.data).isoformat()} for t in tb_troka_koin.objects.filter(user=user)[:10]],
        'istoria': [{'tipu': i.tipu, 'montante': float(i.montante), 'pedidu': i.pedidu_id,
                     'teks': tradus('koin_hetan_viajen' if i.tipu == 'pedidu' else 'koin_uza_troka'),
                     'data': timezone.localtime(i.data).isoformat()} for i in tb_koin_istoria.objects.filter(user=user)[:15]],
    }


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def koin(request):
    if not koin_ativu():
        return Response({'ativu': False})
    return Response(_koin_dict(request))


@api_view(['POST'])
@permission_classes([EhKlienteKaDriver])
def koin_troka(request):
    """Husu troka koin ho premiu {premiu: id}. Admin entrega iha painel -> koin fila ba 0."""
    premiu = tb_premiu.objects.filter(pk=request.data.get('premiu') or 0).first()
    if premiu is None:
        return erro('koin_premiu_la_iha', 404, 'la_iha')
    troka, xave = husu_troka(request.user, premiu)
    if xave:
        return erro(xave, 400, xave)
    tb_log.rai(request, 'koin_troka', f'Husu troka koin ho premiu {premiu.naran} (app)')
    return Response({**_koin_dict(request), 'mensajem': tradus('koin_troka_husu_ok')})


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
