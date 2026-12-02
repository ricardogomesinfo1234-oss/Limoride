from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from Main.lian import tradus
from .chat import CHAT_ATIVU, hamoos_chat_kada_loron, parte_chat
from .forms import MensajemForm
from .models import tb_mensajem, tb_pedidu

AUDIO_TIPU = {'webm': 'audio/webm', 'ogg': 'audio/ogg', 'm4a': 'audio/mp4', 'mp3': 'audio/mpeg'}
MENSAJEM_KADA_MINUTU = 20   # hapara spam


def _mensajem_json(m, parte):
    return {
        'id': m.pk,
        'ita': m.husi == parte,           # mensajem ita-nia (gelembung karuk/loos)
        'husi': m.husi,
        'tipu': m.tipu,
        'teks': m.teks,
        'duru': m.duru,
        'url': reverse('chat_arkivu', args=[m.pk]) if m.arkivu else '',
        'ora': timezone.localtime(m.data).strftime('%d/%m %H:%M'),
    }


@login_required
def chat_json(request, pk):
    """Mensajem foun (id > depois) ba pedidu ida. Kliente/driver: mensajem husi parte seluk sai 'lee ona'."""
    pedidu = get_object_or_404(tb_pedidu, pk=pk)
    parte = parte_chat(request.user, pedidu)
    if not parte:
        return JsonResponse({'erro': 'ditolak'}, status=403)
    # Mensajem husi parte seluk sai 'lee ona'
    pedidu.mensajem.filter(lee_ona=False).exclude(husi=parte).update(lee_ona=True)
    try:
        depois = int(request.GET.get('depois') or 0)
    except ValueError:
        depois = 0
    lista = pedidu.mensajem.filter(pk__gt=depois)[:200]
    lee = pedidu.mensajem.filter(husi=parte, lee_ona=True).order_by('-pk').first()
    return JsonResponse({
        'mensajem': [_mensajem_json(m, parte) for m in lista],
        'bele_haruka': pedidu.status in CHAT_ATIVU,
        'lee_to_o': lee.pk if lee else 0,     # mensajem ita-nia to'o id ne'e parte seluk lee ona
    })


@login_required
@require_POST
def chat_haruka(request, pk):
    """Haruka mensajem (teks / foto / voz). Kliente ka driver pedidu ne'e de'it, bainhira pedidu sei la'o."""
    pedidu = get_object_or_404(tb_pedidu, pk=pk)
    parte = parte_chat(request.user, pedidu)
    if not parte:
        return JsonResponse({'erro': tradus('chat_la_bele')}, status=403)
    if pedidu.status not in CHAT_ATIVU:
        return JsonResponse({'erro': tradus('chat_taka')}, status=400)
    minutu = timezone.now() - timedelta(minutes=1)
    if pedidu.mensajem.filter(husi=parte, data__gte=minutu).count() >= MENSAJEM_KADA_MINUTU:
        return JsonResponse({'erro': tradus('chat_erro_barak')}, status=429)
    form = MensajemForm(request.POST, request.FILES)
    if not form.is_valid():
        erro = form.non_field_errors() or [e for erros in form.errors.values() for e in erros]
        return JsonResponse({'erro': str(erro[0]) if erro else tradus('chat_erro_haruka')}, status=400)
    mensajem = form.save(commit=False)
    mensajem.pedidu = pedidu
    mensajem.husi = parte
    mensajem.save()
    hamoos_chat_kada_loron()
    return JsonResponse({'mensajem': _mensajem_json(mensajem, parte)})


@login_required
def chat_arkivu(request, pk):
    """Foto/voz chat husi folder privadu: kliente no driver pedidu ne'e de'it."""
    mensajem = get_object_or_404(tb_mensajem.objects.select_related('pedidu__driver'), pk=pk)
    if not mensajem.arkivu or not parte_chat(request.user, mensajem.pedidu):
        raise Http404
    try:
        arkivu = mensajem.arkivu.open('rb')
    except FileNotFoundError:
        raise Http404
    ext = mensajem.arkivu.name.rsplit('.', 1)[-1].lower()
    tipu = 'image/jpeg' if mensajem.tipu == 'foto' else AUDIO_TIPU.get(ext, 'application/octet-stream')
    resposta = FileResponse(arkivu, content_type=tipu)
    resposta['Cache-Control'] = 'private, max-age=3600'
    resposta['X-Content-Type-Options'] = 'nosniff'
    return resposta
