"""Koin no Premiu.
Admin (painel): ativa / la ativa menu Koin, koin kada viajen, lista premiu (naran + foto + koin) ba kliente no
driver, aprova / rejeita pedidu troka. Kliente / driver: pájina Koin (saldo, premiu ho bintang no progresu,
husu troka)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from account.decorators import GRUPU_KELOLA, allowed_users
from account.models import tb_log
from .forms import KoinKonfigForm, PremiuForm
from .koin import (aprova_troka, husu_troka, koin_ativu, nivel_premiu, rejeita_troka, saldo_koin,
                   troka_pendente)
from .models import tb_koin, tb_koin_istoria, tb_koin_konfig, tb_premiu, tb_troka_koin


# ---------- Admin ----------

@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def koin_admin(request):
    konfig = tb_koin_konfig.atual()
    premiu = tb_premiu.objects.all()
    rankin = {}
    for ba, grupu in (('kliente', 'Kliente'), ('driver', 'Driver')):
        rankin[ba] = (tb_koin.objects.filter(user__groups__name=grupu, total_hetan__gt=0)
                      .select_related('user').order_by('-saldo', '-total_hetan')[:10])
    return render(request, 'Ojek/koin_admin.html', {
        'form': KoinKonfigForm(instance=konfig),
        'konfig': konfig,
        'premiu_kliente': [p for p in premiu if p.ba == 'kliente'],
        'premiu_driver': [p for p in premiu if p.ba == 'driver'],
        'troka_pendente': tb_troka_koin.objects.filter(status='pendente').select_related('user', 'premiu'),
        'troka_ikus': tb_troka_koin.objects.exclude(status='pendente').select_related('user', 'responde_husi')[:20],
        'rankin_kliente': rankin['kliente'],
        'rankin_driver': rankin['driver'],
        'koin_total': tb_koin.objects.aggregate(s=Sum('saldo'))['s'] or 0,
    })


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def koin_konfig(request):
    form = KoinKonfigForm(request.POST, instance=tb_koin_konfig.atual())
    if form.is_valid():
        konfig = form.save()
        tb_log.rai(request, 'koin_konfig', f"Koin {'ativu' if konfig.ativu else 'la ativu'}, "
                                           f"{konfig.koin_kada_pedidu} koin kada viajen")
        messages.success(request, 'koin_konfig_ok')
    else:
        messages.error(request, 'erro_koin_negativu')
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
    premiu.delete()       # pedidu troka antigu rai naran premiu (naran_premiu)
    messages.success(request, 'premiu_hamoos_ok')
    return redirect('koin_admin')


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def koin_troka_responde(request, pk, aksaun):
    """Admin: aprova (entrega premiu, koin fila 0) ka rejeita pedidu troka."""
    troka = get_object_or_404(tb_troka_koin, pk=pk)
    naran = troka.user.get_full_name() or troka.user.username
    if aksaun == 'aprova':
        if aprova_troka(troka, request.user):
            tb_log.rai(request, 'koin_troka', f'Entrega premiu {troka.naran_premiu} ba {naran}')
            messages.success(request, 'koin_troka_aprova_ok')
    elif aksaun == 'rejeita':
        if rejeita_troka(troka, request.user):
            tb_log.rai(request, 'koin_troka', f'Rejeita troka {troka.naran_premiu} husi {naran}')
            messages.success(request, 'koin_troka_rejeita_ok')
    else:
        raise Http404
    return redirect('koin_admin')


# ---------- Kliente / Driver ----------

@login_required
@allowed_users(allowed_roles=['Kliente', 'Driver'])
def koin_hau(request):
    """Pájina Koin: saldo, premiu (bintang = nivel) ho progresu, husu troka, istóriku."""
    if not koin_ativu():
        raise Http404
    return render(request, 'Ojek/koin_hau.html', {
        'saldo': saldo_koin(request.user),
        'konfig': tb_koin_konfig.atual(),
        'lista': nivel_premiu(request.user),
        'pendente': troka_pendente(request.user),
        'troka': tb_troka_koin.objects.filter(user=request.user)[:10],
        'istoria': tb_koin_istoria.objects.filter(user=request.user).select_related('pedidu')[:15],
    })


@login_required
@allowed_users(allowed_roles=['Kliente', 'Driver'])
@require_POST
def koin_troka(request, pk):
    premiu = get_object_or_404(tb_premiu, pk=pk)
    troka, erro = husu_troka(request.user, premiu)
    if erro:
        messages.error(request, erro)
    else:
        tb_log.rai(request, 'koin_troka', f'Husu troka koin ho premiu {premiu.naran}')
        messages.success(request, 'koin_troka_husu_ok')
    return redirect('koin_hau')
