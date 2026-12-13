"""API Komentáriu / Keixa ba aplikasaun kliente no driver (hanesan pájina Komentáriu web):
GET lista komentáriu rasik + resposta Admin + opsaun (tipu, viajen); POST haruka foun (JSON ka multipart ho foto)."""
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from account.models import tb_log
from Main.lian import tradus
from Ojek.forms import KomentariuForm, pedidu_ba_komentariu, pedidu_label, tipu_komentariu
from Ojek.komentariu_views import rai_komentariu
from Ojek.models import tb_komentariu
from .erro import erro_form
from .permisaun import EhKlienteKaDriver
from .serializers import url_abs


def _komentariu_dict(request, k):
    return {
        'id': k.pk, 'tipu': k.tipu, 'tipu_teks': tradus(f'komentariu_tipu_{k.tipu}'),
        'pedidu': k.pedidu_id, 'mensajem': k.mensajem,
        'foto': url_abs(request, 'api_komentariu_foto', k.pk) if k.foto else '',
        'status': k.status, 'status_teks': tradus(f'komentariu_status_{k.status}'),
        'resposta': k.resposta,
        'data': timezone.localtime(k.data).isoformat(),
        'data_resposta': timezone.localtime(k.data_resposta).isoformat() if k.data_resposta else '',
    }


def _lista(request):
    user = request.user
    return {
        # 'viajen' (Problema ho driver) + lista viajen: kliente de'it
        'tipu': [{'id': v, 'naran': tradus(f'komentariu_tipu_{v}')} for v in tipu_komentariu(user)],
        'pedidu': ([{'id': p.pk, 'teks': pedidu_label(p, user)} for p in pedidu_ba_komentariu(user)]
                   if 'viajen' in tipu_komentariu(user) else []),
        'lista': [_komentariu_dict(request, k) for k in tb_komentariu.objects.filter(user=user)[:30]],
    }


@api_view(['GET', 'POST'])
@permission_classes([EhKlienteKaDriver])
def komentariu(request):
    if request.method == 'GET':
        return Response(_lista(request))
    dadus = {'tipu': request.data.get('tipu', 'aplikasaun'), 'pedidu': request.data.get('pedidu') or None,
             'mensajem': request.data.get('mensajem', '')}
    form = KomentariuForm(dadus, request.FILES, user=request.user)
    if not form.is_valid():
        return erro_form(form)
    k = rai_komentariu(form, request.user)
    tb_log.rai(request, 'komentariu', f'Komentáriu foun #{k.pk} ({k.tipu}) (app)')
    return Response({**_lista(request), 'mensajem': tradus('komentariu_haruka_ok')}, status=201)


@api_view(['GET'])
@permission_classes([EhKlienteKaDriver])
def komentariu_foto(request, pk):
    k = get_object_or_404(tb_komentariu, pk=pk, user=request.user)
    if not k.foto:
        raise Http404
    try:
        return FileResponse(k.foto.open('rb'))
    except FileNotFoundError:
        raise Http404
