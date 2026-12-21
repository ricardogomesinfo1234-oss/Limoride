from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Exists, F, Max, OuterRef, Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from account.decorators import allowed_users, grupu_user
from Main.lian import tradus
from .chat import (CHAT_ATIVU, CHAT_LALAIS, hamoos_chat_kada_loron, hamoos_lista, hamoos_mensajem, mensajem_ba,
                   menu_chat_hatudu, parte_chat)
from .forms import MensajemForm
from .models import tb_mensajem, tb_pedidu

AUDIO_TIPU = {'webm': 'audio/webm', 'ogg': 'audio/ogg', 'm4a': 'audio/mp4', 'mp3': 'audio/mpeg'}
MENSAJEM_KADA_MINUTU = 20   # hapara spam


def _mensajem_json(m, parte):
    return {
        'id': m.pk,
        'ita': m.husi == parte,           # mensajem ita-nia (gelembung karuk/loos)
        'husi': m.husi,
        'tipu': 'teks' if m.hamoos_hotu else m.tipu,
        'teks': tradus('chat_hamoos_ona') if m.hamoos_hotu else m.teks,
        'hamoos': m.hamoos_hotu,
        'url_hamoos': reverse('chat_hamoos', args=[m.pk]),
        'duru': m.duru,
        'url': reverse('chat_arkivu', args=[m.pk]) if m.arkivu else '',
        'ora': timezone.localtime(m.data).strftime('%d/%m %H:%M'),
    }


def _pedidu_chat(user):
    """Pedidu hotu ne'ebé iha chat ba user ida (kliente ka driver), ho mensajem seidauk lee (chat_foun)
    no data mensajem ikus. Return (queryset, parte) ka (None, None) ba ema seluk."""
    grupu = grupu_user(user)
    if grupu == 'Kliente':
        pedidu, parte = tb_pedidu.objects.filter(kliente=user), 'kliente'
    elif grupu == 'Driver':
        pedidu, parte = tb_pedidu.objects.filter(driver__user=user), 'driver'
    else:
        return None, None
    seluk = 'driver' if parte == 'kliente' else 'kliente'
    iha_mensajem = Exists(tb_mensajem.objects.filter(pedidu=OuterRef('pk')))
    # Hanesan chat_hatudu: simu/kaer/remata, ka kansela ne'ebé iha ona mensajem
    pedidu = (pedidu.annotate(iha_mensajem=iha_mensajem)
              .filter(Q(status__in=('simu', 'kaer', 'remata')) | Q(status='kansela', iha_mensajem=True))
              .annotate(chat_foun=Count('mensajem', filter=Q(mensajem__husi=seluk, mensajem__lee_ona=False)),
                        mensajem_ikus=Max('mensajem__data'))
              .select_related('driver', 'kliente'))
    return pedidu, parte


@login_required
@allowed_users(allowed_roles=['Kliente', 'Driver'])
def chat_lista(request):
    """Menu Chat: lista konversa hotu (pedidu ida = chat ida), foun liu iha leten."""
    pedidu, parte = _pedidu_chat(request.user)
    pedidu = pedidu.order_by(F('mensajem_ikus').desc(nulls_last=True), '-pk')[:50]
    lista = []
    for p in pedidu:
        ikus = mensajem_ba(p, parte).order_by('-pk').first()
        lista.append({'pedidu': p, 'ikus': ikus})
    return render(request, 'Ojek/chat_lista.html', {'lista': lista, 'parte': parte})


@login_required
@allowed_users(allowed_roles=['Kliente', 'Driver'])
def chat_pajina(request, pk):
    """Pájina chat rasik ba pedidu ida (la iha mapa): kliente ho driver pedidu ne'e de'it."""
    pedidu = get_object_or_404(tb_pedidu.objects.select_related('driver', 'kliente'), pk=pk)
    parte = parte_chat(request.user, pedidu)
    if not parte:
        return render(request, 'Home/404.html', status=403)
    context = {
        'pedidu': pedidu,
        'parte_chat': parte,
        'chat_lalais': CHAT_LALAIS.get(parte, []),
    }
    return render(request, 'Ojek/chat_pajina.html', context)


@login_required
def chat_foun_json(request):
    """Header (ikon chat): total mensajem seidauk lee + mensajem foun ikus ba notifikasaun (polling husi Layout)."""
    pedidu, parte = _pedidu_chat(request.user)
    if pedidu is None:
        return JsonResponse({'n': 0, 'ikus': None, 'hatudu': False})
    seluk = 'driver' if parte == 'kliente' else 'kliente'
    foun = (tb_mensajem.objects.filter(pedidu__in=pedidu.values('pk'), husi=seluk, lee_ona=False)
            .select_related('pedidu__driver', 'pedidu__kliente').order_by('-pk'))
    ikus = foun.first()
    dadus = None
    if ikus:
        p = ikus.pedidu
        naran = p.driver.naran_kompletu if parte == 'kliente' else (p.kliente.get_full_name() or p.kliente.username)
        teks = ikus.teks or ('📷 ' + tradus('chat_foto') if ikus.tipu == 'foto' else '🎤 ' + tradus('chat_voz'))
        dadus = {'id': ikus.pk, 'naran': naran, 'teks': teks[:80], 'url': reverse('chat_pajina', args=[p.pk])}
    # hatudu: ikon chat iha header mosu/subar (driver simu order = mosu, la presiza refresh)
    return JsonResponse({'n': foun.count(), 'ikus': dadus, 'hatudu': menu_chat_hatudu(request.user)})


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
    lista = mensajem_ba(pedidu, parte).filter(pk__gt=depois)[:200]
    lee = pedidu.mensajem.filter(husi=parte, lee_ona=True, hamoos_hotu=False).order_by('-pk').first()
    return JsonResponse({
        'mensajem': [_mensajem_json(m, parte) for m in lista],
        'bele_haruka': pedidu.status in CHAT_ATIVU,
        'lee_to_o': lee.pk if lee else 0,     # mensajem ita-nia to'o id ne'e parte seluk lee ona
        **hamoos_lista(pedidu, parte),
    })


@login_required
@require_POST
def chat_hamoos(request, pk):
    """Hamoos mensajem: modu 'hau' (ba ha'u de'it) ka 'hotu' (ba ema na'in rua)."""
    mensajem = get_object_or_404(tb_mensajem.objects.select_related('pedidu__driver'), pk=pk)
    parte = parte_chat(request.user, mensajem.pedidu)
    if not parte:
        return JsonResponse({'erro': tradus('chat_la_bele')}, status=403)
    erro = hamoos_mensajem(mensajem, parte, request.POST.get('modu'))
    if erro:
        return JsonResponse({'erro': tradus(erro)}, status=400)
    return JsonResponse({'ok': True})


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
