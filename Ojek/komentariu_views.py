"""Komentáriu / Keixa.
Kliente / Driver: haruka komentáriu kona-ba aplikasaun, problema ho driver / kliente (hili viajen), sujestaun;
haree resposta Admin. Admin / Staff: lista, filtru, hatán no muda status (uza-na'in simu notifikasaun)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from account.decorators import GRUPU_INTERNU, allowed_users, grupu_user
from account.models import tb_log
from Main.lian import tradus
from .forms import KomentariuForm, KomentariuRespostaForm
from .koin import koin_ba
from .models import tb_komentariu


def rai_komentariu(form, user):
    komentariu = form.save(commit=False)
    komentariu.user = user
    komentariu.husi = koin_ba(user)
    komentariu.save()
    return komentariu


def haruka_resposta(komentariu, status_de_it=False):
    """Notifikasaun ba telemovel kliente / driver: Admin hatán ona ka muda status."""
    from Main.push import haruka_push
    status = tradus('komentariu_status_' + komentariu.status)
    if status_de_it:
        titulu, teks = tradus('komentariu_push_status'), f'{tradus("lbl_komentariu_status")}: {status}'
    else:
        titulu, teks = tradus('komentariu_push_titulu'), komentariu.resposta or status
    haruka_push(komentariu.user, titulu, teks, 'komentariu',
                {'tipu': 'komentariu', 'komentariu_id': komentariu.pk}, app=komentariu.husi)


# ---------- Kliente / Driver ----------

@login_required
@allowed_users(allowed_roles=['Kliente', 'Driver'])
def komentariu_hau(request):
    if request.method == 'POST':
        form = KomentariuForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            komentariu = rai_komentariu(form, request.user)
            tb_log.rai(request, 'komentariu', f'Komentáriu foun #{komentariu.pk} ({komentariu.tipu})')
            messages.success(request, 'komentariu_haruka_ok')
            return redirect('komentariu_hau')
    else:
        form = KomentariuForm(user=request.user)
    return render(request, 'Ojek/komentariu_hau.html', {
        'form': form,
        'lista': tb_komentariu.objects.filter(user=request.user).select_related('pedidu')[:30],
    })


@login_required
def komentariu_foto(request, pk):
    """Foto komentáriu: na'in rasik ka Admin / Staff de'it."""
    komentariu = get_object_or_404(tb_komentariu, pk=pk)
    if komentariu.user_id != request.user.pk and grupu_user(request.user) not in GRUPU_INTERNU:
        raise Http404
    if not komentariu.foto:
        raise Http404
    try:
        return FileResponse(komentariu.foto.open('rb'))
    except FileNotFoundError:
        raise Http404


# ---------- Admin / Staff ----------

@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def komentariu_lista(request):
    lista = tb_komentariu.objects.select_related('user', 'pedidu')
    status = request.GET.get('status', '')
    tipu = request.GET.get('tipu', '')
    husi = request.GET.get('husi', '')
    if status in dict(tb_komentariu.STATUS):
        lista = lista.filter(status=status)
    if tipu in dict(tb_komentariu.TIPU):
        lista = lista.filter(tipu=tipu)
    if husi in ('kliente', 'driver'):
        lista = lista.filter(husi=husi)
    return render(request, 'Ojek/komentariu_lista.html', {
        'lista': lista[:300],
        'status': status, 'tipu': tipu, 'husi': husi,
        'status_lista': tb_komentariu.STATUS,
        'tipu_lista': tb_komentariu.TIPU,
        'total_foun': tb_komentariu.objects.filter(status='foun').count(),
    })


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def komentariu_detail(request, pk):
    komentariu = get_object_or_404(tb_komentariu.objects.select_related('user', 'pedidu', 'pedidu__driver',
                                                                        'pedidu__kliente'), pk=pk)
    if request.method == 'POST':
        resposta_tuan = komentariu.resposta
        status_tuan = komentariu.status
        form = KomentariuRespostaForm(request.POST, instance=komentariu)
        if form.is_valid():
            komentariu = form.save(commit=False)
            if komentariu.resposta.strip() != resposta_tuan.strip():
                komentariu.responde_husi = request.user
                komentariu.data_resposta = timezone.now()
            komentariu.save()
            tb_log.rai(request, 'komentariu', f'Hatán komentáriu #{komentariu.pk} ({komentariu.status})')
            # Notifikasaun ba kliente / driver: resposta foun, ka status muda
            if komentariu.resposta and komentariu.resposta.strip() != resposta_tuan.strip():
                haruka_resposta(komentariu)
            elif komentariu.status != status_tuan:
                haruka_resposta(komentariu, status_de_it=True)
            messages.success(request, 'komentariu_resposta_ok')
            return redirect('komentariu_lista')
    else:
        if komentariu.status == 'foun':
            komentariu.status = 'prosesu'       # Admin loke ona: sujere 'Iha Prosesu'
        form = KomentariuRespostaForm(instance=komentariu)
    return render(request, 'Ojek/komentariu_detail.html', {'form': form, 'k': komentariu})
