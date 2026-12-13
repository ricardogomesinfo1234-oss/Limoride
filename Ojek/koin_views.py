"""Premiu tuir fitun (haree Ojek/koin.py).
Admin (painel): ativa / la ativa menu Premiu, lista premiu (naran + foto + viajen atu fitun nakonu) ba
kliente no driver, entrega / rejeita premiu ne'ebé kliente / driver foti. Kliente / driver: pájina Premiu
(fitun kada premiu, foti premiu ne'ebé fitun nakonu -> fitun fila ba mamuk)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from account.decorators import GRUPU_KELOLA, allowed_users
from account.models import tb_log
from .forms import KoinKonfigForm, PremiuForm
from .koin import (entrega_premiu, foti_premiu, foti_premiu_admin, koin_ativu, premiu_hau, rankin_fitun,
                   rejeita_premiu)
from .models import FITUN_KADA_PREMIU, tb_koin_konfig, tb_premiu, tb_premiu_hetan


# ---------- Admin ----------

@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def koin_admin(request):
    konfig = tb_koin_konfig.atual()
    premiu = tb_premiu.objects.all()
    return render(request, 'Ojek/koin_admin.html', {
        'form': KoinKonfigForm(instance=konfig),
        'konfig': konfig,
        'fitun_lista': range(FITUN_KADA_PREMIU),
        'premiu_kliente': [p for p in premiu if p.ba == 'kliente'],
        'premiu_driver': [p for p in premiu if p.ba == 'driver'],
        'hetan_pendente': tb_premiu_hetan.objects.filter(status='pendente').select_related('user', 'premiu'),
        'hetan_ikus': tb_premiu_hetan.objects.exclude(status='pendente').select_related('user', 'responde_husi')[:20],
        # Rankin fitun: klik naran -> Foti ona (fitun fila 0) ka Kontinua
        'rankin_kliente': rankin_fitun('kliente') if konfig.ativu else [],
        'rankin_driver': rankin_fitun('driver') if konfig.ativu else [],
    })


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def koin_konfig(request):
    konfig = tb_koin_konfig.atual()
    ativu_uluk = konfig.ativu
    form = KoinKonfigForm(request.POST, instance=konfig)
    if form.is_valid():
        konfig = form.save(commit=False)
        if konfig.ativu and not ativu_uluk:
            konfig.data_ativa = timezone.now()      # viajen konta hahú husi agora
        konfig.save()
        tb_log.rai(request, 'koin_konfig', f"Premiu {'ativu' if konfig.ativu else 'la ativu'}")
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
            messages.success(request, 'premiu_rai_ok')
            return redirect('koin_admin')
    else:
        form = PremiuForm(initial={'ba': request.GET.get('ba', 'kliente')})
    return render(request, 'Ojek/premiu_form.html', {'form': form})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def premiu_edit(request, pk):
    premiu = get_object_or_404(tb_premiu, pk=pk)
    if request.method == 'POST':
        form = PremiuForm(request.POST, request.FILES, instance=premiu)
        if form.is_valid():
            form.save()
            tb_log.rai(request, 'premiu_edit', f'Edit premiu: {premiu}')
            messages.success(request, 'premiu_rai_ok')
            return redirect('koin_admin')
    else:
        form = PremiuForm(instance=premiu)
    return render(request, 'Ojek/premiu_form.html', {'form': form, 'premiu': premiu})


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


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def premiu_foti_admin(request, user_pk, pk):
    """Admin: kliente / driver foti ona premiu (entrega direta) -> fitun fila ba 0, hahú husi premiu dahuluk."""
    user = get_object_or_404(User, pk=user_pk)
    premiu = get_object_or_404(tb_premiu, pk=pk)
    hetan, erro = foti_premiu_admin(user, premiu, request.user)
    if erro:
        messages.error(request, erro)
    else:
        naran = user.get_full_name() or user.username
        tb_log.rai(request, 'premiu_entrega', f'{naran} foti ona premiu {premiu.naran} (fitun fila 0)')
        messages.success(request, 'premiu_foti_admin_ok')
    return redirect('koin_admin')


# ---------- Kliente / Driver ----------

@login_required
@allowed_users(allowed_roles=['Kliente', 'Driver'])
def koin_hau(request):
    """Pájina Premiu: fitun kada premiu (tuir viajen), foti premiu ne'ebé fitun nakonu, premiu foti ona."""
    if not koin_ativu():
        raise Http404
    return render(request, 'Ojek/koin_hau.html', {
        **premiu_hau(request.user),
        'hetan': tb_premiu_hetan.objects.filter(user=request.user)[:20],
    })


@login_required
@allowed_users(allowed_roles=['Kliente', 'Driver'])
@require_POST
def koin_foti(request, pk):
    """Foti premiu ne'ebé fitun nakonu: fitun fila ba mamuk, Admin entrega."""
    premiu = get_object_or_404(tb_premiu, pk=pk)
    hetan, erro = foti_premiu(request.user, premiu)
    if erro:
        messages.error(request, erro)
    else:
        tb_log.rai(request, 'premiu_foti', f'Foti premiu {premiu.naran}')
        messages.success(request, 'premiu_foti_ok')
    return redirect('koin_hau')
