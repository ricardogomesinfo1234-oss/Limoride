"""Premiu tuir bintang Rankin.
Admin (painel): ativa / la ativa menu Premiu, lista premiu (naran + foto + bintang) ba kliente no driver,
entrega / rejeita premiu ne'ebé kliente / driver hetan automátiku. Kliente / driver: pájina Premiu (bintang
tinan ne'e, premiu kada nivel ho progresu, premiu hetan ona)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from account.decorators import GRUPU_KELOLA, allowed_users
from account.models import tb_log
from .forms import KoinKonfigForm, PremiuForm
from .koin import (atribui_hotu, atribui_premiu, bintang_hau, entrega_premiu, koin_ativu, nivel_premiu,
                   rejeita_premiu)
from .models import tb_koin_konfig, tb_premiu, tb_premiu_hetan
from .rankin import BINTANG_LIMITE, rankin_driver, rankin_kliente, tinan_ne


# ---------- Admin ----------

@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def koin_admin(request):
    konfig = tb_koin_konfig.atual()
    premiu = tb_premiu.objects.all()
    tinan = tinan_ne()
    return render(request, 'Ojek/koin_admin.html', {
        'form': KoinKonfigForm(instance=konfig),
        'konfig': konfig,
        'tinan': tinan,
        'limite': list(zip(range(1, 6), BINTANG_LIMITE)),
        'premiu_kliente': [p for p in premiu if p.ba == 'kliente'],
        'premiu_driver': [p for p in premiu if p.ba == 'driver'],
        'hetan_pendente': tb_premiu_hetan.objects.filter(status='pendente').select_related('user', 'premiu'),
        'hetan_ikus': tb_premiu_hetan.objects.exclude(status='pendente').select_related('user', 'responde_husi')[:20],
        'rankin_kliente': rankin_kliente(tinan, limite=10),
        'rankin_driver': rankin_driver(tinan, limite=10),
    })


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def koin_konfig(request):
    form = KoinKonfigForm(request.POST, instance=tb_koin_konfig.atual())
    if form.is_valid():
        konfig = form.save()
        tb_log.rai(request, 'koin_konfig', f"Premiu {'ativu' if konfig.ativu else 'la ativu'}")
        atribui_hotu()      # ativa: sira ne'ebé to'o ona bintang hetan premiu
        messages.success(request, 'koin_konfig_ok')
    return redirect('koin_admin')


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def premiu_tambah(request):
    if request.method == 'POST':
        form = PremiuForm(request.POST, request.FILES)
        if form.is_valid():
            premiu = form.save()
            tb_log.rai(request, 'premiu_tambah', f'Premiu foun: {premiu}')
            atribui_hotu()
            messages.success(request, 'premiu_rai_ok')
            return redirect('koin_admin')
    else:
        form = PremiuForm(initial={'ba': request.GET.get('ba', 'kliente')})
    return render(request, 'Ojek/premiu_form.html', {'form': form, 'limite': list(zip(range(1, 6), BINTANG_LIMITE))})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def premiu_edit(request, pk):
    premiu = get_object_or_404(tb_premiu, pk=pk)
    if request.method == 'POST':
        form = PremiuForm(request.POST, request.FILES, instance=premiu)
        if form.is_valid():
            form.save()
            tb_log.rai(request, 'premiu_edit', f'Edit premiu: {premiu}')
            atribui_hotu()
            messages.success(request, 'premiu_rai_ok')
            return redirect('koin_admin')
    else:
        form = PremiuForm(instance=premiu)
    return render(request, 'Ojek/premiu_form.html', {'form': form, 'premiu': premiu,
                                                       'limite': list(zip(range(1, 6), BINTANG_LIMITE))})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def premiu_hamoos(request, pk):
    premiu = get_object_or_404(tb_premiu, pk=pk)
    tb_log.rai(request, 'premiu_hamoos', f'Hamoos premiu: {premiu}')
    premiu.delete()       # premiu hetan ona rai naran premiu (naran_premiu)
    messages.success(request, 'premiu_hamoos_ok')
    return redirect('koin_admin')


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def premiu_responde(request, pk, aksaun):
    """Admin: entrega (aprova) ka rejeita premiu ne'ebé kliente / driver hetan."""
    hetan = get_object_or_404(tb_premiu_hetan, pk=pk)
    naran = hetan.user.get_full_name() or hetan.user.username
    if aksaun == 'aprova':
        if entrega_premiu(hetan, request.user):
            tb_log.rai(request, 'premiu_entrega', f'Entrega premiu {hetan.naran_premiu} ba {naran}')
            messages.success(request, 'koin_troka_aprova_ok')
    elif aksaun == 'rejeita':
        if rejeita_premiu(hetan, request.user):
            tb_log.rai(request, 'premiu_entrega', f'Rejeita premiu {hetan.naran_premiu} ba {naran}')
            messages.success(request, 'koin_troka_rejeita_ok')
    else:
        raise Http404
    return redirect('koin_admin')


# ---------- Kliente / Driver ----------

@login_required
@allowed_users(allowed_roles=['Kliente', 'Driver'])
def koin_hau(request):
    """Pájina Premiu: bintang tinan ne'e, premiu kada nivel bintang ho progresu, premiu hetan ona."""
    if not koin_ativu():
        raise Http404
    atribui_premiu(request.user)
    return render(request, 'Ojek/koin_hau.html', {
        'b': bintang_hau(request.user),
        'lista': nivel_premiu(request.user),
        'hetan': tb_premiu_hetan.objects.filter(user=request.user)[:20],
    })
